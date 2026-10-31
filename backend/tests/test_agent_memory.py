"""Temporal memory and wake/delivery behavior with a fake clock and isolated SQLite."""
import os
import sys
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from types import ModuleType
from unittest.mock import patch
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
os.environ.setdefault('GROQ_API_KEY','test-placeholder')
sys.modules.setdefault('agent.system_one',ModuleType('agent.system_one'))
import config
from database import routines as db, memory, proactive, messages, conversations
from agent import llm, routine_tools
from routine_worker import run_once

NOW = datetime(2030,1,7,9,0,tzinfo=timezone.utc)


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = patch.object(config,'DATABASE',os.path.join(self.tmp.name,'test.db'))
        self.path.start()
        self.clock = patch.object(db,'now_utc',return_value=NOW)
        self.now = self.clock.start()
        db.initialize()
        db.save_settings(dict(timezone='UTC',quiet_end='07:00',cutoff='23:00'))

    def tearDown(self):
        self.clock.stop()
        self.path.stop()
        self.tmp.cleanup()

    def source(self,text):
        conversation = conversations.create('User conversation')
        return messages.create(conversation['conversation_id'],'user',text)['id']

    def habit(self):
        group = db.snapshot()['groups'][0]['id']
        db.save_habit(dict(group_id=group,name='Brush',weekdays=list(range(7)),medication=False,due_time='9:00 AM'))
        return group,db.snapshot()['occurrences'][0]['id']

    def model(self, action='wait', message='', minutes=30, before=None):
        def call(messages,tools,dispatch,stream_final):
            if before:
                before()
            value = dispatch('decide_checkin',json.dumps(dict(action=action,message=message,reason='test',minutes=minutes,addressed_follow_up_ids=[r['id'] for r in proactive.commitments()])))
            self.assertEqual(value['status'],'ok')
            self.assertIn('already',dispatch('decide_checkin',json.dumps(dict(action='wait',reason='duplicate')))['error'])
        return patch.object(llm,'run_tools',side_effect=call)

    def test_short_term_defaults_midnight_and_long_term_survives(self):
        memory.save(dict(fact='Sick today',pause_ordinary=True,kind='short_term'))
        memory.save(dict(fact='Bedtime is 11 PM',kind='long_term',topic='bedtime'))
        db.initialize()
        self.assertEqual(len(memory.recall()['memory']),2)
        self.now.return_value += timedelta(days=1)
        self.assertEqual([r['fact'] for r in memory.recall()['memory']],['Bedtime is 11 PM'])

    def test_future_context_does_not_pause_early(self):
        group,occurrence = self.habit()
        memory.save(dict(fact='Rest tomorrow',pause_ordinary=True,valid_from=db.stamp(NOW+timedelta(days=1)),expires_at=db.stamp(NOW+timedelta(days=2))))
        self.assertEqual(memory.recall()['memory'],[])
        self.assertIsNotNone(db.claim_due())

    def test_temporary_override_expires_and_correction_supersedes(self):
        base = memory.save(dict(fact='Bedtime 11 PM',kind='long_term',topic='bedtime'))['id']
        memory.save(dict(fact='Bedtime 11:30 PM this week',kind='short_term',topic='bedtime',expires_at=db.stamp(NOW+timedelta(days=7))))
        memory.save(dict(fact='Bedtime 10:45 PM',kind='long_term',topic='bedtime'),base)
        self.assertNotIn('Bedtime 11 PM',[r['fact'] for r in memory.recall()['memory']])
        self.now.return_value += timedelta(days=8)
        self.assertEqual([r['fact'] for r in memory.recall()['memory']],['Bedtime 10:45 PM'])

    def test_sources_forgetting_and_no_proactive_memory(self):
        source = self.source('I like tea')
        memory.record_episode(source)
        saved = memory.save(dict(fact='Likes tea'),source_message_id=source)['id']
        conversation = conversations.create('Background')
        assistant = messages.create(conversation['conversation_id'],'assistant','The user likes coffee')['id']
        memory.record_episode(assistant)
        self.assertEqual(len(memory.recall('tea',True)['episodes']),1)
        with self.assertRaises(ValueError):
            memory.save(dict(fact='Likes coffee'),source_message_id=assistant)
        memory.forget(saved)
        self.assertEqual(memory.recall('tea',True)['episodes'],[])
        self.assertEqual(memory.recall()['memory'],[])
        with self.assertRaises(ValueError):
            memory.save(dict(fact='Likes tea'),saved)

    def test_correction_removes_old_episode_from_recall(self):
        source = self.source('Bedtime 11 PM')
        memory.record_episode(source)
        saved = memory.save(dict(fact='Bedtime 11 PM'),source_message_id=source)['id']
        memory.save(dict(fact='Bedtime 10 PM'),saved,source_message_id=self.source('Actually bedtime 10 PM'))
        self.assertEqual(memory.recall('bedtime',True)['episodes'],[])

    def test_heartbeat_silent_and_recovery_does_not_replay(self):
        self.now.return_value += timedelta(days=3)
        with self.model() as model:
            self.assertTrue(run_once())
            db.initialize()
            self.assertFalse(run_once())
            self.assertEqual(model.call_count,1)
        self.assertEqual(db.notifications(),[])
        self.assertEqual(len(proactive.history()),1)

    def test_heartbeat_publishes_chat_before_notification(self):
        self.now.return_value += timedelta(minutes=30)
        with self.model('notify','How did your morning go?'):
            self.assertTrue(run_once())
        notice = db.notifications()[0]
        self.assertEqual(notice['kind'],'checkin')
        self.assertEqual(messages.list_for_conversation(notice['conversation_id'])[0]['content'],notice['message'])
        db.acknowledge(notice['id'],'blocked')
        self.assertEqual(db.notifications()[0]['id'],notice['id'])
        db.acknowledge(notice['id'])
        self.assertEqual(db.notifications(),[])
        with db._connection() as c:
            self.assertEqual(c.execute('SELECT delivery_state FROM routine_decisions').fetchone()[0],'requested')

    def test_heartbeat_and_deadline_coalesce_and_pending_is_not_received(self):
        self.habit()
        self.now.return_value += timedelta(minutes=30)
        with self.model('notify','Time to brush') as model:
            self.assertTrue(run_once())
            self.assertFalse(run_once())
            self.assertEqual(model.call_count,1)
        self.assertEqual(len(db.notifications()),1)
        self.assertEqual(len(proactive.history()),1)
        self.now.return_value += timedelta(minutes=30)
        def inspect(messages,tools,dispatch,stream_final):
            self.assertIn('"delivery_state": "pending"',messages[-1]['content'])
            dispatch('decide_checkin',json.dumps(dict(action='wait',reason='test')))
        with patch.object(llm,'run_tools',side_effect=inspect):
            self.assertTrue(run_once())

    def test_completion_race_suppresses_both_chat_and_notice(self):
        _,occurrence = self.habit()
        with self.model('notify','Brush',before=lambda:db.act([occurrence],'done')):
            self.assertTrue(run_once())
        self.assertEqual(conversations.list_all(),[])
        self.assertEqual(db.notifications(),[])

    def test_snooze_skip_and_sickness_stop_targeted_fallback(self):
        _,occurrence = self.habit()
        db.act([occurrence],'snooze',db.stamp(NOW+timedelta(hours=1)))
        with patch.object(llm,'run_tools') as model:
            self.assertFalse(run_once())
            model.assert_not_called()
        self.now.return_value += timedelta(hours=1)
        memory.save(dict(fact='Sick',pause_ordinary=True))
        with patch.object(llm,'run_tools') as model:
            self.assertFalse(run_once())
            model.assert_not_called()

    def test_promised_followup_survives_restart_and_wakes_between_ticks(self):
        saved = proactive.save_commitment('Ask about progress',db.stamp(NOW+timedelta(minutes=5)),db.stamp(NOW+timedelta(hours=1)))
        db.initialize()
        self.now.return_value += timedelta(minutes=5)
        with self.model('notify','How is it going?'):
            self.assertTrue(run_once())
        self.assertEqual(proactive.commitments(),[])
        with db._connection() as c:
            self.assertEqual(c.execute('SELECT state FROM agent_commitments WHERE id=?',(saved['id'],)).fetchone()[0],'addressed')

    def test_cancelled_and_expired_commitments_never_wake(self):
        saved = proactive.save_commitment('Ask',db.stamp(NOW+timedelta(minutes=5)),db.stamp(NOW+timedelta(minutes=10)))
        proactive.cancel_commitment(saved['id'])
        self.now.return_value += timedelta(minutes=5)
        with patch.object(llm,'run_tools') as model:
            self.assertFalse(run_once())
            model.assert_not_called()

    def test_background_yields_to_chat_and_quiet_hours(self):
        from agent.turns import lock
        self.habit()
        with lock, patch.object(llm,'run_tools') as model:
            self.assertFalse(run_once())
            model.assert_not_called()
        self.now.return_value = NOW.replace(hour=23)
        with patch.object(llm,'run_tools') as model:
            self.assertFalse(run_once())
            model.assert_not_called()

    def test_deferrals_are_bounded(self):
        self.habit()
        for _ in range(3):
            with self.model():
                self.assertTrue(run_once())
            self.now.return_value += timedelta(minutes=30)
        with db._connection() as c:
            self.assertEqual([r[0] for r in c.execute('SELECT action FROM routine_decisions ORDER BY created_at')],['wait','wait','notify'])

    def test_night_deferred_start_gets_followup_before_cutoff(self):
        self.now.return_value = NOW.replace(hour=22,minute=30)
        for _ in range(2):
            with self.model(minutes=180):
                self.assertTrue(run_once())
            self.now.return_value += timedelta(minutes=20)
        with db._connection() as c:
            self.assertEqual([r[0] for r in c.execute('SELECT action FROM routine_decisions ORDER BY created_at')],['wait','notify'])
        self.assertEqual(db.notifications(),[])  # Now 11:10 PM.

    def test_repeated_heartbeat_does_not_create_user_memories(self):
        for _ in range(6):
            self.now.return_value += timedelta(minutes=30)
            with self.model():
                run_once()
        self.assertEqual(memory.recall()['memory'],[])
        self.assertEqual(memory.recall('anything',True)['episodes'],[])


    def test_forgotten_sources_cannot_be_reinserted_or_used_as_evidence(self):
        source = self.source('I like tea')
        saved = memory.save(dict(fact='Likes tea'),source_message_id=source)['id']
        memory.forget(saved)
        memory.record_episode(source)
        self.assertEqual(memory.recall('tea',True)['episodes'],[])
        with self.assertRaises(ValueError):
            memory.save(dict(fact='Likes tea'),source_message_id=source)
        history = memory.prepare_history([dict(id=source,role='user',content='I like tea')])
        self.assertNotIn('I like tea',history[0]['content'])
        self.assertEqual(messages.list_for_conversation(conversations.list_all()[0]['conversation_id'])[0]['content'],'I like tea')

    def test_followup_cancelled_while_model_thinks_is_suppressed(self):
        followup = proactive.save_commitment('Ask',db.stamp(NOW+timedelta(minutes=5)),db.stamp(NOW+timedelta(hours=1)))
        self.now.return_value += timedelta(minutes=5)
        with self.model('notify','Checking back',before=lambda:proactive.cancel_commitment(followup['id'])):
            self.assertTrue(run_once())
        self.assertEqual(db.notifications(),[])
        self.assertEqual(conversations.list_all(),[])

    def test_recent_conversation_delays_optional_heartbeat_but_not_due_habit(self):
        self.now.return_value += timedelta(minutes=30)
        proactive.note_interaction()
        with patch.object(llm,'run_tools') as model:
            self.assertFalse(run_once())
            model.assert_not_called()
        self.habit()
        with self.model():
            self.assertTrue(run_once())


    def test_legacy_memory_migration_is_additive_and_idempotent(self):
        with db._connection() as c:
            c.execute('DROP TABLE routine_memory')
            c.execute('CREATE TABLE routine_memory (id INTEGER PRIMARY KEY,fact TEXT NOT NULL,expires_at TEXT,pause_ordinary INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL)')
            c.execute('INSERT INTO routine_memory VALUES(1,?,NULL,0,?)',('Prefers short replies',db.stamp(NOW)))
            c.execute('INSERT INTO routine_memory VALUES(2,?,?,1,?)',('Sick today',db.midnight(),db.stamp(NOW)))
        db.initialize()
        db.initialize()
        facts = {r['id']:r for r in memory.recall()['memory']}
        self.assertEqual(facts[1]['kind'],'long_term')
        self.assertEqual(facts[2]['kind'],'short_term')
        self.assertEqual(facts[1]['fact'],'Prefers short replies')
        self.assertTrue(facts[2]['pause_ordinary'])

    def test_unaddressed_promises_are_not_lost_when_a_routine_is_notified(self):
        self.habit()
        followup = proactive.save_commitment('Ask about a project',db.stamp(NOW+timedelta(minutes=5)),db.stamp(NOW+timedelta(hours=1)))
        self.now.return_value += timedelta(minutes=5)
        def model(messages,tools,dispatch,stream_final):
            dispatch('decide_checkin',json.dumps(dict(action='notify',message='Brush',reason='Routine only',addressed_follow_up_ids=[])))
        with patch.object(llm,'run_tools',side_effect=model):
            self.assertTrue(run_once())
        self.assertEqual(proactive.commitments()[0]['id'],followup['id'])
