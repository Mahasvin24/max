"""Personal Google event cache, accepted work blocks, and attendance."""
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from database import settings
from database.helpers import _connection


def initialize():
    with _connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS calendar_connection (
                id INTEGER PRIMARY KEY CHECK(id=1), refresh_token TEXT, sync_token TEXT,
                synced_at TEXT, oauth_state TEXT, oauth_expires TEXT);
            INSERT OR IGNORE INTO calendar_connection(id) VALUES(1);
            CREATE TABLE IF NOT EXISTS calendar_events (
                id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS attendance (
                event_id TEXT PRIMARY KEY, status TEXT NOT NULL, source TEXT NOT NULL,
                observed_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS attendance_event_snapshots (
                event_id TEXT PRIMARY KEY REFERENCES attendance(event_id),
                title TEXT NOT NULL, starts_at TEXT NOT NULL, ends_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS calendar_moves (
                id INTEGER PRIMARY KEY, event_id TEXT NOT NULL, etag TEXT NOT NULL,
                start TEXT NOT NULL, end TEXT NOT NULL, confirmed INTEGER NOT NULL DEFAULT 0);
        """)


def connection():
    with _connection() as conn:
        return dict(conn.execute('SELECT * FROM calendar_connection WHERE id=1').fetchone())


def write_sync(events, token, full):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if full:
            conn.execute('DELETE FROM calendar_events')
        for event in events:
            if event.get('status') == 'cancelled':
                conn.execute('DELETE FROM calendar_events WHERE id=?', (event['id'],))
            else:
                store(conn, event)
        conn.execute('UPDATE calendar_connection SET sync_token=?,synced_at=? WHERE id=1',
                     (token, settings.stamp(settings.now_utc())))


def store(conn, event):
    conn.execute('INSERT OR REPLACE INTO calendar_events VALUES(?,?)',
                 (event['id'], json.dumps(event)))


def event(identifier):
    with _connection() as conn:
        row = conn.execute('SELECT data FROM calendar_events WHERE id=?', (identifier,)).fetchone()
    if row is None:
        raise ValueError('Event not found')
    return json.loads(row['data'])


def items(start, end):
    zone = ZoneInfo(settings.settings()['timezone'])
    local_start = datetime.fromisoformat(start).astimezone(zone)
    local_end = datetime.fromisoformat(end).astimezone(zone)
    with _connection() as conn:
        events = conn.execute("""SELECT e.data,a.status AS attendance FROM calendar_events e
            LEFT JOIN attendance a ON e.id=a.event_id WHERE
            (julianday(json_extract(data,'$.start.dateTime')) < julianday(?)
             AND julianday(json_extract(data,'$.end.dateTime')) > julianday(?))
            OR (json_extract(data,'$.start.date') || 'T00:00:00' < ?
                AND json_extract(data,'$.end.date') || 'T00:00:00' > ?)""",
            (end, start, local_end.replace(tzinfo=None).isoformat(), local_start.replace(tzinfo=None).isoformat())).fetchall()
        blocks = conn.execute("""SELECT b.id,b.task_id,b.starts_at,b.ends_at,t.title FROM work_blocks b
            JOIN work_tasks t ON t.id=b.task_id WHERE t.status='open' AND b.starts_at<? AND b.ends_at>?
            ORDER BY b.starts_at""", (end, start)).fetchall()
    external = []
    for row in events:
        value = json.loads(row['data'])
        external.append({'kind': 'event', 'id': value['id'], 'title': value.get('summary', 'Untitled event'),
                         'starts_at': value['start'].get('dateTime') or value['start']['date'],
                         'ends_at': value['end'].get('dateTime') or value['end']['date'],
                         'all_day': 'date' in value['start'], 'busy': value.get('transparency') != 'transparent',
                         'location': value.get('location'),
                         'attendance': row['attendance'] or 'unknown'})
    return sorted(external + [{'kind': 'block', **dict(block)} for block in blocks],
                  key=lambda item: item['starts_at'])


def record_attendance(identifier, observed, status, source):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute('SELECT data FROM calendar_events WHERE id=?', (identifier,)).fetchone()
        if row is None:
            raise ValueError('Event not found')
        return _record_attendance(conn, identifier, json.loads(row['data']), observed, status, source)


def _record_attendance(conn, identifier, record, observed, status, source):
    if source == 'device':
        start = record.get('start', {}).get('dateTime')
        end = record.get('end', {}).get('dateTime')
        if not start or not end or not datetime.fromisoformat(start) <= observed < datetime.fromisoformat(end):
            raise ValueError('Observation must be inside the timed event')
    result = conn.execute("""INSERT INTO attendance VALUES(?,?,?,?)
        ON CONFLICT(event_id) DO UPDATE SET status=excluded.status,source=excluded.source,
        observed_at=excluded.observed_at WHERE excluded.source='user' OR attendance.source!='user'""",
        (identifier, status, source, settings.stamp(observed)))
    if result.rowcount:
        conn.execute("""INSERT INTO attendance_event_snapshots VALUES(?,?,?,?)
            ON CONFLICT(event_id) DO NOTHING""", (
            identifier, record.get('summary', 'Untitled event'),
            record['start'].get('dateTime') or record['start']['date'],
            record['end'].get('dateTime') or record['end']['date']))
    return dict(conn.execute('SELECT * FROM attendance WHERE event_id=?', (identifier,)).fetchone())


def move_block(identifier, start, end, wake_id=None):
    from features.wakes import activity

    if start < settings.now_utc() or end <= start:
        raise ValueError('Choose a future start and end for the work block')
    before_at, after_at = settings.stamp(start), settings.stamp(end)
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute("""SELECT b.*,t.title FROM work_blocks b JOIN work_tasks t ON t.id=b.task_id
            WHERE b.id=? AND t.status='open'""", (identifier,)).fetchone()
        if row is None:
            raise ValueError('The block no longer belongs to an open task')
        for item in items(before_at, after_at):
            if item['kind'] == 'block' and item['id'] == identifier:
                continue
            if item.get('busy', True):
                raise ValueError('That time overlaps another event or work block')
        before = {'starts_at': row['starts_at'], 'ends_at': row['ends_at']}
        after = {'starts_at': before_at, 'ends_at': after_at}
        conn.execute('UPDATE work_blocks SET starts_at=?,ends_at=? WHERE id=?', (before_at, after_at, identifier))
        change = activity.record(conn, wake_id, 'work_block', identifier, row['title'], before, after)
    return {'id': identifier, 'change': change}
