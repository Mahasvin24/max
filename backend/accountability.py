"""Generate scheduled topics, then decide whether each topic is still eligible."""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from database import calendar, delivery, progress, routines
from database.helpers import _connection
from services import outreach_policy


def _enqueue(conn, key, kind, reference, ready, expires, text):
    conn.execute('''INSERT OR IGNORE INTO outreach(key,kind,reference,ready_at,expires_at,text)
        VALUES(?,?,?,?,?,?)''', (key, kind, reference, routines.stamp(ready), routines.stamp(expires), text))


def schedule(now):
    zone = ZoneInfo(routines.settings()['timezone'])
    today = now.astimezone(zone).date()
    settings = delivery.settings()
    items = calendar.items(routines.stamp(now - timedelta(days=1)), routines.stamp(now + timedelta(days=2)))
    weekly = settings['weekly_time'] if today.weekday() == settings['weekly_day'] else None
    review_time = datetime.combine(today, time.fromisoformat(weekly), zone) if weekly else None
    report = progress.report(now) if review_time and review_time <= now < review_time + timedelta(hours=4) else None
    with _connection() as conn:
        for task in conn.execute("SELECT * FROM work_tasks WHERE status='open' AND (due_at IS NOT NULL OR due_date IS NOT NULL)"):
            if task['due_at']:
                due = datetime.fromisoformat(task['due_at'])
                ready = due - timedelta(minutes=30)
                expiry = due + timedelta(hours=2)
            else:
                day = datetime.fromisoformat(task['due_date']).date()
                ready = datetime.combine(day, time(9), zone)
                expiry = datetime.combine(day + timedelta(days=1), time(), zone)
            if ready <= now < expiry:
                _enqueue(conn, f"task:{task['id']}:{task['due_at'] or task['due_date']}", 'task',
                         str(task['id']), ready, expiry, f"How is “{task['title']}” going? It’s due soon.")
        for item in items:
            if item.get('all_day'):
                continue
            start, end = map(datetime.fromisoformat, (item['starts_at'], item['ends_at']))
            key = f"{item['kind']}:{item['id']}:{item['starts_at']}"
            if start - timedelta(minutes=15) <= now < (end if item['kind'] == 'block' else start):
                text = (f"Ready to start “{item['title']}”?" if item['kind'] == 'block'
                        else f"“{item['title']}” starts soon. Anything you need to prepare?")
                _enqueue(conn, key, item['kind'], str(item['id']), start - timedelta(minutes=15),
                         end if item['kind'] == 'block' else start, text)
            if item['kind'] == 'event' and end <= now < end + timedelta(hours=3):
                _enqueue(conn, key + ':after:' + item['ends_at'], 'event', str(item['id']), end, end + timedelta(hours=3),
                         f"How did “{item['title']}” go?")
        review = 'Want to review your goals and choose what to focus on this week?'
        if report:
            below = [habit['name'] for habit in report['routines']
                     if all(window['recorded'] >= 3 and window['baseline_comparison'] == 'below'
                            for window in habit['windows'])]
            if below:
                review += ' We can also look at what’s getting in the way of ' + ', '.join(below[:3]) + '.'
        for kind, clock, text in (
            ('morning', settings['morning'], 'What would you like to plan for today?'),
            ('weekly', weekly,
             review),
        ):
            if clock:
                ready = datetime.combine(today, time.fromisoformat(clock), zone)
                if ready <= now < ready + timedelta(hours=4):
                    _enqueue(conn, f'{kind}:{today}', kind, None, ready, ready + timedelta(hours=4), text)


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
        if last:
            return
        for row in conn.execute("SELECT * FROM outreach WHERE state='pending' AND ready_at<=? ORDER BY ready_at", (stamp,)).fetchall():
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
            break
