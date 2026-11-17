"""Typed event cards through the actual chat and form endpoints."""
import json
from unittest import TestCase
from unittest.mock import patch
from urllib.error import URLError

from agent import llm, routine_tools
from database import conversations, memory
from database.helpers import _connection
import test_trial
from test_work_chat import reply, text_stream


class ChatFormTests(TestCase):
    setUp = test_trial.TrialTests.setUp

    def chat(self, conversation, text, form_draft=None, *, supports_forms=True):
        return self.client.post('/messages', json={
            'conversation': conversation, 'content': text, 'supports_forms': supports_forms,
            'form_draft': form_draft,
        }, buffered=True)

    def shown(self, conversation, tool='show_event_form', fields=None):
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            create.side_effect = [
                reply('load_tools', {'names': [tool]}, 'form-tools'),
                reply(tool, fields if fields is not None else {'title': 'Seminar'}),
                reply(), text_stream('Fill in the remaining details.'),
            ]
            response = self.chat(conversation, 'Help me schedule a seminar.')
        self.assertIn('event: done', response.text)
        messages = self.client.get(f"/messages?conversation_id={conversation['conversation_id']}").json
        return messages[-1]['form']

    def test_partial_field_reaches_model_once_and_form_updates_in_thread(self):
        conversation = conversations.shared_listing()[0]
        draft = self.shown(conversation)
        update = {'id': draft['id'], 'revision': draft['revision'],
                  'fields': {'location': 'Room 104'}}
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            create.side_effect = [
                reply('load_tools', {'names': ['show_event_form']}, 'form-tools'),
                reply('show_event_form', {'start': '2030-01-08T10:00:00Z'}), reply(), text_stream('I added the start time.'),
            ]
            response = self.chat(conversation, 'Start it tomorrow at 10 AM.', update)
            self.assertEqual(response.status_code, 200)
            first = json.dumps(create.call_args_list[0].kwargs['messages'])
            self.assertEqual(first.count('Room 104'), 1)
            self.assertNotIn('Room 104', create.call_args_list[0].kwargs['system'])
        rows = self.client.get(f"/messages?conversation_id={conversation['conversation_id']}").json
        forms = [row['form'] for row in rows if 'form' in row]
        self.assertEqual(len(forms), 1)
        self.assertEqual(forms[0]['id'], draft['id'])
        self.assertEqual(forms[0]['fields']['location'], 'Room 104')
        self.assertEqual(forms[0]['fields']['start'], '2030-01-08T10:00:00Z')
        self.assertNotIn('Room 104', json.dumps(memory.search_transcript('Room 104')))
        self.assertEqual(self.chat(conversation, 'Try old revision', update).status_code, 409)

    def test_submission_conflict_and_retry_keep_same_event_identity(self):
        conversation = conversations.shared_listing()[0]
        draft = self.shown(conversation)
        body = {'id': draft['id'], 'revision': draft['revision'], 'fields': {
            'start': '2030-01-08T10:00:00Z', 'end': '2030-01-08T11:00:00Z'}}
        url = f"/conversations/{conversation['conversation_id']}/forms/submit"
        other = conversations.create('Other')['conversation_id']
        self.assertEqual(self.client.post(f'/conversations/{other}/forms/submit', json=body).status_code, 404)
        with _connection() as conn:
            conn.execute("UPDATE calendar_connection SET refresh_token='fixture'")
        with patch('google_calendar.configured', return_value=True), patch(
            'google_calendar.create_event', side_effect=[URLError('timeout'), {'id': 'fixture-event'}]
        ) as create:
            self.assertEqual(self.client.post(url, json=body | {'revision': 999}).status_code, 409)
            self.assertEqual(self.client.post(url, json=body).json['state'], 'submitting')
            result = self.client.post(url, json=body | {'fields': {'title': 'Changed after send'}}).json
            self.assertEqual(result['state'], 'created')
            self.assertEqual(result['fields']['title'], 'Seminar')
            self.assertEqual(create.call_args_list[0], create.call_args_list[1])
            self.assertEqual(self.client.post(url, json=body).json, result)
            self.assertEqual(create.call_count, 2)

    def test_discard_and_legacy_client(self):
        conversation = conversations.shared_listing()[0]
        draft = self.shown(conversation)
        path = f"/conversations/{conversation['conversation_id']}/forms/discard"
        self.assertEqual(self.client.post(path, json={'id': draft['id'],
                                                    'revision': draft['revision']}).json['state'], 'discarded')
        self.assertNotEqual(self.shown(conversation)['id'], draft['id'])
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            create.side_effect = [reply(), text_stream('What time?')]
            self.assertEqual(self.chat(conversation, 'What about the event?', supports_forms=False).status_code, 200)
            self.assertNotIn('show_event_form', str(create.call_args_list[0].kwargs['tools']))

    def test_model_memory_is_small_and_relevant(self):
        for i in range(18):
            memory.save({'fact': f'Unrelated note {i} ' + 'extra ' * 30, 'kind': 'long_term'})
        memory.save({'fact': 'Seminar is usually in Room 104', 'kind': 'long_term'})
        result = routine_tools.execute('search_memory', '{"query":"seminar"}')
        self.assertEqual(len(result['memory']), 1)
        self.assertNotIn('updated_at', result['memory'][0])
        self.assertLess(len(json.dumps(result)), 220)
        self.assertNotIn('Seminar', routine_tools.context())

    def test_routine_task_and_goal_forms_submit_once(self):
        from database import routines

        conversation = conversations.shared_listing()[0]
        identifier = conversation['conversation_id']
        path = f'/conversations/{identifier}/forms/submit'
        group = routines.snapshot()['groups'][0]
        habit = self.shown(conversation, 'show_routine_form', {'name': 'Read', 'weekdays': [0, 2, 4]})
        self.assertIn(group, habit['options'])
        body = {'id': habit['id'], 'revision': habit['revision'], 'fields': {'group_id': group['id']}}
        self.assertEqual(self.client.post(path, json=body).status_code, 422)
        body['fields']['due_time'] = '9:00 AM'
        body['fields']['location'] = None
        for _ in range(2):
            self.assertEqual(self.client.post(path, json=body).json['state'], 'created')
        habits = routines.snapshot()['habits']
        self.assertEqual(len(habits), 1)
        self.assertEqual(habits[0]['weekdays'], [0, 2, 4])
        self.assertEqual(habits[0]['due_time'], '9:00 AM')

        goal = self.shown(conversation, 'show_goal_form', {'title': 'Finish research'})
        self.assertEqual(self.client.post(path, json={'id': goal['id'], 'revision': goal['revision']}).json['state'], 'created')
        task = self.shown(conversation, 'show_task_form', {'title': 'Write outline', 'due_date': '2030-01-08'})
        self.assertEqual(len(task['options']), 1)
        body = {'id': task['id'], 'revision': task['revision'], 'fields': {'goal_id': task['options'][0]['id']}}
        for _ in range(2):
            self.assertEqual(self.client.post(path, json=body).json['state'], 'created')
        tasks = self.client.get('/work/tasks').json['items']
        self.assertEqual([(item['title'], item['due_date'], item['goal_id']) for item in tasks],
                         [('Write outline', '2030-01-08', task['options'][0]['id'])])
