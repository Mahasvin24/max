"""Wake tools, live schedule projection, and delivery with a fixed clock."""
import json
from datetime import timedelta
from unittest import TestCase
from unittest.mock import patch

import test_trial
import accountability
from agent import llm, wake_tools
from database import calendar, delivery, routines, wakeups
from routine_worker import run_once
from test_work_chat import reply, text_stream

NOW = test_trial.NOW

class WakeTests(TestCase):
    setUp = test_trial.TrialTests.setUp

    def schedule(self, **values):
        return wake_tools.execute('schedule_wakeup', json.dumps(values))

    def move_event(self, begins):
        calendar.write_sync([{'id': 'class', 'summary': 'Class',
                              'start': {'dateTime': begins.isoformat()},
                              'end': {'dateTime': (begins + timedelta(hours=1)).isoformat()}}], 'next', full=False)

    def test_time_range_includes_system_wakes_and_foreground_jobs(self):
        group = routines.snapshot()['groups'][0]['id']
        routines.save_habit(dict(group_id=group, name='Read', weekdays=list(range(7)),
                                medication=False, due_time='10:20 AM'))
        task = self.client.post('/work/tasks', json={
            'title': 'Outline', 'due_at': (NOW + timedelta(hours=1)).isoformat()}).json
        plan = self.client.post('/plans', json={'title': 'Study', 'blocks': [{
            'task_id': task['id'], 'starts_at': (NOW + timedelta(minutes=50)).isoformat(),
            'ends_at': (NOW + timedelta(hours=2)).isoformat()}]}).json
        self.assertEqual(self.client.post(f"/plans/{plan['id']}/confirm", json={'version': 1}).status_code, 200)
        self.move_event(NOW + timedelta(hours=1))
        due = NOW + timedelta(minutes=45)
        check = self.schedule(kind='check', note='See whether the draft is done', due_at=due.isoformat())
        result = wakeups.upcoming(NOW + timedelta(minutes=15), due)
        self.assertEqual({job['kind'] for job in result['items']},
                         {'routine', 'task', 'block', 'heartbeat', 'check', 'event'})
        self.assertIn(check['id'], [job['id'] for job in result['items']])
        self.assertFalse(result['truncated'])

    def test_event_reminder_reschedules_after_claimable_and_replaces_default(self):
        begins = NOW + timedelta(minutes=30)
        self.move_event(begins)
        saved = self.schedule(kind='reminder', note='Head to class', event_id='class', offset_minutes=10)
        self.assertEqual(saved['due_at'], (NOW + timedelta(minutes=20)).isoformat())
        self.assertEqual(self.schedule(kind='reminder', note='Head to class', event_id='class', offset_minutes=10), saved)
        url = '/internal/telegram/claim'
        with patch.object(routines, 'now_utc', return_value=NOW + timedelta(minutes=15)):
            delivery.set_channel_status('connected')
            accountability.schedule(routines.now_utc())
            accountability.route(routines.now_utc())
            self.assertIsNone(self.client.post(url, headers=self.bridge).json['item'])
        with patch.object(routines, 'now_utc', return_value=NOW + timedelta(minutes=20)):
            delivery.set_channel_status('connected')
            accountability.schedule(routines.now_utc())
            accountability.route(routines.now_utc())
            self.move_event(begins + timedelta(minutes=15))
            self.assertIsNone(self.client.post(url, headers=self.bridge).json['item'])
        with patch.object(routines, 'now_utc', return_value=NOW + timedelta(minutes=35)):
            delivery.set_channel_status('connected')
            accountability.schedule(routines.now_utc())
            accountability.route(routines.now_utc())
            self.assertEqual(self.client.post(url, headers=self.bridge).json['item'],
                             {'id': f"reminder:{saved['id']}", 'text': 'Head to class'})
            self.assertIsNone(self.client.post(url, headers=self.bridge).json['item'])

    def test_explicit_app_reminder_delivers_without_model_during_quiet_hours(self):
        due = NOW.replace(hour=23)
        saved = self.schedule(kind='reminder', note='Take the book', due_at=due.isoformat())
        with patch.object(routines, 'now_utc', return_value=due), patch.object(llm, 'run_tools') as model:
            accountability.schedule(due)
            accountability.route(due)
            notice, = routines.notifications()
            self.assertEqual(notice['message'], 'Take the book')
            self.assertEqual(notice['id'], f"reminder:{saved['id']}")
            routines.acknowledge(notice['id'])
            self.assertEqual(wakeups.details(saved['id'])['delivery']['delivery_state'], 'requested')
            model.assert_not_called()
        self.assertIn('id', self.schedule(kind='check', note='Check later', due_at=due.isoformat()))

    def test_event_move_holds_pending_app_notice_until_new_time(self):
        begins = NOW + timedelta(minutes=30)
        self.move_event(begins)
        self.schedule(kind='reminder', note='Head to class', event_id='class', offset_minutes=10)
        due = NOW + timedelta(minutes=20)
        with patch.object(routines, 'now_utc', return_value=due):
            accountability.schedule(due)
            accountability.route(due)
            self.move_event(begins + timedelta(minutes=15))
            self.assertEqual(routines.notifications(), [])
            accountability.schedule(due)
        later = due + timedelta(minutes=15)
        with patch.object(routines, 'now_utc', return_value=later):
            accountability.schedule(later)
            accountability.route(later)
            notice, = routines.notifications()
            self.assertEqual(notice['message'], 'Head to class')

    def test_cancelled_event_and_cancelled_wake_never_deliver(self):
        begins = NOW + timedelta(minutes=30)
        self.move_event(begins)
        self.schedule(kind='reminder', note='Head to class', event_id='class', offset_minutes=10)
        due = NOW + timedelta(minutes=20)
        fixed = self.schedule(kind='reminder', note='Bring the book', due_at=due.isoformat())
        self.assertEqual(wakeups.cancel(fixed['id'])['status'], 'cancelled')
        calendar.write_sync([{'id': 'class', 'status': 'cancelled'}], 'next', full=False)
        with patch.object(routines, 'now_utc', return_value=due):
            accountability.schedule(due)
            accountability.route(due)
            self.assertEqual(routines.notifications(), [])

    def test_background_can_schedule_a_check_and_sees_local_time(self):
        routines.save_settings({'timezone': 'America/Los_Angeles', 'quiet_end': '01:00', 'cutoff': '23:00'})
        first = self.schedule(kind='check', note='Assess the outline', due_at=(NOW + timedelta(minutes=5)).isoformat())
        tick = NOW + timedelta(minutes=5)

        def model(messages, tools, dispatch, stream_final):
            self.assertIn('2:05 AM (America/Los_Angeles', messages[0]['content'])
            args = {'kind': 'check', 'note': 'Review the draft', 'due_at': (tick + timedelta(minutes=20)).isoformat()}
            self.assertIn('error', dispatch('schedule_wakeup', json.dumps(args | {'kind': 'reminder'})))
            self.assertIn('id', dispatch('schedule_wakeup', json.dumps(args)))
            self.assertIn('error', dispatch('schedule_wakeup', json.dumps(args | {'note': 'another'})))
            dispatch('decide_checkin', json.dumps({'action': 'wait', 'reason': 'Nothing changed', 'minutes': 10}))

        with patch.object(routines, 'now_utc', return_value=tick), patch.object(llm, 'run_tools', side_effect=model):
            self.assertTrue(run_once())
            items = wakeups.upcoming(tick, tick + timedelta(hours=1))['items']
        self.assertEqual([item['kind'] for item in items], ['check', 'check', 'heartbeat'])
        self.assertEqual(items[0]['id'], first['id'])

    def test_foreground_can_load_schedule_tool_and_gets_local_time(self):
        due = NOW + timedelta(minutes=25)
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            create.side_effect = [
                reply('load_tools', {'names': ['list_wakeups', 'schedule_wakeup']}, 'loader'),
                reply('schedule_wakeup', {'kind': 'reminder', 'note': 'Bring the book',
                                          'due_at': due.isoformat()}),
                reply(), text_stream('I’ll remind you at 10:25 AM.'),
            ]
            self.assertIn('10:25 AM', ''.join(llm.message([
                {'role': 'user', 'content': 'Remind me at 10:25 to bring the book.'}])))
            self.assertIn('10:00 AM (UTC', create.call_args_list[0].kwargs['system'])
        self.assertEqual(wakeups.upcoming(due, due)['items'][0]['note'], 'Bring the book')
