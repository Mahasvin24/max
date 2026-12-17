"""Generate scheduled topics, then decide whether each topic is still eligible."""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from database import calendar, delivery, progress, routines
from database.helpers import _connection
from services import outreach_policy, task_insights


def _enqueue(conn, key, kind, reference, ready, expires, text):
    conn.execute('''INSERT OR IGNORE INTO outreach(key,kind,reference,ready_at,expires_at,text)
        VALUES(?,?,?,?,?,?)''', (key, kind, reference, routines.stamp(ready), routines.stamp(expires), text))


def system_wakes(now, start, end):
    zone = ZoneInfo(routines.settings()['timezone'])
    settings = delivery.settings()
    items = calendar.items(routines.stamp(start - timedelta(hours=3)), routines.stamp(end + timedelta(minutes=30)))
    with _connection() as conn:
        for task in conn.execute("""SELECT * FROM work_tasks WHERE status='open'
            AND coalesce(due_at,due_date,soft_due_at,soft_due_date) IS NOT NULL"""):
            title = f"{task['area']} - {task['title']}" if task['area'] else task['title']
            soft = task_insights.deadline(task, 'soft', zone)
            hard = task_insights.deadline(task, 'hard', zone)
            if soft and (hard is None or soft < hard):
                ready = (soft - timedelta(minutes=30) if task['soft_due_at'] else
                         datetime.combine(soft.date(), time(9), zone))
                if start <= ready <= end and now < soft:
                    yield (f"task_soft:{task['id']}:{task['soft_due_at'] or task['soft_due_date']}", 'task_soft',
                           str(task['id']), ready, soft, f"Your target for “{title}” is coming up. Need help making time?")
            if hard is None:
                continue
            if task['due_at']:
                ready = hard - timedelta(minutes=30)
                expiry = hard + timedelta(hours=2)
            else:
                day = datetime.fromisoformat(task['due_date']).date()
                ready = datetime.combine(day, time(9), zone)
                expiry = datetime.combine(day + timedelta(days=1), time(), zone)
            if start <= ready <= end and now < expiry:
                yield (f"task:{task['id']}:{task['due_at'] or task['due_date']}", 'task',
                         str(task['id']), ready, expiry, f"How is “{title}” going? It’s due soon.")
        for item in items:
            if item.get('all_day'):
                continue
            begins, ends = map(datetime.fromisoformat, (item['starts_at'], item['ends_at']))
            ready = begins - timedelta(minutes=15)
            expires = ends if item['kind'] == 'block' else begins
            key = f"{item['kind']}:{item['id']}:{item['starts_at']}"
            if start <= ready <= end and now < expires:
                text = (f"Ready to start “{item['title']}”?" if item['kind'] == 'block'
                        else f"“{item['title']}” starts soon. Anything you need to prepare?")
                yield (key, item['kind'], str(item['id']), ready, expires, text)
            if item['kind'] == 'event' and start <= ends <= end and now < ends + timedelta(hours=3):
                yield (key + ':after:' + item['ends_at'], 'event', str(item['id']), ends, ends + timedelta(hours=3),
                         f"How did “{item['title']}” go?")
    day = start.astimezone(zone).date()
    last_day = end.astimezone(zone).date()
    workload_weeks = set()
    while day <= last_day:
        weekday = day.weekday()
        if weekday >= 4 or weekday <= 1:
            week = task_insights.monday(day) + timedelta(days=7 if weekday >= 4 else 0)
            ready = datetime.combine(day, time(9), zone)
            expires = datetime.combine(week + timedelta(days=2), time(), zone)
            if week not in workload_weeks and start <= ready <= end and now < expires:
                with _connection() as conn:
                    count = task_insights.workload_count(conn, week, max(now, ready), zone)
                if count >= task_insights.WORKLOAD_THRESHOLD:
                    workload_weeks.add(week)
                    label = f"{week:%b} {week.day}"
                    yield (f'task_load:{week}', 'task_load', week.isoformat(), ready, expires,
                           f"Several tasks are coming due the week of {label}. Want help finding time for them?")
        weekly = settings['weekly_time'] if day.weekday() == settings['weekly_day'] else None
        for kind, clock, text in (
            ('morning', settings['morning'], 'What would you like to plan for today?'),
            ('weekly', weekly, 'Want to review your goals and choose what to focus on this week?'),
        ):
            if not clock:
                continue
            ready = datetime.combine(day, time.fromisoformat(clock), zone)
            expires = ready + timedelta(hours=4)
            if start <= ready <= end and now < expires:
                yield (f'{kind}:{day}', kind, None, ready, expires, text)
        day += timedelta(days=1)


