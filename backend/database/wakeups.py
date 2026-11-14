"""Scheduled reminders and a shared view of Max's upcoming wakes."""
import json
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from . import night, proactive, routines
from .helpers import _connection


def local_time(now=None):
    zone = ZoneInfo(routines.settings()['timezone'])
    local = (now or routines.now_utc()).astimezone(zone)
    clock = local.strftime('%I:%M %p').lstrip('0')
    return f'Current local time: {local.date()} at {clock} ({zone.key}, {local.isoformat(timespec="seconds")}).'


def event_timing(conn, event_id, offset_minutes):
    row = conn.execute('SELECT data FROM calendar_events WHERE id=?', (event_id,)).fetchone()
    start = json.loads(row['data']).get('start', {}).get('dateTime') if row else None
    if start:
        begins = datetime.fromisoformat(start)
        return begins - timedelta(minutes=offset_minutes), begins
    return None


def save_reminder(note, due_at, expires_at, event_id, offset_minutes, source_message_id):
    now = routines.now_utc()
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if event_id is not None:
            timing = event_timing(conn, event_id, offset_minutes)
            if timing is None:
                raise ValueError('Choose a timed calendar event')
            due, expires = timing
        else:
            due = datetime.fromisoformat(due_at)
            expires = datetime.fromisoformat(expires_at) if expires_at else due + timedelta(hours=2)
        if not now < due < expires:
            raise ValueError('Schedule a future reminder that expires after it is due')
        at, until = routines.stamp(due), routines.stamp(expires)
        existing = conn.execute("""SELECT id FROM agent_commitments WHERE mode='reminder'
            AND state='pending' AND purpose=? AND event_id IS ? AND offset_minutes IS ?
            AND (? IS NOT NULL OR due_at=?)""", (note, event_id, offset_minutes, event_id, at)).fetchone()
        identifier = existing['id'] if existing else conn.execute("""INSERT INTO agent_commitments
            (mode,purpose,due_at,expires_at,event_id,offset_minutes,source_message_id,created_at)
            VALUES('reminder',?,?,?,?,?,?,?)""",
            (note, at, until, event_id, offset_minutes, source_message_id, routines.stamp(now))).lastrowid
        return {'id': identifier, 'due_at': at, 'expires_at': until}


def delivery_status(conn, identifier):
    key = f'reminder:{identifier}'
    return conn.execute("""SELECT o.state,o.channel,d.delivery_state FROM outreach o
        LEFT JOIN routine_decisions d ON d.id=o.key WHERE o.key=?""", (key,)).fetchone()


def delivery_started(outcome):
    if not outcome:
        return False
    if outcome['channel'] == 'app':
        return outcome['delivery_state'] == 'requested'
    return outcome['state'] in ('submitted', 'sending', 'uncertain')


def cancel(identifier):
    with _connection() as conn:
        routed = conn.execute("SELECT 1 FROM sqlite_master WHERE name='outreach'").fetchone()
        conn.execute('BEGIN IMMEDIATE')
        if routed and delivery_started(delivery_status(conn, identifier)):
            raise ValueError('Delivery was already attempted')
        if not conn.execute("UPDATE agent_commitments SET state='cancelled' WHERE id=? AND state='pending'",
                            (identifier,)).rowcount:
            raise ValueError('Pending wake-up not found')
        if routed:
            conn.execute("UPDATE outreach SET state='cancelled' WHERE key=? AND state IN ('pending','ready')",
                         (f'reminder:{identifier}',))
    return {'status': 'cancelled', 'id': identifier}


def details(identifier):
    with _connection() as conn:
        job = conn.execute('SELECT * FROM agent_commitments WHERE id=?', (identifier,)).fetchone()
        if not job:
            raise ValueError('Wake-up not found')
        result = {'id': identifier, 'note': job['purpose'], 'status': job['state'],
                  'due_at': job['due_at'], 'expires_at': job['expires_at']}
        if job['mode'] == 'reminder':
            outcome = delivery_status(conn, identifier)
            result['delivery'] = dict(outcome) if outcome else None
            if job['state'] == 'pending' and not delivery_started(outcome):
                timing = reminder_timing(conn, job)
                if timing:
                    result['due_at'], result['expires_at'] = map(routines.stamp, timing)
        else:
            run = conn.execute("""SELECT action,reason,created_at FROM agent_runs
                WHERE EXISTS (SELECT 1 FROM json_each(reasons,'$.commitments')
                              WHERE json_extract(value,'$.id')=?)
                ORDER BY created_at DESC LIMIT 1""", (identifier,)).fetchone()
            result['last_run'] = dict(run) if run else None
        return result


