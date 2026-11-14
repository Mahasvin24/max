"""Durable delivery routing shared by the worker and the channel adapter."""
from . import proactive, routines
from .helpers import _connection


def initialize():
    with _connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS delivery_settings (
                id INTEGER PRIMARY KEY CHECK(id=1), channel TEXT NOT NULL,
                morning TEXT, weekly_day INTEGER, weekly_time TEXT);
            INSERT OR IGNORE INTO delivery_settings(id,channel,weekly_day,weekly_time)
                VALUES(1,'telegram',0,'17:00');
            UPDATE delivery_settings SET channel='telegram' WHERE channel='whatsapp';
            CREATE TABLE IF NOT EXISTS outreach (
                key TEXT PRIMARY KEY, kind TEXT NOT NULL, reference TEXT,
                ready_at TEXT NOT NULL, expires_at TEXT NOT NULL, text TEXT NOT NULL,
                state TEXT NOT NULL DEFAULT 'pending', channel TEXT, message_id INTEGER,
                attempted_at TEXT);
            CREATE TABLE IF NOT EXISTS telegram_status (
                id INTEGER PRIMARY KEY CHECK(id=1), state TEXT NOT NULL, updated_at TEXT NOT NULL);
        """)


def settings():
    with _connection() as conn:
        return dict(conn.execute('SELECT channel,morning,weekly_day,weekly_time FROM delivery_settings').fetchone())


def save_settings(values):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        current = dict(conn.execute('SELECT channel,morning,weekly_day,weekly_time FROM delivery_settings').fetchone()) | values
        conn.execute('UPDATE delivery_settings SET channel=?,morning=?,weekly_day=?,weekly_time=? WHERE id=1',
                     tuple(current[key] for key in ('channel', 'morning', 'weekly_day', 'weekly_time')))
    return current


def channel_status(conn):
    row = conn.execute('SELECT * FROM telegram_status WHERE id=1').fetchone()
    return dict(row) if row else {'state': 'unconfigured', 'updated_at': None}


def set_channel_status(state):
    with _connection() as conn:
        conn.execute('INSERT OR REPLACE INTO telegram_status VALUES(1,?,?)',
                     (state, routines.stamp(routines.now_utc())))


def publish_app(conn, row, now):
    stamp = routines.stamp(now)
    if row['kind'] == 'routine':
        conn.execute("UPDATE routine_decisions SET delivery_state='pending' WHERE id=?", (row['reference'],))
        conn.execute('UPDATE routine_decisions SET created_at=? WHERE id=?', (stamp, row['reference']))
        proactive.publish_decision(conn, row['reference'], now, route=False)
        conn.execute("""UPDATE outreach SET state='submitted',channel='app',
            message_id=(SELECT message_id FROM routine_decisions WHERE id=?) WHERE key=?""",
            (row['reference'], row['key']))
        return
    conn.execute("""INSERT OR IGNORE INTO routine_decisions
        (id,group_id,occurrence_ids,created_at,action,message,reason,model,next_check_at,delivery_state,kind)
        VALUES(?,0,'[]',?,'notify',?,?, 'scheduler',?,'pending','checkin')""",
        (row['key'], stamp, row['text'], row['kind'], stamp))
    proactive.publish_decision(conn, row['key'], now, route=False)
    conn.execute("""UPDATE outreach SET state='submitted',channel='app',
        message_id=(SELECT message_id FROM routine_decisions WHERE id=?) WHERE key=?""", (row['key'], row['key']))


def report_model_outage(now):
    from datetime import timedelta

    with _connection() as conn:
        stamp = routines.stamp(now)
        last = routines.stamp(now - timedelta(hours=6))
        if not conn.execute("SELECT 1 FROM outreach WHERE kind='outage' AND ready_at>?", (last,)).fetchone():
            conn.execute("""INSERT OR IGNORE INTO outreach(key,kind,ready_at,expires_at,text)
                VALUES(?,'outage',?,?,?)""", ('outage:' + stamp, stamp,
                    routines.stamp(now + timedelta(hours=12)),
                    'Max’s model is temporarily unavailable. Scheduled reminders can still run.'))
