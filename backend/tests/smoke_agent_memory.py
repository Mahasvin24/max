"""Real Groq checks with synthetic data: run with optional --wake."""
import os, sys, tempfile
from pathlib import Path
from types import ModuleType
from datetime import datetime, timezone
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.modules['agent.system_one'] = ModuleType('agent.system_one')
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[1]/'.env')
import config
from database import routines as db, memory, messages, conversations, proactive
from agent import llm
from routine_worker import run_once

with tempfile.TemporaryDirectory() as directory:
    config.DATABASE = os.path.join(directory,'smoke.db')
    with patch.object(db,'now_utc',return_value=datetime(2030,1,7,22,30,tzinfo=timezone.utc)):
        db.initialize()
        db.save_settings(dict(timezone='UTC',quiet_end='07:00',cutoff='23:00'))
        if '--wake' in sys.argv:
            assert run_once()
            assert len(proactive.history())==1
            with db._connection() as c:
                decision = c.execute('SELECT * FROM routine_decisions').fetchone()
                assert decision and decision['model']==config.MODEL, 'Model fell back'
                if decision['action']=='notify':
                    assert decision['message_id'] and decision['conversation_id']
                    assert messages.list_for_conversation(decision['conversation_id'])[-1]['content']==decision['message']
            assert not run_once(), 'Duplicate wake after persisted decision'
            print('PASS: real scheduled tool decision, shared chat publication when notifying, duplicate suppression',flush=True)
        else:
            conversation = conversations.create('Synthetic memory test')
            source = messages.create(conversation['conversation_id'],'user',
                'Please remember long-term that I prefer short, direct check-ins. Use the memory tool now.')
            chunks = list(llm.message(messages.list_for_conversation(conversation['conversation_id'])))
            answer = ''.join(c.choices[0].delta.content or '' for c in chunks)
            facts = memory.recall()['memory']
            assert facts and facts[0]['kind']=='long_term' and facts[0]['source_message_id']==source['id'], facts
            assert answer
            db.initialize()
            assert facts[0]['fact'] in __import__('agent.routine_tools',fromlist=['context']).context()
            print('PASS: real agent saved sourced long-term memory, streamed reply, and recalled it after restart',flush=True)
