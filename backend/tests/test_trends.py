from datetime import timedelta
import json
from unittest.mock import patch

from agent import work_tools
from database import calendar, routines, work
from database.helpers import _connection
import unittest

import test_trial

NOW = test_trial.NOW


class TrendsTests(unittest.TestCase):
    setUp = test_trial.TrialTests.setUp

    def test_routine_evidence_and_archived_history(self):
        habit = routines.save_habit({'group_id': 1, 'name': 'Read', 'weekdays': list(range(7)),
                                    'medication': False, 'due_time': '8:00 AM'})['id']
        ids = []
        for delta in range(5, -1, -1):
            day = NOW - timedelta(days=delta)
            routines.reconcile(day)
            with _connection() as conn:
                ids.append(conn.execute('SELECT max(id) FROM routine_occurrences').fetchone()[0])
        routines.act([ids[0]], 'done', now=NOW - timedelta(days=5))
        routines.act([ids[1]], 'skip', now=NOW - timedelta(days=4))
        with _connection() as conn:
            conn.execute("UPDATE routine_occurrences SET status='skipped',outcome_source=NULL WHERE id=?", (ids[2],))
        routines.archive('habit', habit)
        response = self.client.get(f'/trends?days=7&habit_id={habit}')
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json
        self.assertEqual(data['habit']['archived'], 1)
        self.assertEqual((data['completed'], data['recorded'], data['unknown'], data['untracked']), (1, 2, 3, 1))
        self.assertEqual([day['outcome'] for day in data['routine_days']],
                         ['untracked', 'completed', 'skipped', 'legacy_skip', 'cutoff_elapsed', 'cutoff_elapsed', 'archived'])
        self.assertEqual(self.client.get('/progress').json['routines'], [])

    def test_task_events_use_reported_date_and_goal_at_time_of_action(self):
        goal = self.client.post('/work/goals', json={'title': 'Study'}).json['id']
        task = self.client.post('/work/tasks', json={'title': 'Read', 'goal_id': goal}).json['id']
        route = f'/work/tasks/{task}'
        self.client.post(route + '/actions', json={'action': 'complete', 'reported_date': '2030-01-06'})
        self.client.patch(route, json={'goal_id': None})
        self.client.post(route + '/actions', json={'action': 'reopen'})
        data = self.client.get(f'/trends?days=7&goal_id={goal}').json
        records = [row for week in data['weeks'] for row in week['records']]
        self.assertEqual([(row['day'], row['action']) for row in records], [('2030-01-06', 'complete')])
        self.assertEqual(data['current_tasks'], [])
        self.assertEqual(self.client.get('/trends?days=15').status_code, 422)

    def test_deadline_weeks_keep_past_deadlines_and_handle_imprecise_completion(self):
        with patch.object(work, 'now', return_value='2030-01-01T10:00:00Z'):
            records = work.create_tasks([
                {'title': 'Math108a - Submit homework', 'soft_due_date': '2030-01-02', 'due_date': '2030-01-03'},
                {'title': 'math108a - Submit quiz', 'due_at': '2030-01-04T14:00:00Z'},
                {'title': 'Math108a - Review notes', 'due_date': '2030-01-06'},
            ])
        finished, timed, overdue = (record['id'] for record in records)
        with patch.object(work, 'now', return_value='2030-01-05T10:00:00Z'):
            work.act('task', finished, {'action': 'complete', 'reported_date': '2030-01-03'})
            work.act('task', timed, {'action': 'complete', 'reported_date': '2030-01-04'})
        with patch.object(work, 'now', return_value='2030-01-07T09:00:00Z'):
            work.update('task', finished, {'area': 'Research', 'due_date': '2030-01-10'})
            work.update('task', overdue, {'due_date': '2030-01-12'})

        result = work_tools.execute('get_task_trends', json.dumps({'days': 7, 'area': 'math108a'}))
        self.assertEqual(len(result['areas']), 1)
        area = result['areas'][0]
        self.assertEqual((area['created'], area['completions'], area['open'], area['hard_overdue']), (3, 2, 1, 0))
        self.assertEqual(result['weeks'][0]['hard_due'], {'on_time': 1, 'missed': 1, 'unknown': 1})
        self.assertEqual(result['weeks'][0]['soft_due'], {'on_time': 0, 'missed': 1, 'unknown': 0})
        self.assertEqual(self.client.get('/trends?days=7').json['task_insights']['weeks'][0]['hard_due'],
                         result['weeks'][0]['hard_due'])

    def test_attendance_snapshot_survives_cache_refresh(self):
        event = {'id': 'class', 'summary': 'Class', 'start': {'dateTime': NOW.isoformat()},
                 'end': {'dateTime': (NOW + timedelta(hours=1)).isoformat()}}
        calendar.write_sync([event], 'first', True)
        calendar.record_attendance('class', NOW, 'attended', 'device')
        calendar.write_sync([], 'second', True)
        with _connection() as conn:
            snapshot = conn.execute('SELECT title,starts_at FROM attendance_event_snapshots').fetchone()
            self.assertEqual(tuple(snapshot), ('Class', NOW.isoformat()))

    def test_replacement_preserves_the_original_block(self):
        block = {'starts_at': '2030-01-08T10:00:00Z', 'ends_at': '2030-01-08T11:00:00Z'}
        first = self.client.post('/plans', json={'title': 'Read', 'tasks': [{'title': 'Chapter 2'}],
                                                'blocks': [block | {'task_index': 0}]}).json
        result = self.client.post(f"/plans/{first['id']}/confirm", json={'version': 1}).json
        with _connection() as conn:
            original = dict(conn.execute('SELECT * FROM work_blocks').fetchone())
        later = self.client.post('/plans', json={'title': 'Move study session', 'blocks': [block | {
            'starts_at': '2030-01-08T10:30:00Z', 'task_id': result['result']['task_ids'][0],
            'replaces_block_id': original['id']}]}).json
        self.assertEqual(self.client.post(f"/plans/{later['id']}/confirm", json={'version': 1}).status_code, 200)
        with _connection() as conn:
            self.assertEqual(conn.execute('SELECT starts_at FROM replaced_work_blocks WHERE id=?',
                                          (original['id'],)).fetchone()[0], original['starts_at'])
            self.assertNotEqual(conn.execute('SELECT id FROM work_blocks').fetchone()[0], original['id'])
