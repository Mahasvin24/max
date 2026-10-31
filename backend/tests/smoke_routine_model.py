"""Optional live Groq check using synthetic data in a temporary SQLite database.
Run from backend/: .venv/bin/python tests/smoke_routine_model.py
Requires GROQ_API_KEY; consumes a small number of real model requests.
Use --management to check conversational creation, editing, settings and removal.
Use --timing to check clarification of missing targets and ambiguous AM/PM.
Use --night to check an actual model decision at the nightly wind-down start.
Use --chat-tools to check complete tool JSON followed by a live tool-free text stream.
"""
import sys, tempfile, json, os
from types import ModuleType
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
# This smoke test targets tool use, not Laya conversation routing.
sys.modules['agent.system_one']=ModuleType('agent.system_one')
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1] / '.env')
import config
from database import routines as db
from agent import llm, routine_tools
from routine_worker import run_once

def main():
    with tempfile.TemporaryDirectory() as directory:
        config.DATABASE=os.path.join(directory,'smoke.db')
        db.initialize()
        db.save_settings(dict(timezone='UTC',quiet_end='00:00',cutoff='23:59'))
        group=db.snapshot()['groups'][0]['id']
        db.save_group(dict(name='Morning'),group)
        db.save_habit(dict(group_id=group,name='Brush teeth',weekdays=list(range(7)),medication=False,due_time='12:02 AM'))
        db.save_habit(dict(group_id=group,name='Scheduled medicine',weekdays=list(range(7)),medication=True,due_time='12:02 AM'))
        text=''.join(c.choices[0].delta.content or '' for c in llm.message([{'role':'user','content':"I'm sick today and staying in bed. Please ease off my ordinary routine reminders today."}]))
        state=db.snapshot()
        assert any(m['pause_ordinary'] for m in state['memory']), 'No illness pause was saved'
        assert all(m['expires_at'] for m in state['memory'] if m['pause_ordinary']), 'Temporary context needs expiration'
        eligible=db.claim_due()
        assert eligible and all(r['medication'] for r in eligible['occurrences']), 'Medication was incorrectly paused'
        print('PASS: live streaming tool call saved expiring sickness context; medication remains eligible')
        # Release the test claim and verify a real scheduled turn resolves via the decision tool.
        with db._connection() as c:
            c.execute('UPDATE routine_occurrences SET next_check_at=due_at')
        assert run_once()
        with db._connection() as c:
            decision=c.execute('SELECT model,action FROM routine_decisions ORDER BY created_at DESC LIMIT 1').fetchone()
        assert decision and decision['model']==config.MODEL, 'Scheduled agent fell back instead of using a tool'
        print('PASS: live scheduled agent persisted its notification/defer decision via tool')
        list(llm.message([{'role':'user','content':'I brushed my teeth just now. Please check it off.'}]))
        assert next(o for o in db.snapshot()['occurrences'] if o['name']=='Brush teeth')['status']=='completed'
        print('PASS: live agent checked off the matching occurrence')
        list(llm.message([{'role':'user','content':"I'm feeling better now. Please clear the sickness context and resume my ordinary routine reminders."}]))
        assert not any(m['pause_ordinary'] for m in db.snapshot()['memory']), 'Illness pause was not cleared'
        print('PASS: a new chat recovered and cleared shared sickness memory')


def management():
    original_execute = routine_tools.execute
    def trace(*args, **kwargs):
        result = original_execute(*args, **kwargs)
        print('Tool:', args[0], 'error: '+result['error'] if 'error' in result else 'ok', flush=True)
        return result

    with tempfile.TemporaryDirectory() as directory, patch.object(routine_tools, 'execute', side_effect=trace):
        config.DATABASE = os.path.join(directory, 'management.db')
        db.initialize()
        initial_settings = db.settings()

        def chat(content):
            response = ''.join(c.choices[0].delta.content or '' for c in llm.message([{'role':'user', 'content':content}]))
            print('Agent:', response, flush=True)

        chat('Add a daily habit called Stretch to my Morning routine, to complete by 9:00 AM.')
        habit = next(h for h in db.snapshot()['habits'] if h['name'] == 'Stretch')
        assert habit['weekdays'] == list(range(7)), 'Daily habit was not created'
        print('PASS: live agent created a daily habit through chat', flush=True)

        chat('Rename Stretch to Mobility and make it Monday through Friday only. '
             'Also set my daily routine reminder cutoff to 10:00 PM; keep my timezone and quiet-hours end unchanged.')
        habit = next(h for h in db.snapshot()['habits'] if h['id'] == habit['id'])
        assert habit['name'] == 'Mobility' and habit['weekdays'] == list(range(5)), f'Habit edit did not persist: {db.snapshot()["habits"]}'
        assert db.settings() == dict(initial_settings, cutoff='22:00'), 'Reminder settings were not updated correctly'
        print('PASS: live agent edited the habit and changed reminder settings through chat', flush=True)

        chat('Remove the Mobility habit from my routine.')
        assert not any(h['id'] == habit['id'] for h in db.snapshot()['habits']), 'Habit was not archived'
        print('PASS: live agent archived the habit through chat', flush=True)


