"""Typed event cards through the actual chat and form endpoints."""
import json
from unittest import TestCase
from unittest.mock import patch
from urllib.error import URLError

from agent import llm
from features.chat import memory
from database.helpers import _connection
import test_trial
from test_work_chat import reply, text_stream


class ChatFormTests(TestCase):
    setUp = test_trial.TrialTests.setUp

    def chat(self, text, form_draft=None, *, supports_forms=True):
        return self.client.post('/messages', json={
            'content': text, 'supports_forms': supports_forms,
            'form_draft': form_draft,
        }, buffered=True)

    def shown(self, tool='show_event_form', fields=None):
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            create.side_effect = [
                reply('search_tools', {'query': tool}, 'form-tools'),
                reply(tool, fields if fields is not None else {'title': 'Seminar'}),
                reply(), text_stream('Fill in the remaining details.'),
            ]
            response = self.chat('Help me schedule a seminar.')
        self.assertIn('event: done', response.text)
        messages = self.client.get('/messages').json
        return messages[-1]['form']

    def test_partial_field_reaches_model_once_and_form_updates_in_thread(self):
        draft = self.shown()
        update = {'id': draft['id'], 'revision': draft['revision'],
                  'fields': {'location': 'Room 104'}}
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            create.side_effect = [
                reply('search_tools', {'query': 'show_event_form'}, 'form-tools'),
                reply('show_event_form', {'start': '2030-01-08T10:00:00Z'}), reply(), text_stream('I added the start time.'),
            ]
            response = self.chat('Start it tomorrow at 10 AM.', update)
            self.assertEqual(response.status_code, 200)
            first = json.dumps(create.call_args_list[0].kwargs['messages'])
            self.assertEqual(first.count('Room 104'), 1)
            self.assertNotIn('Room 104', create.call_args_list[0].kwargs['system'])
        rows = self.client.get('/messages').json
        forms = [row['form'] for row in rows if 'form' in row]
        self.assertEqual(len(forms), 1)
        self.assertEqual(forms[0]['id'], draft['id'])
        self.assertEqual(forms[0]['fields']['location'], 'Room 104')
        self.assertEqual(forms[0]['fields']['start'], '2030-01-08T10:00:00Z')
        self.assertNotIn('Room 104', json.dumps(memory.search_transcript('Room 104')))
        self.assertEqual(self.chat('Try old revision', update).status_code, 409)

    def test_submission_conflict_and_retry_keep_same_event_identity(self):
        draft = self.shown()
        body = {'id': draft['id'], 'revision': draft['revision'], 'fields': {
            'start': '2030-01-08T10:00:00Z', 'end': '2030-01-08T11:00:00Z'}}
        url = '/chat/forms/submit'
        with _connection() as conn:
            conn.execute("UPDATE calendar_connection SET refresh_token='fixture'")
        with patch('features.calendar.google_calendar.configured', return_value=True), patch(
            'features.calendar.google_calendar.create_event', side_effect=[URLError('timeout'), {'id': 'fixture-event'}]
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
        draft = self.shown()
        path = '/chat/forms/discard'
        self.assertEqual(self.client.post(path, json={'id': draft['id'],
                                                    'revision': draft['revision']}).json['state'], 'discarded')
        self.assertNotEqual(self.shown()['id'], draft['id'])
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            create.side_effect = [reply(), text_stream('What time?')]
            self.assertEqual(self.chat('What about the event?', supports_forms=False).status_code, 200)
            self.assertNotIn('show_event_form', str(create.call_args_list[0].kwargs['tools']))

    def test_task_and_goal_forms_submit_once(self):
        path = '/chat/forms/submit'
        goal = self.shown('show_goal_form', {'title': 'Finish research'})
        self.assertEqual(self.client.post(path, json={'id': goal['id'], 'revision': goal['revision']}).json['state'], 'created')
        task = self.shown('show_task_form', {'title': 'Write outline', 'due_date': '2030-01-08'})
        self.assertEqual(len(task['options']), 1)
        body = {'id': task['id'], 'revision': task['revision'], 'fields': {'goal_id': task['options'][0]['id']}}
        for _ in range(2):
            self.assertEqual(self.client.post(path, json=body).json['state'], 'created')
        tasks = self.client.get('/work/tasks').json['items']
        self.assertEqual(tasks[0]['area'], 'Finish research')
        self.assertEqual([(item['title'], item['due_date'], item['goal_id']) for item in tasks],
                         [('Write outline', '2030-01-08', task['options'][0]['id'])])

    def test_task_shortcut_returns_editable_card_and_preserves_changes(self):
        with patch.object(llm, 'client') as provider:
            response = self.chat('Open the task form')
            self.assertIn('event: done', response.text)
            draft = self.client.get('/messages').json[-1]['form']
            self.assertEqual((draft['kind'], draft['state'], draft['fields']), ('task', 'draft', {}))
            update = {'id': draft['id'], 'revision': draft['revision'],
                      'fields': {'title': 'Draft abstract', 'area': 'Research'}}
            self.chat('Can you create a task?', update)
            provider.with_options.assert_not_called()
        cards = [row['form'] for row in self.client.get('/messages').json if 'form' in row]
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]['id'], draft['id'])
        self.assertEqual(cards[0]['fields'], update['fields'])
        self.assertEqual(self.client.get('/work/tasks').json['items'], [])
        self.assertEqual(self.client.post('/chat/forms/submit', json={
            'id': draft['id'], 'revision': cards[0]['revision']}).json['state'], 'created')
        self.assertEqual(self.client.get('/work/tasks').json['items'][0]['title'], 'Draft abstract')

    def test_task_form_available_for_assignment_and_followup(self):
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            for text, fields in [('Add an assignment for my class', {'area': 'Class'}),
                                 ('Call it draft abstract', {'title': 'Draft abstract'})]:
                create.side_effect = [reply('show_task_form', fields), reply(), text_stream('Ready to review.')]
                response = self.chat(text)
                self.assertIn('event: done', response.text)
                self.assertIn('show_task_form', {t['name'] for t in create.call_args_list[0].kwargs['tools']})
                create.reset_mock()
        self.assertEqual(self.client.get('/messages').json[-1]['form']['fields'],
                         {'area': 'Class', 'title': 'Draft abstract'})

    def test_open_task_does_not_overwrite_other_draft(self):
        event = self.shown()
        self.assertIn('Review or discard', self.chat('Add a todo').text)
        self.assertEqual([row['form'] for row in self.client.get('/messages').json if 'form' in row], [event])
