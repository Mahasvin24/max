"""Run scheduled model turns. The scheduler never supplies notification copy."""
import json
import logging


from features.wakes import activity, wakeups
from features.chat import conversations, memory, messages
from database import delivery, settings
from database.helpers import _connection
from features.calendar import calendar_tools
from agent import llm, tool_registry
from features.chat import memory_tools
from features.wakes import wake_tools
from features.work import work_tools
from agent.turns import lock

log = logging.getLogger(__name__)


def run_once(now=None):
    now = now or settings.now_utc()
    if not lock.acquire(blocking=False):
        return False
    try:
        wakeups.refresh(now)
        job = wakeups.claim(now)
        if job is None:
            return False
        run_wake(job, now)
        return True
    finally:
        lock.release()


def run_wake(job, now):
    entries = tool_registry.catalog(background=True)
    tools = tool_registry.initial(job['note'] + ' ' + job['kind'], entries, limit=5)
    decision = None
    pending_changes = activity.pending()
    changes = [row['id'] for row in pending_changes]
    changed_during_wake = False
    next_check = False

    def dispatch(name, arguments):
        nonlocal decision, next_check, changed_during_wake
        if decision:
            return {'error': 'This wake already has a decision'}
        if name == 'decide_wake':
            result = wake_tools.Decision.model_validate_json(arguments)
            owes_update = bool(changes or changed_during_wake)
            if (result.action == 'notify' or owes_update) and not result.message.strip():
                return {'error': 'Provide a message for the user, including any changes made'}
            if owes_update and result.action != 'notify':
                return {'error': 'Tell the user what changed'}
            decision = result
            return {'recorded': True}
        if name not in entries:
            return {'error': 'Unavailable in this wake'}
        if name in wake_tools.DEFINITIONS:
            if name == 'schedule_wakeup' and next_check:
                return {'error': 'A wake can schedule one follow-up check'}
            result = wake_tools.execute(name, arguments, background=True)
            if name == 'schedule_wakeup' and 'id' in result:
                next_check = True
            return result
        if name in memory_tools.DEFINITIONS:
            return memory_tools.execute(name, arguments, job['source_message_id'], background=True)
        if name in calendar_tools.DEFINITIONS:
            result = calendar_tools.execute(name, arguments, None, background=True, wake_id=job['id'])
        else:
            result = work_tools.execute(name, arguments, background=True, wake_id=job['id'])
        if result.get('change'):
            changed_during_wake = True
        return result

    try:
        conversation = conversations.resolve()
        context = messages.wake_context(conversation, now)
        system = (wakeups.local_time(now) + ' You are handling one scheduled model wake. You may stay silent. '
                  'Take initiative within the purpose of this wake and the user’s standing instructions. '
                  'Check relevant records and carry out clear, authorized actions without asking for routine approval. '
                  'Respect required confirmations. '
                  'For explicit reminders, honor the requested subject when still useful. '
                  'If late, make that clear. Do not infer completion. End with decide_wake. '
                  'If proposing an external change, preserve the tool’s exact confirmation phrase. '
                  'If the workspace is empty and this is a routine heartbeat, wait silently. '
                  'Give one brief heads-up about what changed and why, including any unreported receipts provided. '
                  'Only report changes confirmed by tools or receipts. Clearly label pending proposals.')
        history = [{'role': 'system', 'content': system}, *llm.recent_history(context),
                   {'role': 'user', 'content': 'Scheduled job and checkpoint evidence: ' +
                    json.dumps({'job': job, 'checkpoints': memory.checkpoint_context(),
                                'unreported_changes': pending_changes}, default=str)}]
        llm.run_tools(history, tools, dispatch, stream_final=False,
                      load_tools=lambda a, _m, t: tool_registry.widen(a, t, entries))
        finished = max(now, settings.now_utc())
        if decision is None:
            wakeups.failed(job['id'], finished)
            return
        with _connection() as conn:
            conn.execute('BEGIN IMMEDIATE')
            current = conn.execute('SELECT * FROM wake_jobs WHERE id=?', (job['id'],)).fetchone()
            if not current or current['state'] != 'running':
                return
            eligible = wakeups.eligible(conn, current, finished)
            receipts = changes + [row['id'] for row in conn.execute(
                'SELECT id FROM assistant_changes WHERE wake_id=? AND reported_at IS NULL', (job['id'],))]
            change_update = bool(receipts) and job['kind'] != 'reminder'
            if decision.action == 'notify' and (eligible or change_update):
                delivery.publish_wake(conn, current, decision.message, finished, change_update=change_update)
                activity.mark_reported(conn, set(receipts), job['id'], finished)
            state = 'done' if eligible else 'missed'
            reason = decision.reason if eligible else 'Source changed or wake expired before completion'
            conn.execute('UPDATE wake_jobs SET state=?,outcome=? WHERE id=?', (state, reason, job['id']))
    except Exception:
        log.exception('Scheduled model wake failed')
        wakeups.failed(job['id'], max(now, settings.now_utc()))
