"""Persistent wake jobs and task-specific pauses."""
from datetime import date, datetime, time, timedelta
import json

from features.calendar import calendar
from database import settings
from database.helpers import _connection
from features.work import task_insights
from features.work.work_models import deadline_cutoff

HEARTBEAT = timedelta(hours=6)
REMINDER_GRACE = timedelta(hours=1)


def initialize():
    with _connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS wake_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT UNIQUE,
                kind TEXT NOT NULL, note TEXT NOT NULL, due_at TEXT NOT NULL,
                expires_at TEXT NOT NULL, available_at TEXT NOT NULL,
                task_id INTEGER REFERENCES work_tasks(id), deadline TEXT,
                event_id TEXT, offset_minutes INTEGER, limit_at TEXT,
                source_message_id INTEGER REFERENCES messages(id) ON DELETE SET NULL,
                state TEXT NOT NULL DEFAULT 'pending', claimed_at TEXT, outcome TEXT,
                attempts INTEGER NOT NULL DEFAULT 0);
            CREATE INDEX IF NOT EXISTS wake_due ON wake_jobs(state,available_at);
            CREATE TABLE IF NOT EXISTS task_wake_snoozes (
                task_id INTEGER PRIMARY KEY REFERENCES work_tasks(id) ON DELETE CASCADE, until_at TEXT NOT NULL);
        """)


def local_time(now=None):
    local = (now or settings.now_utc()).astimezone(settings.zone())
    return f"Current local time is {local:%A %B %d, %Y at %I:%M %p} ({local.tzinfo})."


def event_timing(event, offset):
    start = event.get('start', {}).get('dateTime')
    if not start or event.get('status') == 'cancelled':
        raise ValueError('Choose a timed Calendar event')
    starts = datetime.fromisoformat(start)
    due = starts - timedelta(minutes=offset)
    return due, min(starts, due + REMINDER_GRACE)


def _enqueue(conn, *, kind, note, due, expires, key=None, task_id=None, deadline=None, event_id=None,
             offset_minutes=None, limit_at=None, source=None):
    at = settings.stamp(due)
    return conn.execute("""INSERT OR IGNORE INTO wake_jobs
        (key,kind,note,due_at,expires_at,available_at,task_id,deadline,event_id,offset_minutes,limit_at,source_message_id)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?) RETURNING *""",
        (key, kind, note, at, settings.stamp(expires), at, task_id, deadline, event_id,
         offset_minutes, settings.stamp(limit_at) if limit_at else None, source)).fetchone()


def save(kind, note, *, due=None, expires=None, task_id=None, event_id=None, offset_minutes=None,
         source=None, background=False):
    now = settings.now_utc()
    limit_at = expires
    if event_id:
        due, expires = event_timing(calendar.event(event_id), offset_minutes)
        if limit_at:
            expires = min(expires, limit_at)
    elif kind == 'reminder':
        expires = min(expires or due + REMINDER_GRACE, due + REMINDER_GRACE)
    elif expires is None:
        expires = due + timedelta(hours=2)
    if due <= now or expires <= due:
        raise ValueError('Choose a future wake with an expiry after it')
    if background and (kind != 'check' or due < now + timedelta(minutes=5) or expires > now + timedelta(days=1)):
        raise ValueError('A background check must be at least five minutes away and expire within a day')
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if task_id and not conn.execute("SELECT 1 FROM work_tasks WHERE id=? AND status='open'", (task_id,)).fetchone():
            raise ValueError('Task must be open')
        if kind == 'check' and task_id:
            existing = conn.execute("""SELECT * FROM wake_jobs WHERE task_id=? AND kind='check'
                AND state='pending' AND expires_at>? ORDER BY due_at LIMIT 1""",
                (task_id, settings.stamp(now))).fetchone()
        else:
            existing = conn.execute("""SELECT * FROM wake_jobs WHERE kind=? AND note=? AND due_at=?
                AND task_id IS ? AND event_id IS ? AND state IN ('pending','running')""",
                (kind, note, settings.stamp(due), task_id, event_id)).fetchone()
        if existing:
            return dict(existing)
        return dict(_enqueue(conn, kind=kind, note=note, due=due, expires=expires, task_id=task_id,
                             event_id=event_id, offset_minutes=offset_minutes, limit_at=limit_at, source=source))


def list_jobs(start=None, end=None):
    with _connection() as conn:
        if start is not None:
            if end <= start or end - start > timedelta(days=31):
                raise ValueError('Choose an ordered range of at most 31 days')
            rows = conn.execute("""SELECT * FROM wake_jobs WHERE due_at BETWEEN ? AND ?
                ORDER BY due_at,id LIMIT 100""", (settings.stamp(start), settings.stamp(end)))
        else:
            rows = conn.execute("""SELECT * FROM wake_jobs
                ORDER BY (state IN ('pending','running')) DESC,
                    CASE WHEN state IN ('pending','running') THEN due_at END ASC, id DESC LIMIT 100""")
        return [dict(row) for row in rows]


def cancel(identifier, *, background=False):
    with _connection() as conn:
        row = conn.execute("""UPDATE wake_jobs SET state='cancelled',outcome='Cancelled'
            WHERE id=? AND state IN ('pending','running') AND (NOT ? OR kind!='reminder')
            RETURNING id""", (identifier, background)).fetchone()
        if not row:
            raise ValueError('Wake is no longer pending')
    return {'id': identifier, 'status': 'cancelled'}


def snooze(task_id, until):
    if until <= settings.now_utc():
        raise ValueError('Choose a future snooze time')
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if not conn.execute("SELECT 1 FROM work_tasks WHERE id=? AND status='open'", (task_id,)).fetchone():
            raise ValueError('Task must be open')
        at = settings.stamp(until)
        conn.execute('INSERT OR REPLACE INTO task_wake_snoozes VALUES (?,?)', (task_id, at))
        conn.execute("""UPDATE wake_jobs SET state='cancelled',outcome='Snooze changed'
            WHERE task_id=? AND kind='snooze_recheck' AND state IN ('pending','running')""", (task_id,))
        _enqueue(conn, kind='snooze_recheck', note='Reassess the task after its snooze.',
                 task_id=task_id, due=until, expires=until + timedelta(hours=2))
    return {'task_id': task_id, 'until_at': at}


def eligible(conn, row, now):
    at = settings.stamp(now)
    if row['expires_at'] <= at or row['state'] in ('cancelled', 'missed'):
        return False
    if row['kind'] == 'task_load':
        zone = settings.zone()
        return _workload(conn, now, zone) >= task_insights.WORKLOAD_THRESHOLD
    if row['event_id']:
        event = conn.execute('SELECT data FROM calendar_events WHERE id=?', (row['event_id'],)).fetchone()
        if not event:
            return False
        try:
            due, _ = event_timing(json.loads(event[0]), row['offset_minutes'])
        except ValueError:
            return False
        if settings.stamp(due) != row['due_at']:
            return False
    if row['task_id'] is None:
        return True
    task = conn.execute('SELECT * FROM work_tasks WHERE id=?', (row['task_id'],)).fetchone()
    if not task or task['status'] != 'open':
        return False
    if row['deadline']:
        prefix = 'soft_' if row['kind'] == 'soft_deadline' else ''
        if row['deadline'] != (task[prefix+'due_at'] or task[prefix+'due_date']):
            return False
    if row['kind'] == 'reminder':
        return True
    return not conn.execute('SELECT 1 FROM task_wake_snoozes WHERE task_id=? AND until_at>?',
                            (row['task_id'], at)).fetchone()


def _workload(conn, now, zone):
    today = now.astimezone(zone).date()
    snoozed = {row[0] for row in conn.execute(
        'SELECT task_id FROM task_wake_snoozes WHERE until_at>?', (settings.stamp(now),))}
    return sum(item['id'] not in snoozed for item in
               task_insights.upcoming(conn, now, zone, today + timedelta(days=1), 7))


def _system_wakes(conn, now, zone):
    bucket = now.replace(hour=(now.hour // 6)*6, minute=0, second=0, microsecond=0)
    _enqueue(conn, kind='heartbeat', key=f'heartbeat:{settings.stamp(bucket)}',
             note='Assess whether anything needs attention.', due=bucket, expires=bucket+HEARTBEAT)
    receipt = conn.execute('SELECT min(id) FROM assistant_changes WHERE reported_at IS NULL').fetchone()[0]
    if receipt is not None:
        _enqueue(conn, kind='change_receipt', key=f'change_receipt:{receipt}', due=now, expires=now + HEARTBEAT,
                 note='Report confirmed changes recovered from an earlier model turn.')
    week = task_insights.monday(now.astimezone(zone).date())
    if _workload(conn, now, zone) >= task_insights.WORKLOAD_THRESHOLD:
        _enqueue(conn, kind='task_load', key=f'task_load:{week}', due=now, expires=now + HEARTBEAT,
                 note='Assess the spread of upcoming tasks and deadlines over the next week.')
    for task in conn.execute("SELECT * FROM work_tasks WHERE status='open'"):
        hard = deadline_cutoff(task['due_date'], task['due_at'], zone)
        for kind, prefix in (('hard_deadline', ''), ('soft_deadline', 'soft_')):
            day, instant = task[prefix+'due_date'], task[prefix+'due_at']
            target = deadline_cutoff(day, instant, zone)
            if target is None or target <= now or (prefix and hard and target >= hard):
                continue
            due = target - timedelta(minutes=30) if instant else datetime.combine(date.fromisoformat(day), time(9), zone)
            if due > now + timedelta(days=7):
                continue
            _enqueue(conn, kind=kind, key=f"{kind}:{task['id']}:{instant or day}", due=due, expires=target,
                     note=f"Reassess the upcoming {kind.replace('_', ' ')} for {task['title']}.",
                     task_id=task['id'], deadline=instant or day)


def refresh(now):
    zone = settings.zone()
    at = settings.stamp(now)
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        _system_wakes(conn, now, zone)
        conn.execute("""UPDATE wake_jobs SET state='cancelled',outcome='Task was snoozed'
            WHERE state='pending' AND kind NOT IN ('reminder','snooze_recheck')
            AND EXISTS (SELECT 1 FROM task_wake_snoozes s
                WHERE s.task_id=wake_jobs.task_id AND s.until_at>=wake_jobs.due_at)""")
        for row in conn.execute("""SELECT j.*, e.data, o.key AS undelivered FROM wake_jobs j
            LEFT JOIN calendar_events e ON e.id=j.event_id
            LEFT JOIN outreach o ON o.key='wake:' || j.id AND o.state IN ('pending','ready')
                AND o.message_id IS NULL
            WHERE j.event_id IS NOT NULL AND (j.state='pending' OR (j.state='done' AND o.key IS NOT NULL))
            """).fetchall():
            try:
                if row['data'] is None:
                    continue
                due, expires = event_timing(json.loads(row['data']), row['offset_minutes'])
                if row['limit_at']:
                    expires = min(expires, datetime.fromisoformat(row['limit_at']))
            except ValueError:
                conn.execute("UPDATE wake_jobs SET state='cancelled',outcome='Event no longer eligible' WHERE id=?", (row['id'],))
                continue
            if settings.stamp(due) != row['due_at']:
                if row['undelivered']:
                    conn.execute('DELETE FROM outreach WHERE key=?', (row['undelivered'],))
                conn.execute("""UPDATE wake_jobs SET state='pending',due_at=?,available_at=?,expires_at=?,
                    outcome='Event time changed',claimed_at=NULL,attempts=0 WHERE id=?""",
                    (settings.stamp(due), settings.stamp(due), settings.stamp(expires), row['id']))
        conn.execute("""UPDATE wake_jobs SET state='missed',outcome='Wake expired'
            WHERE state IN ('pending','running') AND expires_at<=?""", (at,))


def claim(now):
    at = settings.stamp(now)
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute("""UPDATE wake_jobs SET state=CASE WHEN kind='reminder' THEN 'pending' ELSE 'missed' END,
            outcome='Worker stopped during wake' WHERE state='running' AND claimed_at<=?""",
            (settings.stamp(now - timedelta(minutes=5)),))
        rows = conn.execute("""SELECT j.*, s.until_at FROM wake_jobs j LEFT JOIN task_wake_snoozes s ON j.task_id=s.task_id
            WHERE j.state='pending' AND j.available_at<=? AND j.expires_at>?
              AND (j.kind='reminder' OR s.until_at IS NULL OR s.until_at<=?)
            ORDER BY (j.kind='reminder') DESC, j.available_at,j.id""", (at, at, at))
        for row in rows:
            if eligible(conn, row, now):
                conn.execute("""UPDATE wake_jobs SET state='running',claimed_at=?,attempts=attempts+1 WHERE id=?""", (at, row['id']))
                return dict(row)
            if row['event_id'] and not conn.execute('SELECT 1 FROM calendar_events WHERE id=?', (row['event_id'],)).fetchone():
                continue
            conn.execute("UPDATE wake_jobs SET state='cancelled',outcome='Source changed' WHERE id=?", (row['id'],))


def failed(identifier, now):
    with _connection() as conn:
        row = conn.execute("SELECT * FROM wake_jobs WHERE id=? AND state='running'", (identifier,)).fetchone()
        if row:
            retry = settings.stamp(now + timedelta(minutes=min(10, max(1, row['attempts'] * 2))))
            if row['kind'] == 'reminder' and retry < row['expires_at']:
                conn.execute("UPDATE wake_jobs SET state='pending',available_at=?,outcome='Retrying after model failure' WHERE id=?",
                             (retry, identifier))
            else:
                conn.execute("UPDATE wake_jobs SET state='missed',outcome='Model did not finish this wake' WHERE id=?", (identifier,))
