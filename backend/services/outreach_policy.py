"""Shared delivery eligibility for the scheduler and channel consumers."""
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from database import calendar, routines
from services import task_insights


def allowed(conn, row, now):
    if row['kind'] == 'reminder':
        from database import wakeups
        job = conn.execute('SELECT * FROM agent_commitments WHERE id=?', (row['reference'],)).fetchone()
        timing = wakeups.reminder_timing(conn, job) if job else None
        if timing is None or not timing[0] <= now < timing[1]:
            return False
        if job and job['event_id']:
            cache = conn.execute('SELECT refresh_token,synced_at FROM calendar_connection').fetchone()
            return not cache['refresh_token'] or bool(
                cache['synced_at'] and datetime.fromisoformat(cache['synced_at']) >= now - timedelta(minutes=10))
        return True
    if row['kind'] == 'event':
        from database import wakeups
        if wakeups.replaces_event_notice(conn, row):
            return False
    zone = ZoneInfo(routines.settings()['timezone'])
    clock = now.astimezone(zone).strftime('%H:%M')
    if not '07:30' <= clock < '23:00':
        return False
    stamp = routines.stamp(now)
    cache = conn.execute('SELECT refresh_token,synced_at FROM calendar_connection').fetchone()
    if cache['refresh_token'] and (not cache['synced_at'] or
            datetime.fromisoformat(cache['synced_at']) < now - timedelta(minutes=10)):
        if row['kind'] in ('event', 'morning', 'weekly', 'checkin', 'followup', 'task_load'):
            return False
        if row['kind'] == 'routine' and not conn.execute(
                "SELECT 1 FROM routine_decisions WHERE id=? AND kind!='checkin'", (row['reference'],)).fetchone():
            return False
    active = calendar.items(stamp, routines.stamp(now + timedelta(milliseconds=1)))
    return not any((item['kind'] == 'event' and not item['all_day']) or
                   (item['kind'] == 'block' and not (row['kind'] == 'block' and row['reference'] == str(item['id'])))
                   for item in active)


def relevant(conn, row, now=None):
    if row['kind'] == 'reminder':
        from database import wakeups
        return wakeups.reminder_relevant(conn, row, now or routines.now_utc())
    if row['kind'] == 'task':
        task = conn.execute('SELECT status,due_date,due_at FROM work_tasks WHERE id=?', (row['reference'],)).fetchone()
        return task and task['status'] == 'open' and row['key'] == f"task:{row['reference']}:{task['due_at'] or task['due_date']}"
    if row['kind'] == 'task_soft':
        task = conn.execute('SELECT * FROM work_tasks WHERE id=?', (row['reference'],)).fetchone()
        if not task or task['status'] != 'open':
            return False
        zone = ZoneInfo(routines.settings()['timezone'])
        soft = task_insights.deadline(task, 'soft', zone)
        hard = task_insights.deadline(task, 'hard', zone)
        return bool(soft and (hard is None or soft < hard)
                    and row['key'] == f"task_soft:{row['reference']}:{task['soft_due_at'] or task['soft_due_date']}")
    if row['kind'] == 'task_load':
        zone = ZoneInfo(routines.settings()['timezone'])
        return task_insights.workload_count(conn, date.fromisoformat(row['reference']),
                                            now or routines.now_utc(), zone) >= task_insights.WORKLOAD_THRESHOLD
    if row['kind'] == 'block':
        return conn.execute('''SELECT 1 FROM work_blocks b JOIN work_tasks t ON t.id=b.task_id
            WHERE b.id=? AND t.status='open' ''', (row['reference'],)).fetchone() is not None
    if row['kind'] == 'event':
        event = conn.execute('SELECT data FROM calendar_events WHERE id=?', (row['reference'],)).fetchone()
        if not event:
            return False
        record = json.loads(event['data'])
        start = record.get('start', {}).get('dateTime')
        expected = f"event:{row['reference']}:{start}"
        end = record.get('end', {}).get('dateTime')
        return row['key'] in (expected, expected + ':after:' + str(end))
    if row['kind'] == 'followup':
        original = conn.execute('SELECT * FROM outreach WHERE key=?', (row['reference'],)).fetchone()
        return original and relevant(conn, original, now) and unanswered(conn, original)
    if row['kind'] in ('morning', 'weekly'):
        local = (now or routines.now_utc()).astimezone(ZoneInfo(routines.settings()['timezone']))
        config = conn.execute('SELECT * FROM delivery_settings WHERE id=1').fetchone()
        clock = config['morning'] if row['kind'] == 'morning' else config['weekly_time']
        scheduled = datetime.fromisoformat(row['ready_at']).astimezone(local.tzinfo)
        return bool(clock and scheduled.strftime('%H:%M') == clock and
                    (row['kind'] == 'morning' or config['weekly_day'] == local.weekday()))
    if row['kind'] == 'routine':
        from database import proactive
        return proactive.notice_relevant(conn, row['reference'], now or routines.now_utc())
    return True


def unanswered(conn, row):
    return not conn.execute("SELECT 1 FROM messages WHERE role='user' AND julianday(created_at)>julianday(?)",
                            (row['attempted_at'],)).fetchone()
