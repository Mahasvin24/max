"""One scheduler for periodic awareness, routine events and promised check-backs."""
import asyncio
import json
import logging
import uuid
from datetime import timedelta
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
        'minutes':{'type':'integer','minimum':1,'maximum':180}},
        'required':['action','reason'],'additionalProperties':False}}}


def run_once():
    from agent.llm import run_tools
    from agent.routine_tools import TOOLS, context, execute
    from agent import plan_tools, wake_tools, work_tools
    from database import wakeups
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
        scheduled = False
        wind_down = candidate and candidate.get('kind') == 'wind_down'
        with db._connection() as c:
            recent = [dict(r) for r in c.execute('''SELECT action,message,created_at,delivery_state
                FROM routine_decisions ORDER BY created_at DESC LIMIT 3''')]
            chat = [dict(r) for r in c.execute('''SELECT m.id,m.role,substr(m.content,1,400) AS content,m.created_at,m.source,m.reply_to_id,
                EXISTS(SELECT 1 FROM routine_decisions d WHERE d.message_id=m.id) AS proactive
                FROM messages m WHERE m.conversation_id=(SELECT conversation_id FROM shared_conversation)
                AND julianday(m.created_at) BETWEEN julianday(?) AND julianday(?) ORDER BY m.id DESC LIMIT 6''',
                (db.stamp(now - timedelta(hours=memory.RECENT_HOURS)), db.stamp(now)))][::-1]

        chat = memory.prepare_history(chat)
        wake_context = reasons | {'commitments': [
            {key: job[key] for key in ('id', 'purpose', 'due_at', 'expires_at')}
            for job in reasons['commitments']
        ]}

        def decide(action, message='', reason='', minutes=30, addressed_follow_up_ids=None):
            nonlocal decided
            if decided:
                return {'error':'This wake already has a persisted decision'}
            if action not in ('notify','wait') or not reason.strip() or (action=='notify' and not message.strip()):
                return {'error':'Supply notify/wait, a reason, and a message when notifying'}
            if not 1 <= minutes <= 180 or len(message)>300:
                return {'error':'Use 1–180 minutes and a message of at most 300 characters'}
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
            nonlocal scheduled
            try:
                values = json.loads(arguments)
                if name == 'decide_checkin':
                    return decide(**values)
                if name == 'get_progress':
                    return plan_tools.execute(name, arguments)
                if name in work_tools.BACKGROUND_TOOLS:
                    return work_tools.execute(name, arguments)
                if name in ('get_routines','search_memory'):
                    return execute(name,arguments,config.MODEL)
                if name in ('list_wakeups', 'get_wakeup'):
                    return wake_tools.execute(name, arguments, background=True)
                if name == 'schedule_wakeup' and not scheduled and not decided:
                    result = wake_tools.execute(name, arguments, background=True)
                    scheduled = 'id' in result
                    return result
                return {'error':'A background turn can schedule at most one discretionary check before deciding'}
            except (ValueError, TypeError) as error:
                return {'error':str(error)}

        try:
            tools = [t for t in TOOLS if t['function']['name'] in ('get_routines','search_memory')]
            tools.extend(t for t in wake_tools.TOOLS if t['function']['name'] != 'cancel_wakeup')
            if proactive.routed_delivery():
                tools.extend(t for t in plan_tools.TOOLS if t['function']['name'] == 'get_progress')
                tools.extend(t for t in work_tools.TOOLS if t['function']['name'] in work_tools.BACKGROUND_TOOLS)
            tools.append(CHECKIN_TOOL)
            run_tools([{'role':'system','content':wakeups.local_time(now) + ' ' + context()},
                       {'role':'user','content':
                        'Background wake. Call decide_checkin exactly once. Silence (wait) is often appropriate. '
                        'Include addressed_follow_up_ids only for promises actually addressed in the message. '
                        'Address the specific routine or promised follow-up if present; a heartbeat alone is not a reason to interrupt. '
                        'Without an eligible routine candidate, never use a heartbeat to bypass snoozes, untimed habits, or a bedtime cutoff. '
                        'Use fresh state and active memory. Query progress when assessing a goal or a sustained routine change. Pending means not submitted; requested only means submitted to macOS, not seen. '
                        'For a task-related follow-up, check current task status and workload. Use task trends for recorded progress by area and task time suggestions when helping plan. Never promise a reservation. '
                        'Do not invent personal facts or treat proactive messages as user evidence. '
                        'Do not defer an unfinished obligation merely because a previous notification is pending. '
                        'Avoid repetitive generic check-ins. If the user recently answered, use that context. '
                        'For unfinished work, you may list upcoming wakes and schedule at most one useful discretionary check before deciding. '
                        'Reuse a suitable nearby check for the same purpose. Never schedule a new wake for the same obligation just to defer it; use wait instead. '
                        + ('This is a wind-down START cue, not an overdue task; allow a follow-up before bedtime. ' if wind_down else '')
                        +json.dumps({'reasons':wake_context,'recent_decisions':recent,'recent_chat':chat},
                                    separators=(',', ':'))}],
                      tools,dispatch,stream_final=False)
        except Exception:
            log.exception('Routine agent failed; applying reminder fallback')
            from database import delivery
            try:
                delivery.report_model_outage(now)
            except Exception:
                log.exception('Could not queue model outage notice')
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
            elif promised := next((job for job in reasons['commitments'] if job['mode'] == 'check'), None):
                decide('notify',('Checking back: '+promised['purpose'])[:300],
                       'Agent unavailable; promised follow-up',30, [promised['id']])
            else:
                decide('wait',reason='No useful model decision; discretionary check stays quiet')
        return True
    finally:
        if claimed:
            proactive.release(checked=checked)
        lock.release()


def run_scheduled(last_sync):
    import accountability
    import google_calendar

    now = db.now_utc()
    if last_sync is None or (now - last_sync).total_seconds() >= 120:
        try:
            google_calendar.sync()
        except Exception:
            log.exception('Calendar sync failed')
        last_sync = now
    accountability.schedule(now)
    accountability.route(now)
    return last_sync


async def run_scheduler():
    last_sync = None
    while True:
        try:
            last_sync = await asyncio.to_thread(run_scheduled, last_sync)
        except Exception:
            log.exception('Scheduled outreach failed')
        await asyncio.sleep(30)


async def run():
    async with asyncio.TaskGroup() as tasks:
        tasks.create_task(run_scheduler())
        await run_agent()


async def run_agent():
    from agent import consolidation

    last_consolidation = None
    while True:
        try:
            await asyncio.to_thread(run_once)
        except Exception:
            log.exception('Agent wake failed')
        now = db.now_utc()
        if last_consolidation is None or now - last_consolidation >= timedelta(hours=1):
            try:
                await asyncio.to_thread(consolidation.run, now)
            except Exception:
                log.exception('Memory consolidation failed')
            last_consolidation = now
        await asyncio.sleep(30)


if __name__ == '__main__':
    import database
    logging.basicConfig(level=logging.INFO)
    database.tables.create_tables()
    db.initialize()
    from agent import consolidation
    from routers import channels
    from database import calendar, delivery, model_usage, plans, progress, work
    for module in (work, model_usage, plans, progress, calendar, delivery, consolidation):
        module.initialize()
    channels.initialize()
    database.conversations.initialize_shared()
    asyncio.run(run())
