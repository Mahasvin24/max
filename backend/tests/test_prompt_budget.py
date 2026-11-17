from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, patch

import test_trial
from agent import llm
from database import conversations, memory, messages
from test_work_chat import reply, text_stream


class PromptBudgetTests(TestCase):
    setUp = test_trial.TrialTests.setUp

    def test_greeting_uses_one_small_request_without_tools_or_history(self):
        provider = MagicMock()
        create = provider.with_options.return_value.messages.create
        create.return_value = text_stream('Hi!')
        history = [{'role': 'user', 'content': 'Old discussion ' * 500}] * 30
        history.append({'role': 'user', 'content': 'Hi Max'})
        with patch.object(llm, 'client', provider):
            self.assertEqual(''.join(llm.message(history)), 'Hi!')
        create.assert_called_once()
        self.assertNotIn('tools', create.call_args.kwargs)
        self.assertEqual(create.call_args.kwargs['messages'], [{'role': 'user', 'content': 'Hi Max'}])

    def test_reply_after_tool_resolution_does_not_call_provider_again(self):
        provider = MagicMock()
        create = provider.with_options.return_value.messages.create
        create.side_effect = [
            reply('load_tools', {'names': ['list_goals']}, 'load'),
            reply('list_goals', {}),
            SimpleNamespace(content=[SimpleNamespace(type='text', text='No goals yet.')], stop_reason='end_turn'),
        ]
        with patch.object(llm, 'client', provider):
            self.assertEqual(''.join(llm.message([{'role': 'user', 'content': 'What are my goals?'}])),
                             'No goals yet.')
        self.assertEqual(create.call_count, 3)
        self.assertEqual([tool['name'] for tool in create.call_args_list[0].kwargs['tools']], ['load_tools'])
        self.assertEqual([tool['name'] for tool in create.call_args.kwargs['tools']], ['load_tools', 'list_goals'])

    def test_saved_feedback_reaches_fresh_chat_and_respects_correction_and_forgetting(self):
        provider = MagicMock()
        create = provider.with_options.return_value.messages.create
        thread = conversations.resolve()
        feedback = messages.create(thread, 'user', 'From now on skip the pep talk.')
        preference = {'fact': 'Skip the pep talk.', 'kind': 'long_term', 'topic': 'communication:encouragement'}
        create.side_effect = [
            reply('load_tools', {'names': ['remember_context']}, 'load'),
            reply('remember_context', preference),
            SimpleNamespace(content=[SimpleNamespace(type='text', text='Got it.')], stop_reason='end_turn'),
        ]
        with patch.object(llm, 'client', provider):
            self.assertEqual(''.join(llm.message([feedback])), 'Got it.')

        self.assertEqual(len(memory.communication_preferences()), 1)
        saved = memory.communication_preferences()[0]
        memory.save({'fact': 'Unrelated fact'}, source_message_id=feedback['id'])
        memory.save({'fact': 'Unsourced style', 'topic': 'communication:detail'})

        def fresh_system():
            create.side_effect = None
            create.return_value = text_stream('Hey.')
            create.reset_mock()
            with patch.object(llm, 'client', provider):
                self.assertEqual(''.join(llm.message([{'role': 'user', 'content': 'Hey'}])), 'Hey.')
            create.assert_called_once()
            return create.call_args.kwargs['system']

        system = fresh_system()
        self.assertIn('Skip the pep talk.', system)
        self.assertNotIn('Unrelated fact', system)
        self.assertNotIn('Unsourced style', system)
        correction = messages.create(thread, 'user', 'Short encouragement is fine.')
        memory.save(preference | {'fact': 'Short encouragement is fine.'}, saved['id'], source_message_id=correction['id'])
        system = fresh_system()
        self.assertIn('Short encouragement is fine.', system)
        self.assertNotIn('Skip the pep talk.', system)
        memory.forget(saved['id'])
        self.assertNotIn('Saved communication preferences', fresh_system())
