"""Durable publication of model-written replies and wake messages."""
from datetime import timedelta

from features.chat import conversations, messages
from database import settings
from .helpers import _connection


def initialize():
    with _connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS delivery_settings (
                id INTEGER PRIMARY KEY CHECK(id=1), channel TEXT NOT NULL);
            INSERT OR IGNORE INTO delivery_settings VALUES(1,'telegram');
            CREATE TABLE IF NOT EXISTS outreach (
                key TEXT PRIMARY KEY, kind TEXT NOT NULL, reference TEXT,
                ready_at TEXT NOT NULL, expires_at TEXT NOT NULL, text TEXT NOT NULL,
                state TEXT NOT NULL DEFAULT 'pending', channel TEXT, message_id INTEGER,
                attempted_at TEXT);
            CREATE TABLE IF NOT EXISTS telegram_status (
                id INTEGER PRIMARY KEY CHECK(id=1), state TEXT NOT NULL, updated_at TEXT NOT NULL);
        """)


def preference():
    with _connection() as conn:
        return dict(conn.execute('SELECT channel FROM delivery_settings').fetchone())


def save_settings(values):
    with _connection() as conn:
        conn.execute('UPDATE delivery_settings SET channel=? WHERE id=1', (values['channel'],))
    return preference()


def channel_status(conn):
    row = conn.execute('SELECT * FROM telegram_status WHERE id=1').fetchone()
    return dict(row) if row else {'state': 'unconfigured', 'updated_at': None}


def set_channel_status(state):
    with _connection() as conn:
        conn.execute('INSERT OR REPLACE INTO telegram_status VALUES(1,?,?)',
                     (state, settings.stamp(settings.now_utc())))


def publish_wake(conn, job, text, now, *, change_update=False):
    if not text or not text.strip():
        return
    at = settings.stamp(now)
    kind = 'change_update' if change_update else job['kind']
    expires = settings.stamp(now + timedelta(hours=24)) if change_update else job['expires_at']
    conn.execute("""INSERT OR IGNORE INTO outreach(key,kind,reference,ready_at,expires_at,text)
        VALUES(?,?,?,?,?,?)""", (f"wake:{job['id']}", kind, str(job['id']), at, expires, text))


def valid_for_delivery(conn, row, now):
    if row['expires_at'] <= settings.stamp(now):
        return False
    if row['kind'] in ('reply', 'change_update'):
        return True
    from features.wakes import wakeups
    job = conn.execute('SELECT * FROM wake_jobs WHERE id=?', (row['reference'],)).fetchone()
    return bool(job and wakeups.eligible(conn, job, now))


def attach_message(conn, row):
    if row['message_id'] is not None:
        return row['message_id']
    return messages.append(conn, conversations.ensure_shared(conn), 'assistant', row['text'], source='proactive')['id']


def route(now):
    at = settings.stamp(now)
    quiet = settings.quiet(now)
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.execute("""UPDATE wake_jobs SET state='missed',outcome='Reminder expired before delivery'
            WHERE kind='reminder' AND state='done' AND CAST(id AS TEXT) IN (
                SELECT reference FROM outreach WHERE kind='reminder' AND state IN ('pending','ready')
                AND message_id IS NULL AND expires_at<=?)""", (at,))
        conn.execute("UPDATE outreach SET state='expired' WHERE state IN ('pending','ready') AND expires_at<=?", (at,))
        conn.execute("""UPDATE outreach SET state='uncertain' WHERE state='sending' AND attempted_at<=?""",
                     (settings.stamp(now-timedelta(minutes=5)),))
        channel = conn.execute('SELECT channel FROM delivery_settings WHERE id=1').fetchone()[0]
        telegram = channel_status(conn)
        if channel == 'telegram' and (telegram['state'] != 'connected' or
                                      telegram['updated_at'] < settings.stamp(now - timedelta(seconds=90))):
            channel = 'app'
        conn.execute("""UPDATE outreach SET state='pending',channel=NULL
            WHERE state='ready' AND channel!=? AND kind!='reply'""", (channel,))
        for row in conn.execute("SELECT * FROM outreach WHERE state='pending' AND ready_at<=? ORDER BY ready_at,key", (at,)):
            if not valid_for_delivery(conn, row, now):
                conn.execute("UPDATE outreach SET state='cancelled' WHERE key=?", (row['key'],))
                continue
            if quiet and row['kind'] not in ('reminder','reply'):
                continue
            message_id = attach_message(conn, row) if channel == 'app' else row['message_id']
            conn.execute("UPDATE outreach SET state='ready',channel=?,message_id=? WHERE key=?",
                         (channel, message_id, row['key']))


def claim(channel, now=None):
    now = now or settings.now_utc()
    at = settings.stamp(now)
    quiet = settings.quiet(now)
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        for row in conn.execute("""SELECT * FROM outreach WHERE channel=? AND state='ready'
            AND ready_at<=? AND expires_at>? ORDER BY (kind='reply') DESC,(kind='reminder') DESC,ready_at""",
            (channel, at, at)):
            if not valid_for_delivery(conn, row, now):
                conn.execute("UPDATE outreach SET state='cancelled' WHERE key=?", (row['key'],))
                continue
            if quiet and row['kind'] not in ('reminder','reply'):
                conn.execute("UPDATE outreach SET state='pending' WHERE key=?", (row['key'],))
                continue
            conn.execute("UPDATE outreach SET state='sending',attempted_at=? WHERE key=?", (at, row['key']))
            return {'id': row['key'], 'text': row['text']}
    return None


def confirm(channel, key, state):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute("""SELECT * FROM outreach WHERE key=? AND channel=?
            AND state IN ('sending','uncertain')""", (key, channel)).fetchone()
        if row:
            message_id = attach_message(conn, row) if state == 'submitted' else row['message_id']
            conn.execute("UPDATE outreach SET state=?,message_id=? WHERE key=?", (state, message_id, key))