def reminder_timing(conn, job):
    if job['event_id'] is not None:
        return event_timing(conn, job['event_id'], job['offset_minutes'])
    return tuple(map(datetime.fromisoformat, (job['due_at'], job['expires_at'])))


def queue_reminders(conn, now):
    for job in conn.execute("SELECT * FROM agent_commitments WHERE mode='reminder' AND state='pending'").fetchall():
        identifier = job['id']
        key = f'reminder:{identifier}'
        outcome = delivery_status(conn, identifier)
        if delivery_started(outcome):
            continue
        timing = reminder_timing(conn, job)
        if timing is None or timing[1] <= now:
            state = 'cancelled' if timing is None else 'expired'
            conn.execute('UPDATE agent_commitments SET state=? WHERE id=?', (state, identifier))
            conn.execute("UPDATE outreach SET state=? WHERE key=? AND state IN ('pending','ready')", (state, key))
            continue
        due, expires = timing
        at, until = routines.stamp(due), routines.stamp(expires)
        if (at, until) != (job['due_at'], job['expires_at']):
            conn.execute('UPDATE agent_commitments SET due_at=?,expires_at=? WHERE id=?', (at, until, identifier))
        if outcome and outcome['state'] == 'submitted':
            conn.execute('UPDATE outreach SET ready_at=?,expires_at=? WHERE key=?', (at, until, key))
            continue
        if due <= now or outcome:
            conn.execute("""INSERT INTO outreach(key,kind,reference,ready_at,expires_at,text)
                VALUES(?,'reminder',?,?,?,?) ON CONFLICT(key) DO UPDATE SET
                ready_at=excluded.ready_at,expires_at=excluded.expires_at,state='pending',attempted_at=NULL
                WHERE outreach.ready_at<>excluded.ready_at OR outreach.expires_at<>excluded.expires_at""",
                (key, str(identifier), at, until, job['purpose']))


def reminder_relevant(conn, row, now):
    job = conn.execute("SELECT * FROM agent_commitments WHERE id=? AND mode='reminder' AND state='pending'",
                       (row['reference'],)).fetchone()
    timing = reminder_timing(conn, job) if job else None
    return bool(timing and now < timing[1] and (
        row['channel'] == 'app' or timing[0] <= now and routines.stamp(timing[0]) == row['ready_at']))


def has_event_reminder(conn, event_id, begins):
    return bool(conn.execute("""SELECT 1 FROM agent_commitments j LEFT JOIN outreach o
        ON o.key='reminder:' || j.id
        WHERE j.mode='reminder' AND j.event_id=? AND j.state='pending'
        AND (o.state IS NULL OR o.state IN ('pending','ready') OR o.expires_at=?)""",
        (event_id, routines.stamp(begins))).fetchone())


def replaces_event_notice(conn, row):
    event_id = row['reference']
    timing = event_timing(conn, event_id, 15)
    return bool(timing and row['ready_at'] == routines.stamp(timing[0])
                and has_event_reminder(conn, event_id, timing[1]))


