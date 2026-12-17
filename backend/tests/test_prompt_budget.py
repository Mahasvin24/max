from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import test_trial
from agent import llm, tool_registry
from features.chat import conversations, memory, messages
from test_work_chat import reply


def answer(text):
    return SimpleNamespace(content=[SimpleNamespace(type='text', text=text)], stop_reason='end_turn')


class PromptBudgetTests(TestCase):
    setUp = test_trial.TrialTests.setUp

    def test_shortlist_routes_common_requests_to_allowed_tools(self):
        entries = tool_registry.catalog(forms=True)
        fixtures = {
            'Hello Max': set(),
            'Did I finish my homework task?': {'get_task'},
            'Reschedule my meeting': {'list_calendar', 'propose_calendar_move'},
            'Update the hard deadline on my task': {'list_tasks', 'update_task'},
        }
        core = {name for name, item in entries.items() if item.owner in tool_registry.ALWAYS}
        for text, expected in fixtures.items():
            with self.subTest(text=text):
                names = {item['function']['name'] for item in tool_registry.initial(text, entries)}
                self.assertTrue(expected <= names - core)
                self.assertLessEqual(len(names - core), 5)
                self.assertTrue(core <= names)
                if not expected:
                    self.assertEqual(names, core)
        for text, name in (('forget my old address', 'forget_context'),
                           ('snooze this task until tomorrow', 'snooze_task_wakeups')):
            self.assertIn(name, {item['function']['name'] for item in tool_registry.initial(text, entries)})
        background = tool_registry.catalog(background=True)
        tools = tool_registry.initial('write a task', background)
        tool_registry.widen({'query': 'create task action complete goal'}, tools, background)
        self.assertNotIn('task_action', {t['function']['name'] for t in tools})

    def test_reply_uses_one_provider_call_after_tool_discovery(self):
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            create.side_effect = [
                reply('search_tools', {'query': 'list goals'}, 'find'),
                reply('list_goals', {}),
                answer('No goals yet.'),
            ]
            self.assertEqual(''.join(llm.message([{'role': 'user', 'content': 'How are things going?'}])),
                             'No goals yet.')
            self.assertEqual(create.call_count, 3)
            self.assertNotIn('list_goals', {t['name'] for t in create.call_args_list[0].kwargs['tools']})
            self.assertIn('list_goals', {t['name'] for t in create.call_args.kwargs['tools']})

    def test_saved_feedback_reaches_chat_and_respects_correction_and_forgetting(self):
        thread = conversations.resolve()
        feedback = messages.create(thread, 'user', 'From now on skip the pep talk.')
        preference = {'fact': 'Skip the pep talk.', 'kind': 'long_term', 'topic': 'communication:encouragement'}
        with patch.object(llm, 'client') as provider:
            create = provider.with_options.return_value.messages.create
            create.side_effect = [reply('remember_context', preference), answer('Got it.')]
            self.assertEqual(''.join(llm.message([feedback])), 'Got it.')
        saved = memory.list_memories()[0]

        def fresh_prompt():
            with patch.object(llm, 'client') as provider:
                create = provider.with_options.return_value.messages.create
                create.return_value = answer('Hey.')
                self.assertEqual(''.join(llm.message([{'role': 'user', 'content': 'Hey'}])), 'Hey.')
                create.assert_called_once()
                return create.call_args.kwargs['system']

        self.assertIn('Skip the pep talk.', fresh_prompt())
        correction = messages.create(thread, 'user', 'Short encouragement is fine.')
        memory.save(preference | {'fact': 'Short encouragement is fine.'}, saved['id'], source_message_id=correction['id'])
        system = fresh_prompt()
        self.assertIn('Short encouragement is fine.', system)
        self.assertNotIn('Skip the pep talk.', system)
        memory.forget(saved['id'])
        self.assertNotIn('Saved communication preferences', fresh_prompt())
