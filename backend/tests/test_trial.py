"""Trial acceptance through Flask, fake providers, and a disposable SQLite database."""
import os
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, patch

os.environ.setdefault('ANTHROPIC_API_KEY', 'test-placeholder')

import config
from features.calendar import google_calendar
from agent import llm
from features.work import work_tools
from features.calendar import calendar
from features.chat import conversations
from database import settings
from features.work import work
from database.helpers import _connection
from main import create_app
from test_work_chat import reply, text_stream

NOW = datetime(2030, 1, 7, 10, tzinfo=timezone.utc)


class TrialTests(TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory

        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.enterContext(patch.object(config, 'DATABASE', Path(temporary.name) / 'test.db'))
        self.enterContext(patch.dict(os.environ, {'MAX_API_TOKEN': '', 'MAX_TIMEZONE': 'UTC', 'MAX_BRIDGE_TOKEN': 'test-bridge'}))
        self.enterContext(patch.object(settings, 'now_utc', return_value=NOW))
        self.app = create_app()
        self.client = self.app.test_client()
        self.bridge = {'Authorization': 'Bearer test-bridge'}

    def test_draft_restart_stale_confirmation_and_atomic_rollback(self):
        draft = {'title': 'Study', 'goal': {'title': 'Finish course'},
                 'tasks': [{'title': 'Review notes', 'due_date': '2030-01-09'}],
                 'milestones': [{'title': 'Practice test'}],
                 'blocks': [{'task_index': 0, 'starts_at': '2030-01-08T10:00:00Z',
                             'ends_at': '2030-01-08T11:00:00Z'}]}
        plan = self.client.post('/plans', json=draft).json
        identifier = plan['id']
        self.assertEqual(self.client.get('/work/tasks').json['total'], 0)
        self.client = create_app().test_client()
        path = f'/plans/{identifier}'
        revised = self.client.patch(path, json={'version': 1, 'draft': draft | {'title': 'Revised study'}})
        self.assertEqual(revised.json['version'], 2)
        self.assertEqual(self.client.post(path + '/confirm', json={'version': 1}).status_code, 409)
        for _ in range(2):
            confirmed = self.client.post(path + '/confirm', json={'version': 2})
            self.assertEqual(confirmed.status_code, 200, confirmed.text)
            self.assertEqual(len(confirmed.json['result']['milestone_ids']), 1)
        report = self.client.get('/progress').json
        self.assertEqual(len(report['goals'][0]['tasks']), 2)
        self.assertEqual(sum(row['milestone'] for row in report['goals'][0]['tasks']), 1)

        invalid = self.client.post('/plans', json=draft | {'blocks': [{
            'task_id': 999, 'starts_at': '2030-01-08T10:00:00Z', 'ends_at': '2030-01-08T11:00:00Z'}]}).json
        self.assertEqual(self.client.post(f"/plans/{invalid['id']}/confirm", json={'version': 1}).status_code, 404)
        self.assertEqual(self.client.get('/work/tasks').json['total'], 2)
        self.assertEqual(self.client.get('/work/goals').json['total'], 1)

    def test_telegram_exact_agreement_dedup_on_shared_timeline(self):
        proposal = self.client.post('/plans', json={'title': 'Read', 'tasks': [{'title': 'Chapter 2'}]}).json
        url = '/internal/telegram/inbound'
        with patch.object(llm, 'client') as provider:
            provider.with_options.return_value.messages.create.side_effect = [reply(), text_stream('Please confirm the shown version.')]
            self.client.post(url, json={'id': 'ambiguous', 'text': 'Sure'}, headers=self.bridge)
            self.assertEqual(self.client.get('/work/tasks').json['total'], 0)
        self.client.post(url, json={'id': 'early', 'text': f"Confirm plan {proposal['id']} v1"}, headers=self.bridge)
        self.assertEqual(self.client.get('/work/tasks').json['total'], 0)
        with patch.object(llm, 'client') as provider:
            provider.with_options.return_value.messages.create.side_effect = [
                reply('search_tools', {'query': 'show plan draft'}, 'find-plan'), reply('show_plan', {'plan_id': proposal['id']}), reply(), text_stream('Here is the draft.')
            ]
            response = self.client.post(url, json={'id': 'review', 'text': 'Show me the draft'}, headers=self.bridge)
            self.assertEqual(response.status_code, 200)
        text = f"Confirm plan {proposal['id']} v{proposal['version']}"
        self.assertEqual(self.client.post(url, json={'id': 'confirm', 'text': text}).status_code, 401)
        for _ in range(2):
            self.assertEqual(self.client.post(url, json={'id': 'confirm', 'text': text}, headers=self.bridge).status_code, 200)
        self.assertEqual(self.client.get('/work/tasks').json['total'], 1)
        with _connection() as conn:
            thread = conversations.shared_id(conn)
            self.assertEqual(conn.execute('SELECT count(*) FROM telegram_inbox').fetchone()[0], 4)
        self.assertEqual(self.client.get('/messages').json[0]['conversation_id'], thread)

    def test_google_sync_paginates_and_recovers_after_expired_token(self):
        from urllib.error import HTTPError

        with _connection() as conn:
            conn.execute("UPDATE calendar_connection SET refresh_token='fixture',sync_token='expired'")
        gone = HTTPError('https://example.invalid', 410, 'Sync token expired', {}, None)
        event = {'id': 'class', 'summary': 'Class', 'start': {'dateTime': NOW.isoformat()},
                 'end': {'dateTime': (NOW + timedelta(hours=1)).isoformat()}}
        with patch.object(google_calendar, 'configured', return_value=True), patch.object(
            google_calendar, '_access', return_value='fixture'
        ), patch.object(google_calendar, '_events', side_effect=[
            gone, {'items': [], 'nextPageToken': 'second'}, {'items': [event], 'nextSyncToken': 'valid'}
        ]) as request:
            self.assertTrue(google_calendar.sync())
        self.assertEqual(calendar.connection()['sync_token'], 'valid')
        self.assertEqual(request.call_count, 3)
        self.assertEqual(calendar.event('class')['summary'], 'Class')
        calendar.write_sync([{'id': 'class', 'status': 'cancelled'}], 'next', full=False)
        with self.assertRaises(ValueError):
            calendar.event('class')

    def test_task_time_suggestions_respect_busy_intervals_and_both_deadlines(self):
        task = work.create('task', {'title': 'Research - Read a paper', 'soft_due_at': '2030-01-07T12:00:00Z',
                                    'due_at': '2030-01-07T12:30:00Z'})
        with _connection() as conn:
            conn.execute("UPDATE calendar_connection SET refresh_token='fixture'")
        calendar.write_sync([
            {'id': 'class', 'start': {'dateTime': '2030-01-07T10:00:00Z'},
             'end': {'dateTime': '2030-01-07T11:00:00Z'}},
            {'id': 'optional', 'transparency': 'transparent', 'start': {'dateTime': '2030-01-07T11:00:00Z'},
             'end': {'dateTime': '2030-01-07T12:00:00Z'}},
        ], 'test', full=True)
        draft = {'title': 'Reserve a slot', 'blocks': [{'task_id': task['id'],
                 'starts_at': '2030-01-07T11:00:00Z', 'ends_at': '2030-01-07T11:30:00Z'}]}
        plan = self.client.post('/plans', json=draft).json
        self.assertEqual(self.client.post(f"/plans/{plan['id']}/confirm", json={'version': 1}).status_code, 200)
        result = work_tools.execute('find_task_time', json.dumps({'task_id': task['id'], 'minutes': 60}))
        self.assertEqual(result['calendar_coverage'], 'synced')
        self.assertEqual(result['slots'], [{'starts_at': '2030-01-07T11:30:00+00:00',
                                          'ends_at': '2030-01-07T12:30:00+00:00',
                                          'meets_soft_deadline': False}])

    def test_attendance_retry_respects_user_correction(self):
        calendar.write_sync([{'id': 'class', 'start': {'dateTime': NOW.isoformat()},
                              'end': {'dateTime': (NOW + timedelta(hours=1)).isoformat()}}], 'a', full=True)
        url = '/calendar/events/class/attendance'
        observed = {'observed_at': NOW.isoformat(), 'source': 'device', 'status': 'attended'}
        self.assertEqual(self.client.put(url, json=observed | {'status': 'missed'}).status_code, 422)
        self.assertEqual(self.client.put(url, json=observed).json['status'], 'attended')
        self.client.put(url, json=observed | {'source': 'user', 'status': 'missed'})
        self.assertEqual(self.client.put(url, json=observed).json['status'], 'missed')