def routine_wakes(conn, cfg, start, end, now):
    zone = ZoneInfo(cfg['timezone'])
    day = max(now, start).astimezone(zone).date()
    last_day = end.astimezone(zone).date()
    habits = conn.execute("""SELECT h.*, g.name group_name FROM routine_habits h
        JOIN routine_groups g ON h.group_id=g.id WHERE h.archived=0 AND g.archived=0""").fetchall()
    plan = night.plan(conn)
    occurrences = {(r['habit_id'], r['day']): r for r in conn.execute(
        'SELECT * FROM routine_occurrences WHERE day BETWEEN ? AND ?', (day.isoformat(), last_day.isoformat()))}
    sessions = {r['day']: r for r in conn.execute(
        'SELECT * FROM routine_night_sessions WHERE day BETWEEN ? AND ?', (day.isoformat(), last_day.isoformat()))}
    while day <= last_day:
        def at(clock):
            return datetime.combine(day, time.fromisoformat(clock), zone)

        for habit in habits:
            occurrence = occurrences.get((habit['id'], day.isoformat()))
            if occurrence:
                if occurrence['status'] != 'pending' or not occurrence['deadline_confirmed']:
                    continue
                due = max(datetime.fromisoformat(occurrence[field]) for field in
                          ('due_at', 'next_check_at', 'snoozed_until') if occurrence[field])
                expires = datetime.fromisoformat(occurrence['cutoff_at'])
                name = occurrence['name']
            elif habit['due_time'] and day.weekday() in json.loads(habit['weekdays']):
                due, expires, name = at(habit['due_time']), at(cfg['cutoff']), habit['name']
            else:
                continue
            due = max(due, at(cfg['quiet_end']))
            if max(start, now) <= due <= end and due < min(expires, at(cfg['cutoff'])):
                yield (f"routine:{habit['id']}:{day}", 'routine', due, expires, f'Check whether {name} is complete.')

        if plan and plan['enabled']:
            session = sessions.get(day.isoformat())
            if session:
                due = max(datetime.fromisoformat(session[field]) for field in
                          ('starts_at', 'next_check_at', 'snoozed_until') if session[field])
                expires = datetime.fromisoformat(session['bedtime_at'])
            else:
                due, expires = at(plan['start_time']), at(plan['bedtime_target'])
            due = max(due, at(cfg['quiet_end']))
            if max(start, now) <= due <= end and due < min(expires, at(cfg['cutoff'])):
                yield (f'night:{day}', 'wind_down', due, expires, 'Check whether it is time to start winding down.')
        day += timedelta(days=1)


def upcoming(start, end):
    from accountability import system_wakes
    now = routines.now_utc()
    if end < start or end - start > timedelta(days=31):
        raise ValueError('Supply an ordered time range of at most 31 days')
    cfg = routines.settings()
    zone = ZoneInfo(cfg['timezone'])
    items = []

    def add(identifier, kind, source, due, expires, note, status='scheduled'):
        items.append({'id': identifier, 'kind': kind, 'source': source, 'status': status,
                      'due_at': due.astimezone(zone).isoformat(), 'note': note,
                      **({'expires_at': expires.astimezone(zone).isoformat()} if expires else {})})

    with _connection() as conn:
        for identifier, kind, due, expires, note in routine_wakes(conn, cfg, start, end, now):
            add(identifier, kind, 'system', due, expires, note)
        heartbeat = datetime.fromisoformat(conn.execute('SELECT next_check_at FROM agent_clock WHERE id=1').fetchone()[0])
        if max(now, start) <= heartbeat <= end:
            add('heartbeat', 'heartbeat', 'system', heartbeat, None, 'Check whether anything needs attention.')
        routed = conn.execute("SELECT 1 FROM sqlite_master WHERE name='outreach'").fetchone()
        for job in conn.execute("SELECT * FROM agent_commitments WHERE state='pending'"):
            timing = reminder_timing(conn, job)
            if not timing:
                continue
            due, expires = timing
            if not start <= due <= end or expires <= now:
                continue
            outcome = None
            if routed and job['mode'] == 'reminder':
                outcome = delivery_status(conn, job['id'])
                if delivery_started(outcome):
                    continue
                if outcome and outcome['state'] == 'submitted':
                    outcome = None
            kind = 'reminder' if job['mode'] == 'reminder' else 'check'
            add(job['id'], kind, 'max', due, expires, job['purpose'], outcome['state'] if outcome else 'scheduled')
        if routed:
            for key, kind, reference, due, expires, note in system_wakes(now, start, end):
                if kind == 'event' and replaces_event_notice(conn, {'reference': reference, 'ready_at': routines.stamp(due)}):
                    continue
                outcome = conn.execute('SELECT state FROM outreach WHERE key=?', (key,)).fetchone()
                if not outcome or outcome['state'] in ('pending', 'ready'):
                    add(key, kind, 'system', due, expires, note, outcome['state'] if outcome else 'scheduled')
            from services import outreach_policy
            for row in conn.execute("""SELECT * FROM outreach WHERE kind='followup' AND state IN ('pending','ready')
                AND ready_at BETWEEN ? AND ? AND expires_at>?""",
                (routines.stamp(start), routines.stamp(end), routines.stamp(now))):
                if outreach_policy.relevant(conn, row, now):
                    due, expires = map(datetime.fromisoformat, (row['ready_at'], row['expires_at']))
                    add(row['key'], row['kind'], 'system', due, expires, row['text'], row['state'])
    items.sort(key=lambda item: datetime.fromisoformat(item['due_at']))
    return {'timezone': zone.key, 'items': items[:100], 'truncated': len(items) > 100}
