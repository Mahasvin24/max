from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, patch

import test_trial
from agent import llm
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
