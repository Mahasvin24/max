"""Real chat boundary with scripted native Anthropic replies and a temporary DB."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from anthropic.types import ToolUseBlock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('ANTHROPIC_API_KEY','test-placeholder')
import config
from main import create_app
from database import conversations, messages, work
from agent import llm, work_tools


def reply(name=None, values=None, identifier='call-1'):
    blocks=[ToolUseBlock(type='tool_use',id=identifier,name=name,input=values)] if name else []
    return SimpleNamespace(content=blocks,stop_reason='tool_use' if blocks else 'end_turn')


def text_stream(text):
    stream=MagicMock()
    stream.__iter__.return_value=iter([SimpleNamespace(type='content_block_delta',delta=SimpleNamespace(type='text_delta',text=text))])
    return stream


class WorkChatTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=patch.object(config,'DATABASE',Path(self.temp.name)/'test.db')
        self.path.start()
        self.client=create_app().test_client()

    def tearDown(self):
        self.path.stop(); self.temp.cleanup()

    def chat(self,text,steps):
        conversation=conversations.create('Work discussion')
        provider=MagicMock()
        provider.with_options.return_value.messages.create.side_effect=steps
        with patch.object(llm,'client',provider):
            result=self.client.post('/messages',json={'conversation':conversation,'content':text},buffered=True)
        return result,conversation,provider

    def test_acceptance_create_inspect_complete_recall_and_restart(self):
        response,conversation,provider=self.chat('Save my goal Finish project and tasks Read chapter and Write outline.',[
            reply('load_tools',{'names':['list_goals', 'create_goal', 'list_tasks', 'create_tasks']}), reply('list_goals',{}), reply('create_goal',{'title':'Finish project'}),
            reply('list_tasks',{}),reply('create_tasks',{'tasks':[{'title':'Read chapter','goal_id':1},{'title':'Write outline','goal_id':1}]}),
            reply(),text_stream('Saved your goal and two tasks.')])
        self.assertIn('event: done',response.text)
        goals=self.client.get('/work/goals').json['items']
        tasks=self.client.get('/work/tasks').json['items']
        self.assertEqual((len(goals),len(tasks)),(1,2))
        source=messages.list_for_conversation(conversation['conversation_id'])[0]['id']
        self.assertEqual(work.history(dict(entity_type='task',entity_id=tasks[0]['id']))['items'][0]['source_message_id'],source)
        self.client.post(f"/work/tasks/{tasks[0]['id']}/actions",json={'action':'complete'})
        response,other,provider=self.chat('How is my project going?',[
            reply('load_tools',{'names':['list_goals', 'list_tasks']}), reply('list_goals',{'query':'project'}),reply('list_tasks',{'goal_id':1,'status':'all'}),reply(),text_stream('One task is complete and one remains open.')])
        self.assertNotEqual(other['conversation_id'],conversation['conversation_id'])
        self.assertIn('event: done',response.text)
        call=provider.with_options.return_value.messages.create.call_args_list[-1]
        transcript=json.dumps(call.kwargs['messages'])
        self.assertIn('Write outline',transcript)
        self.assertIn('done',transcript)
        self.assertIn('open',transcript)
        create_app()
        self.assertEqual(work.list_records('goal')['items'][0]['completed_task_count'],1)
        self.assertEqual(work.list_records('task',{'status':'all'})['total'],2)

    def test_assistant_suggestions_do_not_write_and_tools_require_user_source(self):
        response,_,_=self.chat('What might help me study?',[
            reply(),text_stream('You could read a chapter. Want to make that a task?')])
        self.assertIn('event: done',response.text)
        self.assertEqual(work.list_records('task')['total'],0)
        self.assertEqual(work.list_records('goal')['total'],0)
        result=work_tools.execute('create_goal',json.dumps({'title':'Unsupported'}))
        self.assertIn('error',result)
        self.assertEqual(work.list_records('goal')['total'],0)
        self.assertIn('Your own suggestions remain',work_tools.CONTEXT)

    def test_written_task_survives_final_stream_failure_without_replay(self):
        with self.assertLogs('routers.chat',level='ERROR'):
            response,_,provider=self.chat('Save a task to read chapter 3.',[
                reply('load_tools',{'names':['list_tasks', 'create_tasks']}), reply('list_tasks',{}),reply('create_tasks',{'tasks':[{'title':'Read chapter 3'}]}),reply(),RuntimeError('stream down')])
        self.assertIn('event: error',response.text)
        self.assertNotIn('event: done',response.text)
        self.assertEqual(work.list_records('task')['total'],1)
        task=work.list_records('task')['items'][0]
        self.assertEqual(work.history(dict(entity_type='task',entity_id=task['id']))['total'],1)
        self.assertEqual(provider.with_options.return_value.messages.create.call_count,5)

    def test_shared_api_tool_rules_partial_updates_and_atomic_batches(self):
        chat=conversations.create('Source')
        user=messages.create(chat['conversation_id'],'user','Create my work')
        source=dict(source_message_id=user['id'])
        goal=work_tools.execute('create_goal',json.dumps({'title':'Write essay'}),**source)
        result=work_tools.execute('create_tasks',json.dumps({'tasks':[{'title':'Read','goal_id':goal['id']},{'title':'Bad','goal_id':999}]}),**source)
        self.assertIn('error',result)
        self.assertEqual(self.client.get('/work/tasks').json['total'],0)
        task=work_tools.execute('create_tasks',json.dumps({'tasks':[{'title':'Read','goal_id':goal['id'],'due_date':'2030-01-10'}]}),**source)['items'][0]
        updated=work_tools.execute('update_task',json.dumps({'task_id':task['id'],'notes':'Notes'}),**source)
        self.assertEqual(updated['due_date'],'2030-01-10')
        done=work_tools.execute('task_action',json.dumps({'task_id':task['id'],'action':'complete','reported_date':'2030-01-09'}),**source)
        from_api=self.client.get('/work/tasks?status=done').json['items'][0]
        self.assertEqual(done,from_api)
        self.assertEqual(done['completed_on'],'2030-01-09')
        self.assertIn('error',work_tools.execute('update_task',json.dumps({'task_id':999,'title':'Missing'}),**source))

    def test_background_turn_cannot_call_work_mutations(self):
        from datetime import datetime, timezone
        from database import routines
        from routine_worker import run_once
        routines.save_settings(dict(timezone='UTC',quiet_end='00:00',cutoff='23:59'))
        def background(messages,tools,dispatch,stream_final):
            self.assertTrue(set(work_tools.DEFINITIONS).isdisjoint(t['function']['name'] for t in tools))
            result=dispatch('create_tasks',json.dumps({'tasks':[{'title':'Unapproved'}]}))
            self.assertIn('error',result)
            dispatch('decide_checkin',json.dumps({'action':'wait','reason':'Nothing to say','minutes':30}))
        with patch.object(routines,'now_utc',return_value=datetime(2030,1,7,9,tzinfo=timezone.utc)), patch.object(llm,'run_tools',side_effect=background) as model:
            self.assertTrue(run_once())
            model.assert_called_once()
        self.assertEqual(work.list_records('task')['total'],0)


if __name__=='__main__': unittest.main()
