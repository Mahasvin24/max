from datetime import timedelta
import json
from unittest.mock import patch

from features.work import work_tools
from features.calendar import calendar
from features.calendar.plan_tools import review_text
from features.work import work
from database.helpers import _connection
import unittest

import test_trial

NOW = test_trial.NOW


class TrendsTests(unittest.TestCase):
    setUp = test_trial.TrialTests.setUp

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

    def test_area_identity_for_renames_moves_and_legacy_history(self):
        with patch.object(work, 'now', return_value='2030-01-02T10:00:00Z'):
            goal = work.create('goal', {'title': 'School'})
            assignment = work.create('task', {'title': 'Assignment', 'goal_id': goal['id']})
            reading = work.create('task', {'title': 'Reading', 'area': 'School'})
        with _connection() as conn:
            conn.execute("UPDATE work_history SET changes=json_remove(changes,'$.area_id') WHERE entity_type='task'")

        initial = self.client.get('/trends?days=7').json['task_insights']['areas']
        self.assertEqual({row['area_id'] for row in initial}, {assignment['area_id'], reading['area_id']})
        self.assertEqual(len({row['area'] for row in initial}), 2)
        with patch.object(work, 'now', return_value='2030-01-04T10:00:00Z'):
            work.update('goal', goal['id'], {'title': 'Coursework'})
            work.update('task', reading['id'], {'goal_id': goal['id']})
            work.act('task', reading['id'], {'action': 'complete', 'reported_date': '2030-01-03'})

        report = self.client.get('/trends?days=7').json
        areas = {row['area_id']: row for row in report['task_insights']['areas']}
        coursework = areas[assignment['area_id']]
        school = areas[reading['area_id']]
        self.assertEqual((coursework['area'], coursework['created'], coursework['completions']), ('Coursework', 1, 1))
        self.assertEqual((school['area'], school['created'], school['completions']), ('School', 1, 0))
        records = [record for week in report['weeks'] for record in week['records']]
        self.assertEqual([(record['day'], record['area_id']) for record in records], [('2030-01-03', assignment['area_id'])])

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


class DashboardTests(unittest.TestCase):
    setUp = test_trial.TrialTests.setUp

    def test_weighted_milestones_and_area_identity(self):
        milestones = [dict(title=f'Step {i}', weight=w) for i, w in enumerate([10, 20, 35, 20, 15])]
        draft = dict(title='Research', goal={'title': 'Paper'}, milestones=milestones,
                     tasks=[{'title': 'Review'}, {'title': 'Read', 'area': 'School'}])

        def accept(value):
            plan = self.client.post('/plans', json=value).json
            result = self.client.post(f"/plans/{plan['id']}/confirm", json={'version': 1})
            self.assertEqual(result.status_code, 200, result.text)
            return result.json['result']

        result = accept(draft)
        goal = result['goal_id']
        ids = result['milestone_ids']
        task = work.task(result['task_ids'][0])
        standalone = work.task(result['task_ids'][1])
        self.assertEqual(task['area'], 'Paper')
        self.assertEqual((standalone['area'], standalone['goal_id']), ('School', None))
        self.assertEqual(task['area_id'], work.task(ids[0])['area_id'])
        work.update('goal', goal, {'title': 'Conference paper'})
        self.assertEqual(work.task(ids[0])['area'], 'Conference paper')
        for item in (ids[0], ids[2], task['id']):
            work.act('task', item, {'action': 'complete'})
        self.assertEqual(self.client.get('/progress').json['goals'][0]['progress_percent'], 45)
        report = self.client.get('/trends?days=7').json['dashboard']
        self.assertEqual(report['goals'][0]['percent'], 45)
        self.assertEqual(len(report['daily']), 7)
        work.act('task', ids[2], {'action': 'reopen'})
        revised = [m | dict(existing_task_id=i, goal_id=goal) for m, i in zip(milestones, ids)]
        self.assertEqual(accept(dict(title='Reorder', milestones=revised[::-1]))['milestone_ids'], ids[::-1])
        self.assertEqual(self.client.get('/progress').json['goals'][0]['progress_percent'], 10)
        self.assertEqual(self.client.post('/plans', json=draft | {'milestones': milestones[:2]}).status_code, 422)
        with self.assertRaises(ValueError):
            work.update('task', ids[0], {'area': 'School'})
        school = work.update('task', task['id'], {'area': 'School'})
        self.assertIsNone(school['goal_id'])
        self.assertEqual(work.create('task', {'title': 'Quiz', 'area': 'school'})['area_id'], school['area_id'])

    def test_pending_plan_review_matches_confirmation(self):
        payload = {'title': 'Study', 'goal': {'title': 'Paper'},
                   'tasks': [{'title': 'Review'}, {'title': 'Read', 'area': 'School'}]}
        plan = self.client.post('/plans', json=payload).json
        self.assertIn('area Paper', review_text(plan))
        self.assertIn('area School', review_text(plan))
        with _connection() as conn:
            conn.execute("UPDATE plan_versions SET draft=? WHERE plan_id=?", (json.dumps(payload), plan['id']))
        reviewed = self.client.get(f"/plans/{plan['id']}").json
        expected = [task['effective_area'] for task in reviewed['draft']['tasks']]
        confirmed = self.client.post(f"/plans/{plan['id']}/confirm", json={'version': 1})
        self.assertEqual(confirmed.status_code, 200, confirmed.text)
        self.assertEqual([work.task(i)['area'] for i in confirmed.json['result']['task_ids']], expected)

    def test_unweighted_milestone_keeps_membership(self):
        plan = self.client.post('/plans', json={'title': 'Research', 'goal': {'title': 'Paper'},
                                               'milestones': [{'title': 'Outline'}]}).json
        result = self.client.post(f"/plans/{plan['id']}/confirm", json={'version': 1}).json['result']
        task_id = result['milestone_ids'][0]
        with _connection() as conn:
            conn.execute('UPDATE work_tasks SET milestone_weight=NULL,milestone_order=NULL WHERE id=?', (task_id,))
        item = self.client.get(f'/work/tasks/{task_id}').json
        self.assertTrue(item['is_milestone'])
        self.assertIsNone(item['milestone_weight'])
        self.assertEqual(self.client.patch(f'/work/tasks/{task_id}', json={'area': 'School'}).status_code, 422)

    def test_dashboard_midnight_and_upcoming(self):
        calendar.write_sync([{'id': 'study', 'summary': 'Study',
                              'start': {'dateTime': '2030-01-06T23:30:00Z'},
                              'end': {'dateTime': '2030-01-07T01:00:00Z'}}], 'next', full=True)
        with patch.object(work, 'now', return_value=NOW.isoformat()):
            work.create('task', {'title': 'Test', 'due_date': '2030-01-08'})
        daily = self.client.get('/trends?days=7').json['dashboard']['daily']
        self.assertEqual([d['hours'] for d in daily[-2:]], [0.5, 1])
        self.assertEqual(daily[1]['deadlines'], 1)
        self.assertEqual(daily[-1]['created'], 1)