def schedule(now):
    from database import wakeups

    candidates = list(system_wakes(now, now - timedelta(days=2), now))
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        wakeups.queue_reminders(conn, now)
        for key, kind, reference, ready, expires, text in candidates:
            if kind == 'task_load':
                # An unsent alert can become relevant again if new work is added.
                conn.execute("""UPDATE outreach SET state='pending',attempted_at=NULL
                    WHERE key=? AND state='cancelled' AND message_id IS NULL""", (key,))
            if kind == 'weekly' and not conn.execute('SELECT 1 FROM outreach WHERE key=?', (key,)).fetchone():
                report = progress.report(now)
                below = [habit['name'] for habit in report['routines']
                         if all(window['recorded'] >= 3 and window['baseline_comparison'] == 'below'
                                for window in habit['windows'])]
                if below:
                    text += ' We can also look at what’s getting in the way of ' + ', '.join(below[:3]) + '.'
            _enqueue(conn, key, kind, reference, ready, expires, text)


def followups(conn, now):
    earliest = routines.stamp(now - timedelta(hours=3))
    latest = routines.stamp(now - timedelta(minutes=45))
    for row in conn.execute("""SELECT * FROM outreach WHERE kind IN ('task','block','event')
        AND state='submitted' AND attempted_at BETWEEN ? AND ?""", (earliest, latest)).fetchall():
        if row['channel'] == 'app' and not conn.execute("""SELECT 1 FROM routine_decisions
                WHERE id=? AND delivery_state='requested'""", (row['key'],)).fetchone():
            continue
        if outreach_policy.relevant(conn, row, now) and outreach_policy.unanswered(conn, row):
            attempted = datetime.fromisoformat(row['attempted_at'])
            _enqueue(conn, 'followup:' + row['key'], 'followup', row['key'],
                     attempted + timedelta(minutes=45), attempted + timedelta(hours=3),
                     'Do you want to log the outcome or pick a better time?')


def route(now):
    stamp = routines.stamp(now)
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute("UPDATE outreach SET state='expired' WHERE state IN ('pending','ready') AND expires_at<=?", (stamp,))
        conn.execute("UPDATE outreach SET state='uncertain' WHERE state='sending' AND julianday(attempted_at)<julianday(?)",
                     (routines.stamp(now - timedelta(minutes=5)),))
        primary = conn.execute('SELECT channel FROM delivery_settings WHERE id=1').fetchone()['channel']
        active = None
        if primary == 'telegram':
            status = delivery.channel_status(conn)
            if status['state'] == 'connected' and datetime.fromisoformat(status['updated_at']) > now - timedelta(seconds=90):
                active = primary
        conn.execute("""UPDATE outreach SET state='pending',attempted_at=NULL
            WHERE state='ready' AND kind!='reply' AND channel IS NOT ?""", (active,))
        followups(conn, now)
        last = conn.execute("SELECT 1 FROM outreach WHERE kind!='reply' AND attempted_at>? AND state IN ('ready','sending','submitted','uncertain')",
                            (routines.stamp(now - timedelta(minutes=20)),)).fetchone()
        for row in conn.execute("""SELECT * FROM outreach WHERE state='pending' AND ready_at<=?
            ORDER BY (kind='reminder') DESC,ready_at,key""", (stamp,)).fetchall():
            if last and row['kind'] != 'reminder':
                break
            if not outreach_policy.relevant(conn, row, now):
                conn.execute("UPDATE outreach SET state='cancelled' WHERE key=?", (row['key'],))
                continue
            if not outreach_policy.allowed(conn, row, now):
                continue
            conn.execute('UPDATE outreach SET attempted_at=? WHERE key=?', (stamp, row['key']))
            if active:
                conn.execute("UPDATE outreach SET state='ready',channel=? WHERE key=?", (active, row['key']))
            else:
                delivery.publish_app(conn, row, now)
            if row['kind'] == 'reminder':
                last = True
            else:
                break