def timing():
    original_execute = routine_tools.execute
    def trace(*args, **kwargs):
        result = original_execute(*args, **kwargs)
        print('Tool:', args[0], 'error: '+result['error'] if 'error' in result else 'ok', flush=True)
        return result

    with tempfile.TemporaryDirectory() as directory, patch.object(routine_tools, 'execute', side_effect=trace):
        config.DATABASE = os.path.join(directory, 'timing.db')
        db.initialize()
        transcript = []

        def chat(content):
            transcript.append({'role':'user', 'content':content})
            response = ''.join(c.choices[0].delta.content or '' for c in llm.message(transcript))
            transcript.append({'role':'assistant', 'content':response})
            print('Agent:', response, flush=True)
            return response

        response = chat('Add stretching every day to a group called Daily.')
        assert '?' in response and not db.snapshot()['habits'], 'Agent guessed a deadline instead of clarifying'
        print('PASS: missing target prompted a question without creating a guessed schedule', flush=True)
        response = chat('By 9.')
        assert '?' in response and 'AM' in response.upper() and 'PM' in response.upper() and not db.snapshot()['habits'], 'Agent guessed AM or PM'
        print('PASS: ambiguous time prompted an AM/PM clarification', flush=True)
        chat('9:00 PM.')
        habits = db.snapshot()['habits']
        assert len(habits) == 1 and habits[0]['due_time'] == '9:00 PM', 'Confirmed target did not persist'
        assert all(set(g) == {'id','name'} for g in db.snapshot()['groups']), 'Group acquired a time window'
        print('PASS: confirmed completion target saved on the habit, with untimed groups', flush=True)


def nightly():
    from datetime import datetime, timezone
    with tempfile.TemporaryDirectory() as directory:
        config.DATABASE = os.path.join(directory,'night.db')
        start = datetime.now(timezone.utc).replace(hour=22,minute=30,second=0,microsecond=0)
        with patch.object(db,'now_utc',return_value=start):
            db.initialize()
            db.save_settings(dict(timezone='UTC',quiet_end='07:00',cutoff='23:00'))
            assert run_once(), 'Wind-down session was not eligible at 10:30 PM'
            with db._connection() as c:
                decision = c.execute("SELECT * FROM routine_decisions WHERE kind='wind_down'").fetchone()
            assert decision and decision['model']==config.MODEL, 'Night decision fell back instead of using the tool'
            assert not db.snapshot()['occurrences'], 'Wind-down created fake completion history'
            assert db.notifications(start.replace(hour=23,minute=0)) == [], 'Wind-down notification survived bedtime'
            print('PASS: live agent decided the 10:30 PM wind-down cue; no fake task or notification after 11:00 PM',flush=True)


def chat_tools():
    with tempfile.TemporaryDirectory() as directory:
        config.DATABASE = os.path.join(directory,'chat-tools.db')
        db.initialize()
        calls = []
        original = routine_tools.execute
        def inspect(name, arguments, *args, **kwargs):
            calls.append(name)
            return original(name, arguments, *args, **kwargs)
        with patch.object(routine_tools,'execute',side_effect=inspect):
            chunks = list(llm.message([{'role':'user','content':'Read my routine groups using get_routines and tell me their names. Do not change anything.'}]))
        answer = ''.join(c.choices[0].delta.content or '' for c in chunks)
        assert calls and set(calls)=={'get_routines'}, 'Expected read-only routine tool use'
        assert 'Morning' in answer and 'Night' in answer, 'Tool result was not reflected in final reply'
        print('PASS: live non-streaming tool JSON followed by real final text stream',flush=True)


if __name__ == "__main__":
    if '--timing' in sys.argv:
        timing()
    elif '--management' in sys.argv:
        management()
    elif '--night' in sys.argv:
        nightly()
    elif '--chat-tools' in sys.argv:
        chat_tools()
    else:
        main()
