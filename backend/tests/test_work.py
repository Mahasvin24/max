"""Durable work records: disposable databases, no model or live database access."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('ANTHROPIC_API_KEY','test-placeholder')
import config
from database import work, conversations, messages, routines
from database.helpers import _connection
from main import create_app


class WorkTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=patch.object(config,'DATABASE',Path(self.temp.name)/'test.db')
        self.path.start()
        self.app=create_app()
        self.client=self.app.test_client()

    def tearDown(self):
        self.path.stop()
        self.temp.cleanup()

    def goal(self,**values):
        return work.create('goal',dict(title='Finish project',**values))

    def task(self,**values):
        return work.create('task',dict(title='Read chapter',**values))

    def history(self,kind,identifier):
        return work.history(dict(entity_type=kind,entity_id=identifier))['items']

    def test_additive_initialization_and_restart_preserve_everything(self):
        conversation=conversations.create('Original chat')
        message=messages.create(conversation['conversation_id'],'user','Keep this')
        group=routines.snapshot()['groups'][0]['id']
        habit=routines.save_habit(dict(group_id=group,name='Read',weekdays=[0],due_time=None,medication=False))
        goal=self.goal()
        task=self.task(goal_id=goal['id'])
        before=self.history('task',task['id'])
        create_app(); work.initialize()
        self.assertEqual(work.list_records('goal')['items'][0]['id'],goal['id'])
        self.assertEqual(work.list_records('task')['items'][0]['id'],task['id'])
        self.assertEqual(self.history('task',task['id']),before)
        self.assertEqual(messages.list_for_conversation(conversation['conversation_id'])[0]['id'],message['id'])
        self.assertEqual(routines.snapshot()['habits'][0]['id'],habit['id'])

    def test_task_fields_migrate_and_batch_validation_is_atomic(self):
        old = self.task(due_date='2030-01-10')
        with _connection() as conn:
            for column in ('area', 'soft_due_date', 'soft_due_at'):
                conn.execute(f'ALTER TABLE work_tasks DROP COLUMN {column}')
        self.client = create_app().test_client()
        route = f"/work/tasks/{old['id']}"
        record = self.client.get(route).json
        self.assertEqual((record['created_at'], record['due_date'], record['area'], record['soft_due_date']),
                         (old['created_at'], '2030-01-10', None, None))
        changes = {'area': '  Math108a ', 'soft_due_date': '2030-01-08'}
        self.assertEqual(self.client.patch(route, json=changes).status_code, 200)
        self.assertEqual(self.client.get('/work/tasks?area=math108a').json['total'], 1)

        first = {'title': 'Research - Find a question', 'soft_due_date': '2030-01-09'}
        invalid = {'title': 'Research - Read the paper', 'due_date': '2030-01-10', 'soft_due_date': '2030-01-11'}
        self.assertEqual(self.client.post('/work/tasks/batch', json={'tasks': [first, invalid]}).status_code, 422)
        self.assertEqual(self.client.get('/work/tasks').json['total'], 1)
        second = invalid | {'soft_due_date': None}
        submission = {'tasks': [first, second], 'request_id': '6296cb51-4ce3-462e-bf7a-56d48f273fa6'}
        response = self.client.post('/work/tasks/batch', json=submission)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual([(item['area'], item['title']) for item in response.json['items']],
                         [('Research', 'Find a question'), ('Research', 'Read the paper')])
        self.assertEqual(self.client.post('/work/tasks/batch', json=submission).json, response.json)
        conflict = self.client.post('/work/tasks/batch', json=submission | {'tasks': [second]})
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(self.client.get('/work/tasks').json['total'], 3)

    def test_api_create_update_filters_pagination_counts_and_search(self):
        response=self.client.post('/work/goals',json=dict(title=' Semester ',description='Writing',target_date='2030-01-31'))
        self.assertEqual(response.status_code,201)
        goal=response.json
        self.assertEqual(goal['title'],'Semester')
        first=self.task(goal_id=goal['id'])
        second=self.task(notes='Literature')
        page=self.client.get('/work/tasks?limit=1&offset=0').json
        self.assertEqual((page['total'],page['limit'],page['offset']),(2,1,0))
        self.assertEqual(page['items'][0]['id'],second['id'])
        self.assertEqual(self.client.get('/work/tasks?limit=1&offset=1').json['items'][0]['id'],first['id'])
        self.assertEqual(self.client.get('/work/tasks?goal_id=none').json['total'],1)
        self.assertEqual(self.client.get(f"/work/tasks?goal_id={goal['id']}").json['items'][0]['id'],first['id'])
        self.assertEqual(self.client.get('/work/tasks?query=LITERATURE').json['total'],1)
        self.assertEqual(self.client.get('/work/tasks?query=%25').json['total'],0)
        self.assertEqual(self.client.get('/work/goals?query=writing').json['total'],1)
        self.client.post(f"/work/tasks/{first['id']}/actions",json={'action':'complete'})
        self.assertEqual(self.client.get('/work/tasks').json['total'],1)
        self.assertEqual(self.client.get('/work/tasks?status=all').json['total'],2)
        self.assertEqual(self.client.get('/work/tasks?status=done').json['total'],1)
        counts=self.client.get('/work/goals').json['items'][0]
        self.assertEqual((counts['open_task_count'],counts['completed_task_count']),(0,1))
        self.client.post(f"/work/goals/{goal['id']}/actions",json={'action':'archive'})
        self.assertEqual(self.client.get('/work/goals').json['total'],0)
        self.assertEqual(self.client.get('/work/goals?status=all').json['total'],1)

    def test_partial_updates_preserve_fields_and_explicit_null_detaches(self):
        goal=self.goal(description='Preserve this',target_date='2030-01-31')
        goal=work.update('goal',goal['id'],{'title':'New title'})
        self.assertEqual(goal['description'],'Preserve this')
        self.assertEqual(goal['target_date'],'2030-01-31')
        task=self.task(goal_id=goal['id'],notes='Keep notes',due_date='2030-01-10')
        task=work.update('task',task['id'],{'title':'Revised'})
        self.assertEqual((task['notes'],task['goal_id'],task['due_date']),('Keep notes',goal['id'],'2030-01-10'))
        task=work.update('task',task['id'],{'goal_id':None})
        self.assertIsNone(task['goal_id'])
        self.assertEqual(self.history('task',task['id'])[0]['changes']['goal_id'],{'before':goal['id'],'after':None})
        count=len(self.history('task',task['id']))
        work.update('task',task['id'],{'title':'Revised'})
        self.assertEqual(len(self.history('task',task['id'])),count)

    def test_deadline_precision_and_completion_recording_time(self):
        day=self.task(due_date='2030-01-10')
        self.assertIsNone(day['due_at'])
        instant=self.task(due_at='2030-01-10T09:30:00-08:00')
        self.assertEqual(instant['due_at'],'2030-01-10T17:30:00Z')
        with patch.object(work,'now',return_value='2030-01-11T18:00:00+00:00'):
            done=work.act('task',day['id'],dict(action='complete',reported_date='2030-01-10'))
        self.assertEqual(done['completed_on'],'2030-01-10')
        self.assertIsNone(done['completed_at'])
        event=self.history('task',day['id'])[0]
        self.assertEqual(event['recorded_at'],'2030-01-11T18:00:00+00:00')
        self.assertEqual(event['reported_date'],'2030-01-10')
        self.assertEqual(event['origin'],'app')
        changed=work.update('task',day['id'],dict(due_date=None,due_at='2030-01-12T10:00:00-08:00'))
        self.assertIsNone(changed['due_date'])
        self.assertEqual(changed['due_at'],'2030-01-12T18:00:00Z')

    def test_status_actions_are_idempotent_and_reopening_retains_history(self):
        task=self.task()
        work.act('task',task['id'],dict(action='complete'))
        completed=self.history('task',task['id'])[0]
        work.act('task',task['id'],dict(action='complete',reported_date='2030-01-01'))
        self.assertEqual(len(self.history('task',task['id'])),2)
        reopened=work.act('task',task['id'],dict(action='reopen'))
        self.assertEqual(reopened['status'],'open')
        self.assertIsNone(reopened['completed_at'])
        work.act('task',task['id'],dict(action='reopen'))
        work.act('task',task['id'],dict(action='cancel'))
        work.act('task',task['id'],dict(action='cancel'))
        history=self.history('task',task['id'])
        self.assertEqual([e['action'] for e in history],['cancel','reopen','complete','created'])
        self.assertEqual(history[2],completed)

    def test_goal_close_and_chat_deletion_never_change_task_outcomes(self):
        chat=conversations.create('Source')
        source=messages.create(chat['conversation_id'],'user','Save my goal and task')
        goal=work.create('goal',{'title':'Goal'},origin='chat',source_message_id=source['id'])
        task=work.create('task',dict(title='Task',goal_id=goal['id']),origin='chat',source_message_id=source['id'])
        work.act('goal',goal['id'],{'action':'complete'})
        work.act('goal',goal['id'],{'action':'archive'})
        self.assertEqual(work.list_records('task')['items'][0]['status'],'open')
        conversations.delete(chat['conversation_id'])
        self.assertEqual(work.list_records('task')['items'][0]['id'],task['id'])
        self.assertIsNone(self.history('task',task['id'])[0]['source_message_id'])
        self.assertEqual(self.history('task',task['id'])[0]['origin'],'chat')

    def test_invalid_batches_and_history_failures_rollback(self):
        goal=self.goal()
        for items in [[{'title':'Valid'},{'title':''}],[{'title':'Valid','goal_id':goal['id']},{'title':'Invalid','goal_id':9999}],[],[{'title':'x'}]*21]:
            with self.assertRaises(ValueError): work.create_tasks(items)
        self.assertEqual(work.list_records('task')['total'],0)
        with patch.object(work,'_history',side_effect=RuntimeError('history unavailable')):
            with self.assertRaises(RuntimeError): self.task()
        self.assertEqual(work.list_records('task')['total'],0)
        task=self.task()
        with patch.object(work,'_history',side_effect=RuntimeError('history unavailable')):
            with self.assertRaises(RuntimeError): work.act('task',task['id'],{'action':'complete'})
        self.assertEqual(work.list_records('task')['items'][0]['status'],'open')
        self.assertEqual(len(self.history('task',task['id'])),1)

    def test_history_pagination_and_batch_success(self):
        tasks=work.create_tasks([{'title':'One'},{'title':'Two'}])
        self.assertEqual(len(tasks),2)
        work.update('task',tasks[0]['id'],{'notes':'Revised'})
        response=self.client.get(f"/work/history?entity_type=task&entity_id={tasks[0]['id']}&limit=1&offset=1")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json['total'],2)
        self.assertEqual(response.json['items'][0]['action'],'created')

    def test_validation_and_unknown_ids_match_http_contract(self):
        task=self.task(due_date='2030-01-10')
        cases=[('post','/work/tasks',{'title':'','status':'done'}),
               ('post','/work/tasks',{'title':'x','goal_id':999}),
               ('post','/work/tasks',{'title':'x','due_at':'2030-01-10T10:00:00'}),
               ('post','/work/tasks',{'title':'x','due_date':'2030-01-10','due_at':'2030-01-10T10:00:00Z'}),
               ('patch',f"/work/tasks/{task['id']}",{'due_at':'2030-01-11T10:00:00Z'}),
               ('patch',f"/work/tasks/{task['id']}",{'notes':None}),
               ('post',f"/work/tasks/{task['id']}/actions",{'action':'reopen','reported_date':'2030-01-01'})]
        for method,url,payload in cases:
            response=getattr(self.client,method)(url,json=payload)
            self.assertEqual(response.status_code,422,(url,response.json))
            self.assertIn('detail',response.json)
        for url in ['/work/tasks?status=missing','/work/tasks?limit=101','/work/tasks?offset=-1','/work/tasks?goal_id=bad','/work/goals?goal_id=1','/work/history']:
            self.assertEqual(self.client.get(url).status_code,422,url)
        self.assertEqual(self.client.patch('/work/tasks/999',json={'title':'x'}).status_code,404)
        self.assertEqual(self.client.post('/work/goals/999/actions',json={'action':'complete'}).status_code,404)
        self.assertEqual(self.client.get('/work/tasks?goal_id=999').status_code,404)
        self.assertEqual(self.client.get('/work/history?entity_type=task&entity_id=999').status_code,404)
        self.assertEqual(self.client.delete(f"/work/tasks/{task['id']}").status_code,405)
        with self.assertRaises(ValueError):
            work.create('task',{'title':'No source'},origin='chat')
        self.assertEqual(work.list_records('task')['total'],1)


if __name__=='__main__': unittest.main()
