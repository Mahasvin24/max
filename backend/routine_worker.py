"""One scheduler for periodic awareness, routine events and promised check-backs."""
import asyncio
import json
import logging
import uuid
from database import routines as db, night, proactive, memory
import config

log = logging.getLogger(__name__)
CHECKIN_TOOL = {'type':'function','function':{
    'name':'decide_checkin', 'description':'Decide once whether this wake deserves a message or should wait silently.',
    'parameters':{'type':'object','properties':{
        'action':{'type':'string','enum':['notify','wait']},
        'message':{'type':'string','maxLength':300},
        'addressed_follow_up_ids':{'type':'array','items':{'type':'integer'},'description':'Only IDs of promised follow-ups actually addressed by this message.'},
        'reason':{'type':'string','minLength':1,'maxLength':500},
        'minutes':{'type':'integer','minimum':20,'maximum':180}},
        'required':['action','reason'],'additionalProperties':False}}}


def run_once():
    from agent.llm import run_tools
    from agent.routine_tools import TOOLS, context, execute
    from agent.turns import lock
    if not lock.acquire(blocking=False):
        return False
    claimed = checked = False
    try:
        now = db.now_utc()
        reasons = proactive.claim(now)
        if reasons is None:
            return False
        claimed = True
        with db._connection() as c:
            if proactive.recent(c,now):
                return False
        candidate = db.claim_due(now)
        if not candidate and not reasons['heartbeat'] and not reasons['commitments']:
            return False
        if not candidate and not reasons['commitments']:
            with db._connection() as c:
                if memory.paused(c,db.stamp(now)):
                    checked = True
                    return False
        checked = True
        reasons['routine'] = candidate
        run_id = str(uuid.uuid4())
        decided = False
        wind_down = candidate and candidate.get('kind') == 'wind_down'
        with db._connection() as c:
            recent = [dict(r) for r in c.execute('''SELECT action,message,reason,created_at,delivery_state,
                message_id,conversation_id FROM routine_decisions ORDER BY created_at DESC LIMIT 5''')]
            chat = [dict(r) for r in c.execute('''SELECT m.id,m.role,substr(m.content,1,1000) AS content,m.created_at,
                EXISTS(SELECT 1 FROM routine_decisions d WHERE d.message_id=m.id) AS proactive
                FROM messages m ORDER BY m.id DESC LIMIT 10''')][::-1]

        chat = memory.prepare_history(chat)

        def decide(action, message='', reason='', minutes=30, addressed_follow_up_ids=None):
            nonlocal decided
            if decided:
                return {'error':'This wake already has a persisted decision'}
            if action not in ('notify','wait') or not reason.strip() or (action=='notify' and not message.strip()):
                return {'error':'Supply notify/wait, a reason, and a message when notifying'}
            if not 20 <= minutes <= 180 or len(message)>300:
                return {'error':'Use 20–180 minutes and a message of at most 300 characters'}
            if action != 'notify':
                addressed_follow_up_ids = []
            result = None
            if candidate:
                if wind_down:
                    result = night.decide(candidate['day'],action,message,reason,minutes,config.MODEL)
                else:
                    result = db.decide(candidate['group_id'],[r['id'] for r in candidate['occurrences']],
                                       action,message,reason,minutes,config.MODEL)
                # A completion/snooze while the model thought must win.
                if result['status'] == 'suppressed':
                    action = 'wait'
                else:
                    action = result['action']
            outcome = proactive.complete(run_id,reasons,action,reason,message,minutes,
                                         decision_id=result.get('id') if result else None,
                                         addressed_follow_up_ids=addressed_follow_up_ids)
            decided = True
            return outcome

        def dispatch(name, arguments):
            try:
                values = json.loads(arguments)
                if name == 'decide_checkin':
                    return decide(**values)
                if name in ('get_routines','search_memory'):
                    return execute(name,arguments,config.MODEL)
                return {'error':'Background turns may only read context and decide whether to check in'}
            except (ValueError, TypeError) as error:
                return {'error':str(error)}

        try:
            tools = [t for t in TOOLS if t['function']['name'] in ('get_routines','search_memory')] + [CHECKIN_TOOL]
            run_tools([{'role':'system','content':context()},
                       {'role':'user','content':
                        'Background wake. Call decide_checkin exactly once. Silence (wait) is often appropriate. '
                        'Include addressed_follow_up_ids only for promises actually addressed in the message. '
                        'Address the specific routine or promised follow-up if present; a heartbeat alone is not a reason to interrupt. '
                        'Without an eligible routine candidate, never use a heartbeat to bypass snoozes, untimed habits, or a bedtime cutoff. '
                        'Use fresh state and active memory. Pending means not submitted; requested only means submitted to macOS, not seen. '
                        'Do not invent personal facts or treat proactive messages as user evidence. '
                        'Do not defer an unfinished obligation merely because a previous notification is pending. '
                        'Avoid repetitive generic check-ins. If the user recently answered, use that context. '
                        + ('This is a wind-down START cue, not an overdue task; allow a follow-up before bedtime. ' if wind_down else '')
                        +json.dumps({'reasons':reasons,'recent_decisions':recent,'recent_chat':chat})}],
                      tools,dispatch,stream_final=False)
        except Exception:
            log.exception('Routine agent failed; applying reminder fallback')
        if not decided:
            if candidate:
                if wind_down:
                    from routine_models import display_clock
                    from zoneinfo import ZoneInfo
                    from datetime import datetime
                    bedtime = datetime.fromisoformat(candidate['bedtime_at']).astimezone(ZoneInfo(db.settings()['timezone'])).strftime('%H:%M')
                    text = 'Time to wind down. Start nightly care and aim to be in bed before '+display_clock(bedtime)+'.'
                else:
                    text = 'Still on your routine: '+', '.join(r['name'] for r in candidate['occurrences'])+'.'
                decide('notify',text[:300],'Agent unavailable; bounded routine fallback',20)
            elif reasons['commitments']:
                decide('notify',('Checking back: '+reasons['commitments'][0]['purpose'])[:300],
                       'Agent unavailable; promised follow-up',30, [reasons['commitments'][0]['id']])
            else:
                decide('wait',reason='No useful model decision; heartbeat stays quiet')
        return True
    finally:
        if claimed:
            proactive.release(checked=checked)
        lock.release()


async def run():
    while True:
        try:
            await asyncio.to_thread(run_once)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception('Agent wake failed')
        await asyncio.sleep(30)


if __name__ == '__main__':
    import database
    logging.basicConfig(level=logging.INFO)
    database.tables.create_tables()
    db.initialize()
    asyncio.run(run())
