"""Release rehearsal using a frozen clock, disposable stores, and fake upstreams."""
from datetime import timedelta
import json
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError

from features.wakes import accountability
import config
from features.calendar import google_calendar
from features.chat import consolidation
from agent import llm
from features.wakes import activity, wakeups
from features.calendar import calendar
from features.chat import conversations, memory, messages
from database import delivery, settings
from features.work import work
from database.helpers import _connection
from main import create_app
from test_trial import NOW, TrialTests


class WakesAndArchiveTests(TestCase):
    setUp = TrialTests.setUp

    def wake(self, now, decision):
        def complete(history, tools, dispatch, **options):
            if decision is None:
                raise RuntimeError('provider unavailable')
            return dispatch('decide_wake', json.dumps(decision))

        with patch.object(settings, 'now_utc', return_value=now), patch.object(llm, 'run_tools', side_effect=complete):
            return accountability.run_once(now)

    def test_heartbeat_wait_is_silent_and_retry_after_outage_is_idempotent(self):
        self.assertTrue(self.wake(NOW, {'action': 'wait', 'reason': 'No useful update'}))
        self.assertFalse(self.wake(NOW + timedelta(minutes=1), {'action': 'wait', 'reason': 'No change'}))
        self.assertEqual(self.client.get('/messages').json, [])
        due = NOW + timedelta(minutes=5)
        job = wakeups.save('reminder', 'Remind about the library book', due=due)
        with self.assertLogs(accountability.__name__, 'ERROR'):
            self.assertTrue(self.wake(due, None))
        self.assertEqual(wakeups.list_jobs()[0]['id'], job['id'])
        create_app()
        later = due + timedelta(minutes=3)
        self.assertTrue(self.wake(later, {'action': 'notify', 'message': 'A few minutes late. Return the library book.',
                                          'reason': 'Requested reminder'}))
        delivery.route(later)
        self.assertEqual(self.client.get('/messages').json[0]['content'], 'A few minutes late. Return the library book.')
        item = delivery.claim('app', later)
        self.assertIsNotNone(item)
        self.assertIsNone(delivery.claim('app', later))
        delivery.route(later + timedelta(minutes=6))
        self.assertIsNone(delivery.claim('app', later + timedelta(minutes=6)))

    def test_requested_quiet_hour_reminder_and_expired_reminder(self):
        midnight = NOW.replace(hour=0)
        due = midnight + timedelta(minutes=5)
        with patch.object(settings, 'now_utc', return_value=midnight):
            expired = wakeups.save('reminder', 'old', due=due, expires=due + timedelta(minutes=1))
            expected = wakeups.save('reminder', 'still useful at night', due=due)
        later = due + timedelta(minutes=2)
        self.assertTrue(self.wake(later, {'action': 'notify', 'message': 'Quiet hour reminder', 'reason': 'Requested'}))
        delivery.route(later)
        self.assertIsNotNone(delivery.claim('app', later))
        state = {job['id']: job['state'] for job in wakeups.list_jobs()}
        self.assertEqual((state[expired['id']], state[expected['id']]), ('missed', 'done'))

    def test_snooze_cancels_earlier_signals_and_rechecks_once(self):
        task = work.create('task', {'title': 'Math - Read', 'due_at': (NOW + timedelta(minutes=40)).isoformat()})
        wakeups.save('check', 'Read status', due=NOW + timedelta(minutes=11), task_id=task['id'])
        wakeups.snooze(task['id'], NOW + timedelta(minutes=15))
        self.wake(NOW, {'action': 'wait', 'reason': 'Heartbeat'})
        wakeups.refresh(NOW + timedelta(minutes=12))
        self.assertIsNone(wakeups.claim(NOW + timedelta(minutes=12)))
        self.assertEqual(wakeups.claim(NOW + timedelta(minutes=15))['kind'], 'snooze_recheck')
        self.assertIsNone(wakeups.claim(NOW + timedelta(minutes=15)))
        self.assertEqual(work.list_records('task')['items'][0]['due_at'], task['due_at'])

    def test_workload_is_typed_deduplicated_and_revalidated(self):
        tasks = work.create_tasks([{'title': f'Task {i}', 'soft_due_date': '2030-01-08',
                                    'due_date': '2030-01-09'} for i in range(3)])
        self.wake(NOW, {'action': 'wait', 'reason': 'Heartbeat'})
        wakeups.refresh(NOW)
        work.act('task', tasks[0]['id'], {'action': 'complete'})
        self.assertIsNone(wakeups.claim(NOW))
        jobs = [job for job in wakeups.list_jobs() if job['kind'] == 'task_load']
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]['state'], 'cancelled')

    def test_accepted_work_block_moves_and_feeds_calendar_trends(self):
        draft = {'title': 'Research plan', 'tasks': [{'title': 'Read a paper'}],
                 'blocks': [{'task_index': 0, 'starts_at': (NOW + timedelta(hours=1)).isoformat(),
                             'ends_at': (NOW + timedelta(hours=2)).isoformat()}]}
        plan = self.client.post('/plans', json=draft).json
        self.assertEqual(self.client.post(f"/plans/{plan['id']}/confirm", json={'version': 1}).status_code, 200)
        window = {'start': NOW.isoformat(), 'end': (NOW + timedelta(days=1)).isoformat()}
        initial = self.client.get('/calendar', query_string=window).json['items'][0]
        self.assertEqual(initial['kind'], 'block')
        starts = NOW + timedelta(hours=3)
        ends = starts + timedelta(minutes=30)
        result = calendar.move_block(initial['id'], starts, ends)
        self.assertEqual(result['change']['after']['starts_at'], settings.stamp(starts))
        self.assertEqual(self.client.get('/calendar', query_string=window).json['items'][0]['starts_at'],
                         settings.stamp(starts))
        weeks = self.client.get('/calendar/trends').json['weeks']
        self.assertEqual(sum(week['work_minutes'] for week in weeks), 30)
        self.assertEqual(sum(week['attended'] for week in weeks), 0)

    def test_calendar_move_changes_are_recoverable_after_provider_failure(self):
        cal = {'id': 'fixture', 'status': 'confirmed', 'organizer': {'self': True},
               'etag': '"v1"', 'summary': 'Focus time', 'start': {'dateTime': NOW.isoformat()},
               'end': {'dateTime': (NOW + timedelta(hours=1)).isoformat()}}
        wakeups.refresh(NOW)
        original_wake = wakeups.claim(NOW)
        start = {'dateTime': (NOW + timedelta(hours=2)).isoformat()}
        end = {'dateTime': (NOW + timedelta(hours=3)).isoformat()}
        with patch.object(google_calendar, '_access', return_value='fixture'), patch.object(google_calendar, '_events') as request:
            for fields in ({'attendeesOmitted': True}, {'organizer': {}}, {'recurringEventId': 'series'},
                           {'eventType': 'focusTime'}, {'attendees': [{'email': 'guest@example.invalid'}]}):
                request.reset_mock()
                request.return_value = cal | fields
                with self.assertRaises(ValueError):
                    google_calendar.move_private_event('fixture', start, end, original_wake['id'])
                request.assert_called_once()
            conflict = HTTPError('https://example.invalid', 412, 'Stale', {}, None)
            request.side_effect = [cal, conflict]
            with self.assertRaises(HTTPError):
                google_calendar.move_private_event('fixture', start, end, original_wake['id'])
            request.side_effect = [cal, cal | {'start': start, 'end': end, 'etag': '"v2"'}]
            self.assertIsNotNone(google_calendar.move_private_event('fixture', start, end, original_wake['id'])['change'])
            self.assertEqual(request.call_args.kwargs['etag'], '"v1"')
        self.assertEqual(len(activity.pending()), 1)
        wakeups.failed(original_wake['id'], NOW)
        create_app()
        self.wake(NOW, {'action': 'notify', 'message': 'Moved Focus time from 10 AM to noon.', 'reason': 'Receipt'})
        self.assertEqual(activity.pending(), [])
        delivery.route(NOW)
        self.assertEqual(self.client.get('/messages').json[0]['content'], 'Moved Focus time from 10 AM to noon.')

    def test_compaction_recovers_with_originals_and_scoped_clear(self):
        conversation = conversations.resolve()
        with _connection() as conn:
            original = messages.append(conn, conversation, 'user', 'My dog is Milo.', source='app',
                                       now=NOW - timedelta(hours=24, seconds=1))
            boundary = messages.append(conn, conversation, 'user', 'At the cutoff.', source='telegram',
                                       now=NOW - timedelta(hours=24))
        self.assertEqual([r['id'] for r in self.client.get('/messages').json], [boundary['id']])
        self.assertEqual(memory.search_transcript('Milo')['items'], [])
        with patch.object(llm, 'complete', side_effect=RuntimeError('provider down')):
            with self.assertRaises(RuntimeError):
                consolidation.run(NOW)
        self.assertEqual(self.client.get('/data/overview').json['archive_count'], 0)
        create_app()
        fact = {'source_message_id': original['id'], 'topic': 'pet', 'fact': 'The dog is Milo.'}
        with patch.object(llm, 'complete', return_value=SimpleNamespace(content=[
            SimpleNamespace(type='text', text=json.dumps({'summary': 'The user discussed their dog.', 'facts': [fact]}))
        ])) as provider:
            self.assertTrue(consolidation.run(NOW))
            self.assertFalse(consolidation.run(NOW))
            provider.assert_called_once()
        self.assertEqual([r['id'] for r in self.client.get('/data/archive').json['items']], [original['id']])
        self.assertEqual(len(memory.list_memories()), 1)
        self.assertEqual(self.client.post('/data/archive/clear', json={'through_id': 0}).status_code, 409)
        work.create('task', {'title': 'Keep this'})
        self.assertEqual(self.client.post('/data/archive/clear', json={'through_id': original['id']}).json['removed'], 1)
        self.assertEqual(memory.checkpoint_context(), [])
        self.assertEqual(len(memory.list_memories()), 1)
        self.assertEqual(self.client.get('/work/tasks').json['total'], 1)
        with _connection() as conn:
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
            self.assertEqual(conn.execute('PRAGMA integrity_check').fetchone()[0], 'ok')


    def test_work_clear_is_scoped_and_requires_current_preview(self):
        work.create('goal', {'title': 'Clear this goal'})
        overview = self.client.get('/data/overview').json
        task = work.create('task', {'title': 'Clear this task'})
        self.assertEqual(self.client.post('/data/work/clear', json={'preview': overview['work_preview']}).status_code, 409)
        wakeups.save('check', 'Clear task reminder link', due=NOW + timedelta(hours=1), task_id=task['id'])
        messages.create(conversations.resolve(), 'user', 'Keep this message')
        calendar.write_sync([{'id': 'calendar-entry', 'start': {'date': '2030-01-07'},
                              'end': {'date': '2030-01-08'}}], 'sync', full=True)
        preview = self.client.get('/data/overview').json['work_preview']
        self.assertEqual(self.client.post('/data/work/clear', json={'preview': preview}).status_code, 200)
        overview = self.client.get('/data/overview').json
        self.assertEqual((overview['tasks'], overview['goals'], overview['recent_count'], overview['synced_events']), (0, 0, 1, 1))
        self.assertTrue(any(job['state'] == 'cancelled' and job['task_id'] is None for job in wakeups.list_jobs()))
        with _connection() as conn:
            self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])

    def test_fresh_generation_fences_old_actions_and_telegram_updates(self):
        original = self.client.get('/system').json['generation']
        work.create('task', {'title': 'Old data'})
        path = Path(config.DATABASE).with_name('fresh.db')
        with patch.object(config, 'DATABASE', path), patch.dict('os.environ',
             {'MAX_REQUIRE_GENERATION': '1'}):
            client = create_app().test_client()
            generation = client.get('/system').json['generation']
            self.assertNotEqual(generation, original)
            self.assertEqual(client.get('/work/tasks', headers={'X-Max-Generation': original}).status_code, 409)
            self.assertEqual(client.get('/work/tasks', headers={'X-Max-Generation': generation}).json['total'], 0)
            inbound = {'id': 'old', 'text': 'Old pending message', 'sent_at': int((NOW - timedelta(minutes=1)).timestamp())}
            with patch.object(llm, 'message', side_effect=lambda *_: iter(['New reply'])) as model:
                response = client.post('/internal/telegram/inbound', json=inbound, headers=self.bridge)
                self.assertEqual(response.status_code, 200)
                model.assert_not_called()
                for _ in range(2):
                    accepted = client.post('/internal/telegram/inbound', headers=self.bridge,
                                           json=inbound | {'id': 'new', 'sent_at': int((NOW + timedelta(seconds=1)).timestamp())})
                    self.assertEqual(accepted.status_code, 200)
                model.assert_called_once()
            self.assertEqual(len(client.get('/messages', headers={'X-Max-Generation': generation}).json), 2)
