"""Shared chat migration, cross-surface context, and memory retention."""
import json
from datetime import timedelta
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import test_trial
from agent import consolidation, llm
from database import chat_forms, conversations, memory, messages, routines
from database.helpers import _connection
from main import create_app

NOW = test_trial.NOW


class SharedTimelineTests(TestCase):
    setUp = test_trial.TrialTests.setUp

    def test_legacy_migration_preserves_ids_drafts_and_delivery_links(self):
        app = conversations.create('App topic')['conversation_id']
        second = conversations.create('Another topic')['conversation_id']
        telegram = conversations.create('Telegram')['conversation_id']
        retired = conversations.create('Retired')['conversation_id']
        question = messages.create(app, 'user', 'Keep this otherwise private fact')
        reply = messages.create(app, 'assistant', 'Echo of the private fact')
        telegram_message = messages.create(telegram, 'assistant', 'Already sent to Telegram')
        retired_message = messages.create(retired, 'user', 'A retired channel fact')
        memory.save({'fact': 'A retired channel fact'}, source_message_id=retired_message['id'])
        memory.record_episode(retired_message['id'])
        first_draft = chat_forms.show(app, reply['id'], None, 'task', {'title': 'Keep draft fields'})
        second_draft = chat_forms.show(second, None, None, 'calendar_event', {'title': 'Needs submission'})
        with _connection() as conn:
            conn.execute('DELETE FROM shared_conversation')
            conn.execute('CREATE TABLE whatsapp_thread(conversation_id INTEGER)')
            conn.execute('INSERT INTO whatsapp_thread VALUES(?)', (retired,))
            conn.execute('UPDATE telegram_thread SET conversation_id=?', (telegram,))
            conn.execute("UPDATE chat_forms SET state='submitting' WHERE id=?", (second_draft['id'],))
            conn.execute('INSERT INTO memory_suppressed_sources VALUES(?)', (question['id'],))
            conn.execute("""INSERT INTO outreach(key,kind,ready_at,expires_at,text,state,channel,message_id)
                VALUES('already-sent','reply',?,?,?,'submitted','telegram',?)""",
                (question['created_at'], question['created_at'], 'Already sent to Telegram', telegram_message['id']))
            conn.execute('ALTER TABLE messages DROP COLUMN source')
            conn.execute('ALTER TABLE messages DROP COLUMN reply_to_id')

        for _ in range(2):
            client = create_app().test_client()
            timeline = client.get('/messages').json
            self.assertEqual([row['id'] for row in timeline], [question['id'], reply['id'], telegram_message['id']])
            self.assertEqual(timeline[0]['created_at'], question['created_at'])
            self.assertEqual(timeline[0]['source'], 'unknown')
            self.assertEqual(timeline[1]['reply_to_id'], question['id'])
            self.assertEqual(timeline[1]['form']['state'], 'discarded')
            self.assertEqual(timeline[1]['form']['fields']['title'], 'Keep draft fields')
            self.assertEqual(timeline[2]['source'], 'telegram')
            canonical = conversations.resolve()
            self.assertEqual(chat_forms.active(canonical)['id'], second_draft['id'])
            self.assertEqual(client.get(f'/messages?conversation_id={app}').json, timeline)
            self.assertEqual(client.get(f'/messages?conversation_id={retired}').status_code, 404)
            self.assertEqual(memory.recall('retired', include_episodes=True)['episodes'], [])
            self.assertEqual(memory.recall('retired')['memory'], [])
            self.assertEqual(memory.search_transcript('retired')['items'], [])
            self.assertEqual(memory.search_transcript('private')['items'], [])
            self.assertIn('private fact', timeline[0]['content'])
            with _connection() as conn:
                self.assertEqual(conn.execute("SELECT message_id FROM outreach WHERE key='already-sent'").fetchone()[0],
                                 telegram_message['id'])
                self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
        with patch.object(llm, 'message', return_value=iter(['Saved to the shared timeline'])):
            result = client.post('/messages', json={'conversation': conversations.shared_listing()[0] |
                                                   {'conversation_id': second}, 'content': 'Legacy send'}, buffered=True)
        self.assertIn('event: done', result.text)
        self.assertEqual(client.get('/messages').json[-2]['conversation_id'], canonical)

    def test_migration_stops_before_merging_multiple_submitting_forms(self):
        with _connection() as conn:
            conn.execute('DELETE FROM shared_conversation')
        conversation_ids = [conversations.create(title)['conversation_id'] for title in ('First', 'Second')]
        for identifier in conversation_ids:
            messages.create(identifier, 'user', 'Original')
            chat_forms.show(identifier, None, None, 'calendar_event', {})
        with _connection() as conn:
            conn.execute("UPDATE chat_forms SET state='submitting'")
        with self.assertRaisesRegex(RuntimeError, 'Reconcile'):
            conversations.initialize_shared()
        with _connection() as conn:
            self.assertIsNone(conversations.shared_id(conn))
            self.assertEqual(conn.execute('SELECT count(*) FROM conversation_aliases').fetchone()[0], 0)
            self.assertEqual([row[0] for row in conn.execute('SELECT conversation_id FROM messages ORDER BY id')],
                             conversation_ids)

    def test_recent_context_budget_timestamps_and_forgotten_reply(self):
        identifier = conversations.resolve()
        with _connection() as conn:
            old = messages.append(conn, identifier, 'user', 'Older search needle', source='app',
                                  now=NOW - timedelta(hours=48, seconds=1))
            edge = messages.append(conn, identifier, 'user', 'At the cutoff', source='telegram',
                                   now=NOW - timedelta(hours=48))
            effect = messages.append(conn, identifier, 'user', 'Private statement', source='app', now=NOW)
            messages.append(conn, identifier, 'assistant', 'Private statement repeated', source='app',
                            now=NOW, reply_to_id=effect['id'])
            conn.execute('INSERT INTO memory_suppressed_sources VALUES(?)', (effect['id'],))

        triggering = messages.create(identifier, 'user', 'What did we discuss?')
        messages.create(identifier, 'user', 'Another device sent this later')
        history = llm.recent_history(messages.history(identifier, triggering['id']))
        rendered = json.dumps(history, ensure_ascii=False)
        self.assertIn(edge['created_at'], rendered)
        self.assertIn('telegram', rendered)
        self.assertNotIn('Older search needle', rendered)
        self.assertNotIn('Private statement', rendered)
        self.assertNotIn('Another device', rendered)
        self.assertEqual(memory.search_transcript('search needle')['items'][0]['id'], old['id'])
        self.assertEqual(memory.search_transcript('search needle', recent=True)['items'], [])

        large = messages.create(identifier, 'user', '🌿' * (memory.HISTORY_BYTES // 4))
        recent = messages.create(identifier, 'assistant', 'Small complete reply')
        latest = messages.create(identifier, 'user', 'Keep the whole latest message' * 2000)
        budgeted = messages.history(identifier, latest['id'])
        self.assertEqual([row['id'] for row in budgeted], [recent['id'], latest['id']])
        self.assertEqual(budgeted[-1]['content'], latest['content'])
        self.assertNotIn(large['id'], [row['id'] for row in budgeted])

    def test_app_and_telegram_context_pagination_and_stable_sse_ids(self):
        with patch.object(llm, 'message', side_effect=lambda *args, **kwargs: iter(['Reply'])) as agent:
            first = self.client.post('/messages', json={'content': 'Same'}, buffered=True)
            self.client.post('/internal/telegram/inbound', json={'id': 'fixture:1', 'text': 'Same'}, headers=self.bridge)
            last = self.client.post('/messages', json={'content': 'Same'}, buffered=True)
        rows = self.client.get('/messages').json
        self.assertEqual([row['source'] for row in rows], ['app', 'app', 'telegram', 'telegram', 'app', 'app'])
        self.assertEqual(agent.call_args_list[1].args[0][0]['id'], rows[0]['id'])
        self.assertEqual(agent.call_args_list[2].kwargs['messages'][-2]['id'], rows[3]['id'])
        self.assertEqual(self.client.get('/messages?limit=2').json, rows[-2:])
        self.assertEqual(self.client.get(f"/messages?before_id={rows[-2]['id']}&limit=2").json, rows[2:4])
        self.assertEqual(self.client.get(f"/messages?after_id={rows[1]['id']}&limit=2").json, rows[2:4])
        for response, user_row in ((first, rows[0]), (last, rows[4])):
            accepted = json.loads(response.text.split('event: conversation\ndata: ')[1].split('\n', 1)[0])
            self.assertEqual(accepted['message']['id'], user_row['id'])
            self.assertEqual(accepted['message']['created_at'], user_row['created_at'])

    def test_consolidation_retries_bad_output_and_saves_only_batch_user_evidence(self):
        identifier = conversations.resolve()
        with _connection() as conn:
            old = NOW - timedelta(hours=48)
            withdrawn = messages.append(conn, identifier, 'user', 'Ignore this', source='app', now=old)
            conn.execute('INSERT INTO memory_suppressed_sources VALUES(?)', (withdrawn['id'],))
            fact = messages.append(conn, identifier, 'user', 'I study on the third floor', source='telegram', now=old)
            assistant = messages.append(conn, identifier, 'assistant', 'I prefer music', source='app', now=old)
            recent = messages.append(conn, identifier, 'user', 'Today only', source='app', now=NOW)

        def model_response(value):
            return SimpleNamespace(content=[SimpleNamespace(type='text', text=value)])

        facts = {'facts': [
            {'source_message_id': fact['id'], 'topic': 'place', 'fact': fact['content']},
            {'source_message_id': assistant['id'], 'topic': 'music', 'fact': assistant['content']},
            {'source_message_id': recent['id'], 'topic': 'today', 'fact': recent['content']},
        ]}
        with patch.object(llm, 'complete', side_effect=[model_response('bad JSON'), model_response(json.dumps(facts))]) as model:
            with self.assertRaises(ValueError):
                consolidation.run(NOW)
            self.assertEqual(memory.recall()['memory'], [])
            consolidation.run(NOW)
            consolidation.run(NOW)
        self.assertEqual(model.call_count, 2)
        prompt = model.call_args.args[0][-1]['content']
        self.assertEqual([row['id'] for row in json.loads(prompt)['messages']], [fact['id']])
        self.assertEqual([row['fact'] for row in memory.recall()['memory']], [fact['content']])
