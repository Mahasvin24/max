"""Run: .venv/bin/python -m unittest discover -s tests -v (from backend/)."""
import os
import sys
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.setdefault('ANTHROPIC_API_KEY', 'test-placeholder')
import config
from database import routines as db, night, tables, conversations, messages
from agent import llm
from agent import routine_tools
from routers import routines, chat
from main import create_app
from anthropic.types import ToolUseBlock

NOW = datetime(2030,1,7,9,10,tzinfo=timezone.utc)  # Monday


class RoutineTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.database = patch.object(config,'DATABASE',os.path.join(self.directory.name,'test.db'))
        self.database.start()
        self.clock = patch.object(db,'now_utc',return_value=NOW)
        self.clock_mock = self.clock.start()
        db.initialize()
        tables.create_tables()
        db.save_settings(dict(timezone='UTC',quiet_end='07:00',cutoff='23:00'))
        self.group = db.snapshot()['groups'][0]['id']
        self.habit = db.save_habit(dict(group_id=self.group,name='Brush teeth',weekdays=list(range(7)),medication=False,due_time='9:00 AM'))['id']
        self.occurrence = db.snapshot()['occurrences'][0]['id']
        self.app = create_app()
        self.app.testing = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.clock.stop()
        self.database.stop()
        self.directory.cleanup()

    def test_completion_cancels_and_is_idempotent(self):
        db.decide(self.group,[self.occurrence],'notify','Brush now','due')
        self.assertEqual(len(db.notifications()),1)
        db.act([self.occurrence],'done')
        db.act([self.occurrence],'done')
        self.assertEqual(db.notifications(),[])
        occurrence = db.snapshot()['occurrences'][0]
        self.assertEqual(occurrence['status'],'completed')
        self.assertEqual(occurrence['completed_at'],db.stamp(NOW))
        self.assertIsNone(db.claim_due())

    def test_snooze_and_skip(self):
        db.act([self.occurrence],'snooze',db.stamp(NOW+timedelta(hours=1)))
        self.assertIsNone(db.claim_due())
        self.assertIsNotNone(db.claim_due(NOW+timedelta(hours=1)))
        db.act([self.occurrence],'skip')
        self.assertIsNone(db.claim_due(NOW+timedelta(hours=2)))

    def test_pause_preserves_medication_and_expires(self):
        med = db.save_habit(dict(group_id=self.group,name='Medicine',weekdays=[0],medication=True,due_time='9:00 AM'))['id']
        db.remember(dict(fact='Sick today',expires_at=db.stamp(NOW+timedelta(hours=1)),pause_ordinary=True))
        candidate = db.claim_due()
        self.assertEqual([r['habit_id'] for r in candidate['occurrences']],[med])
        db.initialize()  # restart: memory and snapshots survive
        self.assertEqual(len(db.snapshot()['memory']),1)
        self.assertIn('Sick today',routine_tools.context())
        self.assertEqual(len(db.snapshot(NOW+timedelta(hours=2))['memory']),0)
        self.assertEqual(len(db.claim_due(NOW+timedelta(hours=2))['occurrences']),2)

    def test_recovery_leases_spacing_and_cutoff(self):
        self.assertIsNotNone(db.claim_due())
        self.assertIsNone(db.claim_due())
        self.assertIsNotNone(db.claim_due(NOW+timedelta(minutes=3)))
        db.decide(self.group,[self.occurrence],'notify','Still due','test')
        self.assertEqual(db.decide(self.group,[self.occurrence],'notify','duplicate','test')['status'],'suppressed')
        self.assertIsNone(db.claim_due(NOW+timedelta(minutes=19)))
        self.assertIsNotNone(db.claim_due(NOW+timedelta(minutes=20)))
        after_cutoff=NOW.replace(hour=23)
        self.assertIsNone(db.claim_due(after_cutoff))
        self.assertEqual(db.snapshot(after_cutoff)['occurrences'][0]['status'],'missed')
        self.assertEqual(db.notifications(after_cutoff),[])

    def test_snooze_race_suppresses_decision(self):
        candidate=db.claim_due()
        db.act([self.occurrence],'snooze',db.stamp(NOW+timedelta(hours=1)))
        result=db.decide(self.group,[r['id'] for r in candidate['occurrences']],'notify','Too late','test')
        self.assertEqual(result['status'],'suppressed')
        self.assertEqual(db.notifications(),[])

    def test_schedule_edits_preserve_history_and_weekdays(self):
        original=db.snapshot()['occurrences'][0]
        db.save_group(dict(name='Late morning'),self.group)
        db.save_habit(dict(group_id=self.group,name='Brush',weekdays=[0,2],medication=False,due_time='11:00 AM'),self.habit)
        self.assertEqual(db.snapshot()['occurrences'][0]['due_at'],original['due_at'])
        self.assertEqual(db.snapshot()['occurrences'][0]['name'],'Brush teeth')
        tuesday=db.snapshot(NOW+timedelta(days=1))
        self.assertFalse(any(o['day']=='2030-01-08' for o in tuesday['occurrences']))
        wednesday=db.snapshot(NOW+timedelta(days=2))
        occurrence=next(o for o in wednesday['occurrences'] if o['day']=='2030-01-09')
        self.assertEqual(occurrence['name'],'Brush')
        self.assertEqual(occurrence['due_at'],'2030-01-09T11:00:00+00:00')

    def test_outbox_ack_and_stale_recovery(self):
        decision=db.decide(self.group,[self.occurrence],'notify','Brush','due')
        self.assertEqual(db.notifications()[0]['id'],decision['id'])
        db.acknowledge(decision['id'])
        self.assertEqual(db.notifications(),[])
        db.decide(self.group,[self.occurrence],'notify','Brush','due',now=NOW+timedelta(minutes=30))
        self.assertEqual(db.notifications(NOW+timedelta(hours=2)),[])

    def test_validation_and_context_edit_clear(self):
        self.assertEqual(self.client.post('/routines/groups',json=dict(name='Night',start_time='22:00',end_time='08:00')).status_code,422)
        self.assertEqual(self.client.post('/routines/habits',json=dict(group_id=self.group,name='Bad days',weekdays=[9])).status_code,422)
        self.assertEqual(self.client.post('/routines/actions',json=dict(occurrence_ids=[self.occurrence],action='snooze',until='2030-01-07T10:00:00')).status_code,422)
        saved=self.client.post('/routines/memory',json=dict(fact='Sick',expires_at=db.midnight(),pause_ordinary=True)).get_json()
        self.assertEqual(self.client.put('/routines/memory/'+str(saved['id']),json=dict(fact='Better',pause_ordinary=False)).status_code,200)
        self.client.delete('/routines/memory/'+str(saved['id']))
        self.assertEqual(db.snapshot()['memory'],[])

    def test_worker_fallback_respects_memory(self):
        from routine_worker import run_once
        with self.assertLogs('routine_worker',level='ERROR'), patch.object(llm,'run_tools',side_effect=RuntimeError('offline')):
            self.assertTrue(run_once())
        self.assertEqual(len(db.notifications()),1)
        db.remember(dict(fact='Sick today',expires_at=db.midnight(),pause_ordinary=True))
        self.assertEqual(db.notifications(),[])
        with patch.object(llm,'run_tools') as model:
            self.assertFalse(run_once())
            model.assert_not_called()

    def test_chat_tools_can_create_edit_archive_and_configure_routines(self):
        def call(tool_name, **values):
            result = routine_tools.execute(tool_name, json.dumps(values))
            self.assertNotIn('error', result)
            return result

        group = call('save_routine_group', name='After lunch')['id']
        habit = call('save_routine_habit', group_id=group, name='Walk', weekdays=['monday','tuesday','wednesday','thursday','friday'], due_time='1:00 PM')['id']
        call('save_routine_habit', habit_id=habit, group_id=group, name='Stretch', weekdays=['monday','wednesday','friday'], due_time='1:00 PM')
        call('save_routine_group', group_id=group, name='Afternoon')
        state = call('get_routines')
        saved = next(h for h in state['habits'] if h['id'] == habit)
        self.assertEqual(saved['name'], 'Stretch')
        self.assertEqual(saved['weekdays'], ['monday','wednesday','friday'])
        invalid_edit = routine_tools.execute('save_routine_habit', json.dumps(dict(
            id=habit, group_id=group, name='Unexpected duplicate', weekdays=['monday'], due_time='1:00 PM')))
        self.assertIn('error', invalid_edit)
        self.assertEqual(len(db.snapshot()['habits']), len(state['habits']))
        numeric_days = routine_tools.execute('save_routine_habit', json.dumps(dict(
            habit_id=habit, group_id=group, name='Stretch', weekdays=[1,2,3,4,5], due_time='1:00 PM')))
        self.assertIn('error', numeric_days)
        self.assertEqual(next(h for h in db.snapshot()['habits'] if h['id'] == habit)['weekdays'], [0,2,4])
        self.assertEqual(next(g for g in state['groups'] if g['id'] == group), {'id':group,'name':'Afternoon'})
        settings = dict(state['settings'], cutoff='10:00 PM')
        call('save_routine_settings', **settings)
        self.assertEqual(db.settings(), dict(timezone='UTC',quiet_end='07:00',cutoff='22:00'))
        invalid = routine_tools.execute('save_routine_settings', json.dumps(dict(settings, quiet_end='23:00')))
        self.assertIn('error', invalid)
        self.assertEqual(db.settings(), dict(timezone='UTC',quiet_end='07:00',cutoff='22:00'))
        call('archive_routine', kind='habit', identifier=habit)
        call('archive_routine', kind='group', identifier=group)
        state = call('get_routines')
        self.assertFalse(any(h['id'] == habit for h in state['habits']))
        self.assertFalse(any(g['id'] == group for g in state['groups']))

    def test_agent_wait_persists_and_is_not_replaced_by_fallback(self):
        from routine_worker import run_once
        def model(messages, tools, dispatch, stream_final):
            result = dispatch('decide_checkin',json.dumps(dict(
                action='wait',
                reason='Give the user more time',minutes=60)))
            self.assertEqual(result['status'],'ok')
            return 'Waiting'
        with patch.object(llm,'run_tools',side_effect=model):
            self.assertTrue(run_once())
        db.initialize()
        self.assertEqual(db.notifications(),[])
        self.assertIsNone(db.claim_due(NOW+timedelta(minutes=29)))
        self.assertIsNotNone(db.claim_due(NOW+timedelta(minutes=30)))

    def test_untimed_habits_never_get_overdue_or_missed_and_can_be_confirmed(self):
        db.act([self.occurrence], 'done')
        values = dict(group_id=self.group,name='Shower',weekdays=list(range(7)),medication=False)
        habit = db.save_habit(values)['id']
        occurrence = next(o for o in db.snapshot()['occurrences'] if o['habit_id'] == habit)
        self.assertIsNone(occurrence['due_at'])
        self.assertIsNone(db.claim_due())
        self.assertEqual(next(o for o in db.snapshot(NOW.replace(hour=23))['occurrences'] if o['id']==occurrence['id'])['status'], 'pending')
        db.save_habit(dict(values,due_time='10:00 AM'), habit)
        self.assertIsNone(db.claim_due())
        self.assertEqual(db.claim_due(NOW.replace(hour=10))['occurrences'][0]['id'], occurrence['id'])

    def test_groups_are_labels_and_deadlines_belong_to_individual_habits(self):
        self.assertEqual(self.client.post('/routines/groups',json={'name':'Night'}).status_code,200)
        self.assertFalse(any('start_time' in group or 'end_time' in group for group in db.snapshot()['groups']))
        later = db.save_habit(dict(group_id=self.group,name='Shower',weekdays=[0],medication=False,due_time='10:30 AM'))['id']
        self.assertEqual([o['habit_id'] for o in db.claim_due()['occurrences']], [self.habit])
        target = next(h for h in db.snapshot()['habits'] if h['id'] == later)['due_time']
        self.assertEqual(target, '10:30 AM')
        invalid = self.client.post('/routines/habits',json=dict(group_id=self.group,name='Ambiguous',weekdays=[0],due_time='9'))
        self.assertEqual(invalid.status_code,422)

    def test_legacy_group_windows_do_not_become_assumed_habit_targets(self):
        second = db.save_habit(dict(group_id=self.group,name='Read',weekdays=[0],medication=False,due_time='9:00 AM'))['id']
        completed = next(o for o in db.snapshot()['occurrences'] if o['habit_id'] == second)
        db.act([completed['id']], 'done')
        db.decide(self.group,[self.occurrence],'notify','Old reminder','test')
        with db._connection() as c:
            c.execute('ALTER TABLE routine_habits DROP COLUMN due_time')
            c.execute('ALTER TABLE routine_occurrences DROP COLUMN deadline_confirmed')
        db.initialize()
        db.initialize()  # Migration is safe to repeat.
        state = db.snapshot()
        pending = next(o for o in state['occurrences'] if o['id'] == self.occurrence)
        saved = next(o for o in state['occurrences'] if o['id'] == completed['id'])
        self.assertIsNone(pending['due_at'])
        self.assertEqual(saved['status'], 'completed')
        self.assertEqual(saved['due_at'], completed['due_at'])
        self.assertIsNone(db.claim_due())
        self.assertEqual(db.notifications(), [])

    def test_am_pm_clock_validation(self):
        from routine_models import normalize_clock, display_clock
        for value, expected in [('12:00 AM','00:00'),('12:00 PM','12:00'),('9 PM','21:00')]:
            self.assertEqual(normalize_clock(value), expected)
        self.assertEqual(display_clock('00:00'), '12:00 AM')
        self.assertEqual(display_clock('12:00'), '12:00 PM')
        result = routine_tools.execute('save_routine_habit', json.dumps(dict(
            group_id=self.group,name='Ambiguous target',weekdays=['monday'],due_time='9:00')))
        self.assertIn('error', result)
        self.assertFalse(any(h['name']=='Ambiguous target' for h in db.snapshot()['habits']))

    def test_evening_renames_to_night_without_changing_completed_history(self):
        group = next(g['id'] for g in db.snapshot()['groups'] if g['name']=='Night')
        with db._connection() as c:
            c.execute("UPDATE routine_groups SET name='Evening' WHERE id=?", (group,))
            c.execute("DELETE FROM routine_migrations WHERE name='night_group_label'")
        habit = db.save_habit(dict(group_id=group,name='Read',weekdays=[0],medication=False,due_time='9:00 PM'))['id']
        occurrence = next(o for o in db.snapshot()['occurrences'] if o['habit_id']==habit)
        db.act([occurrence['id']], 'done')
        db.initialize()
        db.initialize()
        self.assertEqual(next(g['name'] for g in db.snapshot()['groups'] if g['id']==group), 'Night')
        saved = next(o for o in db.snapshot()['occurrences'] if o['id']==occurrence['id'])
        self.assertEqual(saved['status'], 'completed')
        self.assertEqual(saved['group_name'], 'Evening')

    def test_evening_migration_merges_into_an_existing_night_group(self):
        night = next(g['id'] for g in db.snapshot()['groups'] if g['name']=='Night')
        evening = db.save_group({'name':'Evening'})['id']
        habit = db.save_habit(dict(group_id=evening,name='Brush',weekdays=[0],medication=False,due_time='9:00 PM'))['id']
        db.snapshot()
        with db._connection() as c:
            c.execute("DELETE FROM routine_migrations WHERE name='night_group_label'")
        db.initialize()
        state = db.snapshot()
        self.assertEqual(len([g for g in state['groups'] if g['name']=='Night']), 1)
        self.assertFalse(any(g['name']=='Evening' for g in state['groups']))
        self.assertEqual(next(h['group_id'] for h in state['habits'] if h['id']==habit), night)
        occurrence = next(o for o in state['occurrences'] if o['habit_id']==habit)
        self.assertEqual((occurrence['group_id'],occurrence['group_name']), (night,'Night'))

    def test_night_start_cue_spacing_and_bedtime_stop(self):
        db.act([self.occurrence],'done')
        self.assertIsNone(db.claim_due(NOW.replace(hour=22,minute=29)))
        start = NOW.replace(hour=22,minute=30)
        candidate = db.claim_due(start)
        self.assertEqual(candidate['kind'],'wind_down')
        self.assertEqual(candidate['occurrences'],[])
        day = candidate['day']
        result = night.decide(day,'notify','Start nightly care; aim for bed before 11:00 PM.','Wind-down start',now=start)
        self.assertEqual(result['status'],'ok')
        notice = db.notifications(start)[0]
        self.assertEqual((notice['kind'],notice['occurrence_ids']),('wind_down',[]))
        self.assertIsNone(db.claim_due(start+timedelta(minutes=19)))
        self.assertEqual(db.claim_due(start+timedelta(minutes=20))['kind'],'wind_down')
        bedtime = start.replace(hour=23,minute=0)
        self.assertIsNone(db.claim_due(bedtime))
        self.assertEqual(db.notifications(bedtime),[])
        self.assertEqual(night.decide(day,'notify','Too late','test',now=bedtime)['status'],'suppressed')
        self.assertEqual(len(db.snapshot(bedtime)['occurrences']),1)  # No fake adherence task.

    def test_night_sickness_pause_keeps_medication_eligible(self):
        db.act([self.occurrence],'done')
        group = db.snapshot()['night_plan']['group_id']
        medicine = db.save_habit(dict(group_id=group,name='Medicine',weekdays=[0],medication=True,due_time='10:30 PM'))['id']
        db.remember(dict(fact='Sick tonight',expires_at=db.midnight(),pause_ordinary=True))
        start = NOW.replace(hour=22,minute=30)
        candidate = db.claim_due(start)
        self.assertNotEqual(candidate.get('kind'),'wind_down')
        self.assertEqual([o['habit_id'] for o in candidate['occurrences']],[medicine])
        self.assertEqual(night.decide('2030-01-07','notify','Start','test',now=start)['status'],'suppressed')

    def test_wind_down_cue_does_not_delay_a_medication_target(self):
        db.act([self.occurrence],'done')
        group = db.snapshot()['night_plan']['group_id']
        habit = db.save_habit(dict(group_id=group,name='Medicine',weekdays=[0],medication=True,due_time='10:40 PM'))['id']
        start = NOW.replace(hour=22,minute=30)
        candidate = db.claim_due(start)
        self.assertEqual(candidate['kind'],'wind_down')
        self.assertEqual(candidate['occurrences'],[])
        night.decide(candidate['day'],'notify','Start winding down.','Start cue',now=start)
        due = db.claim_due(start+timedelta(minutes=10))
        self.assertNotEqual(due.get('kind'),'wind_down')
        self.assertEqual([o['habit_id'] for o in due['occurrences']],[habit])

    def test_wind_down_snooze_is_not_completion(self):
        db.act([self.occurrence],'done')
        group = db.snapshot()['night_plan']['group_id']
        habit = db.save_habit(dict(group_id=group,name='Brush',weekdays=[0],medication=False,due_time='10:40 PM'))['id']
        start = NOW.replace(hour=22,minute=30)
        self.clock_mock.return_value = start
        db.reconcile()
        response = self.client.post('/routines/actions',json=dict(occurrence_ids=[],action='snooze',night_day='2030-01-07',until=db.stamp(start+timedelta(minutes=25))))
        self.assertEqual(response.status_code,200)
        self.assertIsNone(db.claim_due(start+timedelta(minutes=20)))
        self.assertEqual(db.claim_due(start+timedelta(minutes=25))['kind'],'wind_down')
        occurrence = next(o for o in db.snapshot()['occurrences'] if o['habit_id']==habit)
        self.assertEqual(occurrence['status'],'pending')
        invalid = self.client.post('/routines/actions',json=dict(occurrence_ids=[],action='done',night_day='2030-01-07'))
        self.assertEqual(invalid.status_code,422)

    def test_night_intent_persists_and_can_be_changed_through_tools(self):
        plan = db.snapshot()['night_plan']
        self.assertEqual((plan['start_time'],plan['bedtime_target']),('10:30 PM','11:00 PM'))
        values = dict(group_id=plan['group_id'],start_time='10:00 PM',bedtime_target='10:45 PM')
        result = routine_tools.execute('save_night_plan',json.dumps(values))
        self.assertNotIn('error',result)
        db.initialize()
        plan = db.snapshot()['night_plan']
        self.assertEqual((plan['start_time'],plan['bedtime_target']),('10:00 PM','10:45 PM'))
        self.assertIn('10:45 PM',routine_tools.context())
        bedtime = NOW.replace(hour=22,minute=45)
        self.assertEqual(night.decide('2030-01-07','notify','Too late','test',now=bedtime)['status'],'suppressed')

    def test_night_start_tracks_local_timezone(self):
        db.act([self.occurrence],'done')
        db.save_settings(dict(timezone='America/Los_Angeles',quiet_end='07:00',cutoff='23:00'))
        start = datetime(2030,1,8,6,30,tzinfo=timezone.utc)  # 10:30 PM Pacific on Jan 7.
        self.assertIsNone(db.claim_due(start-timedelta(minutes=1)))
        candidate = db.claim_due(start)
        self.assertEqual((candidate['kind'],candidate['day']),('wind_down','2030-01-07'))
        self.assertEqual(candidate['bedtime_at'],'2030-01-08T07:00:00+00:00')

    def test_night_worker_uses_bounded_start_decision_tool_and_fallback(self):
        from routine_worker import run_once
        db.act([self.occurrence],'done')
        self.clock_mock.return_value = NOW.replace(hour=22,minute=30)
        def model(messages, tools, dispatch, stream_final):
            self.assertEqual({t['function']['name'] for t in tools},
                             {'get_routines', 'search_memory', 'decide_checkin',
                              'list_wakeups', 'get_wakeup', 'schedule_wakeup'})
            self.assertIn('START cue',messages[-1]['content'])
            self.assertNotIn('error',dispatch('decide_checkin',json.dumps(dict(action='notify',message='Start nightly care; aim for bed before 11:00 PM.',reason='Wind-down start'))))
        with patch.object(llm,'run_tools',side_effect=model):
            self.assertTrue(run_once())
        self.assertEqual(db.notifications()[0]['kind'],'wind_down')
        self.clock_mock.return_value += timedelta(minutes=20)
        with self.assertLogs('routine_worker',level='ERROR'), patch.object(llm,'run_tools',side_effect=RuntimeError('offline')):
            self.assertTrue(run_once())
        self.assertIn('bed before 11:00 PM',db.notifications()[-1]['message'])

    def test_quiet_hours_timezone_and_midnight_expiration(self):
        db.save_settings(dict(timezone='America/Los_Angeles',quiet_end='07:00',cutoff='23:00'))
        self.assertEqual(db.midnight(NOW),'2030-01-08T08:00:00+00:00')
        self.assertIsNone(db.claim_due(NOW.replace(hour=7)))  # 11pm Sunday, cutoff
        self.assertIsNone(db.claim_due(NOW.replace(hour=10)))  # 2am Monday
        db.remember(dict(fact='Sick today',expires_at=db.midnight(NOW),pause_ordinary=True))
        expiry=datetime.fromisoformat(db.midnight(NOW))
        self.assertEqual(db.snapshot(expiry)['memory'],[])

    @staticmethod
    def tool_reply(name=None, arguments=None, call_id='call-1'):
        blocks = []
        if name:
            try:
                arguments = json.loads(arguments)
            except ValueError:
                pass
            # Construct unchecked blocks to exercise malformed provider responses.
            blocks = [ToolUseBlock.model_construct(type='tool_use',id=call_id,name=name,input=arguments)]
        return SimpleNamespace(content=blocks,stop_reason='tool_use' if name else 'end_turn')

    @staticmethod
    def text_event(piece):
        return SimpleNamespace(type='content_block_delta',delta=SimpleNamespace(type='text_delta',text=piece))

    @staticmethod
    def text_stream(*pieces):
        stream = MagicMock()
        stream.__iter__.return_value = iter(RoutineTests.text_event(piece) for piece in pieces)
        return stream

    def post_chat(self, provider, content='Please remember that I am sick today'):
        conversation = conversations.create('Existing chat')
        with patch.object(llm,'client',provider):
            response = self.client.post('/messages',json={'conversation':conversation,'content':content}, buffered=True)
        return response, conversation

    def test_complete_tool_json_then_real_final_chat_sse(self):
        provider = MagicMock()
        provider.with_options.return_value.messages.create.side_effect = [
            self.tool_reply('load_tools','{"names":["remember_context"]}', call_id='load'),
            self.tool_reply('remember_context',json.dumps(dict(fact='Sick today',expires_at=db.midnight(),pause_ordinary=True))),
            self.tool_reply(), self.text_stream("I'll ease off ",'today.')]
        result, conversation = self.post_chat(provider)
        self.assertEqual(result.status_code,200)
        self.assertIn('event: conversation',result.text)
        self.assertIn('event: done',result.text)
        self.assertIn("data: I'll ease off ",result.text)
        self.assertEqual(messages.list_for_conversation(conversation['conversation_id'])[-1]['content'],"I'll ease off today.")
        self.assertTrue(db.snapshot()['memory'][0]['pause_ordinary'])
        self.assertIn('Sick today',routine_tools.context())
        calls = provider.with_options.return_value.messages.create.call_args_list
        self.assertEqual([call.kwargs['stream'] for call in calls],[False,False,False,True])
        self.assertNotIn('tools', calls[-1].kwargs)
        for item in calls[-1].kwargs['messages']:
            if isinstance(item['content'], list):
                self.assertTrue(all(block['type'] not in ('tool_use', 'tool_result') for block in item['content']))
        self.assertEqual(calls[1].kwargs['tools'][1]['input_schema'], routine_tools.DEFINITIONS['remember_context'][0].model_json_schema())
        self.assertTrue(all(m['role'] != 'system' for m in calls[0].kwargs['messages']))

    def test_provider_tool_json_failure_recovers_without_replaying_successful_actions(self):
        import httpx
        from anthropic import APIError as AnthropicAPIError
        failure = AnthropicAPIError('Failed to parse tool call arguments as JSON',request=httpx.Request('POST','https://api.anthropic.com/v1/messages'),body={'code':'tool_use_failed'})
        provider = MagicMock()
        provider.with_options.return_value.messages.create.side_effect = [
            self.tool_reply('load_tools','{"names":["remember_context"]}', call_id='load'),
            self.tool_reply('remember_context',json.dumps(dict(fact='Sick today',expires_at=db.midnight(),pause_ordinary=True))),
            failure, self.tool_reply(), self.text_stream('Saved your context.')]
        response, _ = self.post_chat(provider)
        self.assertIn('event: done',response.text)
        self.assertNotIn('event: error',response.text)
        self.assertEqual(len(db.snapshot()['memory']),1)
        self.assertEqual(provider.with_options.return_value.messages.create.call_count,5)

    def test_invalid_json_is_rejected_before_dispatch_then_repaired(self):
        provider = MagicMock()
        provider.with_options.return_value.messages.create.side_effect = [
            self.tool_reply('load_tools','{"names":["save_routine_group"]}', call_id='load'),
            self.tool_reply('save_routine_group','{"name":"After lunch"'),
            self.tool_reply('save_routine_group','{"name":"After lunch"}'),
            self.tool_reply(), self.text_stream('Created After lunch.')]
        response, _ = self.post_chat(provider,'Create an After lunch group')
        self.assertIn('event: done',response.text)
        self.assertEqual(len([g for g in db.snapshot()['groups'] if g['name']=='After lunch']),1)

    def test_exhausted_provider_failure_is_an_error_event_not_stream_crash(self):
        import httpx
        from anthropic import APIError as AnthropicAPIError
        failure = AnthropicAPIError('Failed to parse tool call arguments as JSON',request=httpx.Request('POST','https://api.anthropic.com/v1/messages'),body={'code':'tool_use_failed'})
        provider = MagicMock()
        provider.with_options.return_value.messages.create.side_effect = [failure,failure]
        with self.assertLogs('routers.chat',level='ERROR'):
            response, conversation = self.post_chat(provider)
        self.assertEqual(response.status_code,200)  # SSE headers were already sent.
        self.assertIn('event: error',response.text)
        self.assertNotIn('event: done',response.text)
        self.assertNotIn('Traceback',response.text)
        self.assertEqual([m['role'] for m in messages.list_for_conversation(conversation['conversation_id'])],['user'])

    def test_failure_after_tools_does_not_report_success_or_lose_applied_change(self):
        provider = MagicMock()
        provider.with_options.return_value.messages.create.side_effect = [
            self.tool_reply('load_tools','{"names":["save_routine_group"]}', call_id='load'),
            self.tool_reply('save_routine_group','{"name":"After lunch"}'),self.tool_reply(),RuntimeError('stream unavailable')]
        with self.assertLogs('routers.chat',level='ERROR'):
            response, _ = self.post_chat(provider,'Create an After lunch group')
        self.assertIn('event: error',response.text)
        self.assertNotIn('event: done',response.text)
        self.assertIn('already completed were kept',response.text)
        self.assertEqual(len([g for g in db.snapshot()['groups'] if g['name']=='After lunch']),1)

    def test_mid_stream_failure_closes_stream_and_emits_terminal_error(self):
        stream = MagicMock()
        def interrupted():
            yield self.text_event('Partial reply')
            raise RuntimeError('Connection dropped while reading provider stream')
        stream.__iter__.side_effect = interrupted
        provider = MagicMock()
        provider.with_options.return_value.messages.create.side_effect = [stream]
        with self.assertLogs('routers.chat',level='ERROR'):
            response, _ = self.post_chat(provider,'Hello')
        self.assertIn('data: Partial reply',response.text)
        self.assertIn('event: error',response.text)
        self.assertNotIn('event: done',response.text)
        stream.close.assert_called_once()


if __name__=='__main__':
    unittest.main()
