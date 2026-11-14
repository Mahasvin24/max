"""Private API for the Telegram bridge and Max’s shared agent."""
import logging
import os
import secrets

from flask import Blueprint, request
from pydantic import Field
from typing import Literal

from services import outreach_policy
from database import delivery, memory, model_usage, proactive, routines
from database.helpers import _connection
from http_validation import body
from work_models import WorkInput

router = Blueprint('channels', __name__)
log = logging.getLogger(__name__)


def initialize():
    with _connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS telegram_thread (
                id INTEGER PRIMARY KEY CHECK(id=1), conversation_id INTEGER REFERENCES conversations(id) ON DELETE SET NULL);
            INSERT OR IGNORE INTO telegram_thread(id) VALUES(1);
            CREATE TABLE IF NOT EXISTS telegram_inbox (
                id TEXT PRIMARY KEY, message_id INTEGER REFERENCES messages(id) ON DELETE SET NULL);
        """)


def _message(conn, role, content):
    now = routines.stamp(routines.now_utc())
    conversation = conn.execute('SELECT conversation_id FROM telegram_thread').fetchone()[0]
    if conversation is None:
        conversation = conn.execute('INSERT INTO conversations(title,created_at,updated_at) VALUES(?,?,?)',
                                    ('Telegram', now, now)).lastrowid
        conn.execute('UPDATE telegram_thread SET conversation_id=?', (conversation,))
    message = conn.execute('INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)',
                           (conversation, role, content, now)).lastrowid
    conn.execute('UPDATE conversations SET updated_at=? WHERE id=?', (now, conversation))
    return conversation, message


@router.before_request
def require_bridge():
    if request.path.startswith('/internal/'):
        expected = os.getenv('MAX_BRIDGE_TOKEN', '')
        supplied = request.headers.get('Authorization', '').removeprefix('Bearer ')
        if not expected or not secrets.compare_digest(expected.encode(), supplied.encode()):
            return {'detail': 'Unauthorized'}, 401


class Status(WorkInput):
    state: Literal['connected', 'offline', 'pairing_required']


class Inbound(WorkInput):
    id: str = Field(min_length=1, max_length=256)
    text: str = Field(min_length=1, max_length=8000)


class Result(WorkInput):
    state: Literal['submitted', 'uncertain']


@router.post('/internal/telegram/status')
@body(Status)
def status(body):
    delivery.set_channel_status(body.state)
    return {'ok': True}


@router.post('/internal/telegram/inbound')
@body(Inbound)
def inbound(body):
    from agent import llm
    from database import messages
    from datetime import timedelta

    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM telegram_inbox WHERE id=?', (body.id,)).fetchone():
            return {'accepted': True}
        conversation, identifier = _message(conn, 'user', body.text)
        conn.execute('INSERT INTO telegram_inbox VALUES(?,?)', (body.id, identifier))
    proactive.note_interaction()
    memory.record_episode(identifier)
    history = [m for m in messages.list_for_conversation(conversation) if m['id'] <= identifier]
    try:
        reply = ''.join(llm.message(history))
    except Exception:
        log.exception('Telegram response failed')
        reply = 'Max could not finish the reply. Please try again in a moment.'
    now = routines.now_utc()
    with _connection() as conn:
        _, message_id = _message(conn, 'assistant', reply)
        conn.execute("""INSERT INTO outreach(key,kind,ready_at,expires_at,text,state,channel,message_id)
            VALUES(?,'reply',?,?,?,'ready','telegram',?)""",
            ('reply:telegram:' + body.id,
             routines.stamp(now), routines.stamp(now + timedelta(hours=24)), reply, message_id))
    return {'accepted': True}


@router.post('/internal/telegram/claim')
def claim():
    now = routines.now_utc()
    stamp = routines.stamp(now)
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        for row in conn.execute("""SELECT * FROM outreach WHERE channel='telegram' AND state='ready'
            AND ready_at<=? AND expires_at>?
            ORDER BY (kind='reply') DESC,(kind='reminder') DESC,ready_at""", (stamp, stamp)).fetchall():
            if row['kind'] != 'reply':
                if not outreach_policy.relevant(conn, row, now):
                    conn.execute("UPDATE outreach SET state='cancelled' WHERE key=?", (row['key'],))
                    continue
                if not outreach_policy.allowed(conn, row, now):
                    conn.execute("UPDATE outreach SET state='pending',attempted_at=NULL WHERE key=?", (row['key'],))
                    continue
            conn.execute("UPDATE outreach SET state='sending',attempted_at=? WHERE key=?", (stamp, row['key']))
            return {'item': {'id': row['key'], 'text': row['text']}}
    return {'item': None}


@router.put('/internal/telegram/result/<path:key>')
@body(Result)
def result(key, body):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute("SELECT * FROM outreach WHERE key=? AND channel='telegram' AND state IN ('sending','uncertain')", (key,)).fetchone()
        if row:
            message_id = row['message_id']
            if body.state == 'submitted' and message_id is None:
                _, message_id = _message(conn, 'assistant', row['text'])
            conn.execute('UPDATE outreach SET state=?,message_id=? WHERE key=?', (body.state, message_id, key))
            if row['kind'] == 'routine':
                conn.execute('UPDATE routine_decisions SET delivery_state=? WHERE id=?',
                             ('requested' if body.state == 'submitted' else 'uncertain', row['reference']))
    return {'ok': True}


class Settings(WorkInput):
    channel: Literal['app', 'telegram']
    morning: str | None = Field(default=None, pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$')
    weekly_day: int | None = Field(default=None, ge=0, le=6)
    weekly_time: str | None = Field(default=None, pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$')


@router.get('/delivery/settings')
def settings():
    return delivery.settings()


@router.put('/delivery/settings')
@body(Settings)
def save_settings(body):
    return delivery.save_settings(body.model_dump(exclude_unset=True))


@router.get('/trial/status')
def trial_status():
    from database import calendar

    with _connection() as conn:
        failures = conn.execute("SELECT count(*) FROM outreach WHERE state='uncertain'").fetchone()[0]
        telegram = delivery.channel_status(conn)
    state = calendar.connection()
    return {'calendar': {'connected': bool(state['refresh_token']), 'synced_at': state['synced_at']},
            'telegram': telegram, 'uncertain_sends': failures, 'model_usage': model_usage.totals()}
