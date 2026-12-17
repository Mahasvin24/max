"""Private API for the Telegram bridge and Max’s shared agent."""
import logging
import os
import secrets

from flask import Blueprint, request
from pydantic import Field
from typing import Literal

from database import delivery, model_usage, settings as clock
from database.helpers import _connection
from http_validation import body
from features.work.work_models import WorkInput

router = Blueprint('channels', __name__)
log = logging.getLogger(__name__)


def initialize():
    with _connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS telegram_inbox (
                id TEXT PRIMARY KEY, message_id INTEGER REFERENCES messages(id) ON DELETE SET NULL);
        """)


def _message(conn, role, content, *, reply_to_id=None):
    from features.chat import conversations, messages

    return messages.append(conn, conversations.ensure_shared(conn), role, content, source='telegram', reply_to_id=reply_to_id)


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
    sent_at: int | None = Field(default=None, gt=0)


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
    from features.chat import messages
    from datetime import datetime, timedelta

    if os.getenv('MAX_REQUIRE_GENERATION') == '1' and (body.sent_at is None or
            body.sent_at <= int(datetime.fromisoformat(clock.settings()['created_at']).timestamp())):
        return {'accepted': True, 'discarded': 'before_cutover'}

    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if conn.execute('SELECT 1 FROM telegram_inbox WHERE id=?', (body.id,)).fetchone():
            return {'accepted': True}
        saved = _message(conn, 'user', body.text)
        conversation, identifier = saved['conversation_id'], saved['id']
        conn.execute('INSERT INTO telegram_inbox VALUES(?,?)', (body.id, identifier))
    history = messages.history(conversation, identifier)
    try:
        reply = ''.join(llm.message(history))
    except Exception:
        log.exception('Telegram response failed')
        return {'accepted': True, 'reply': 'failed'}
    if not reply.strip():
        return {'accepted': True, 'reply': 'empty'}
    now = clock.now_utc()
    with _connection() as conn:
        message_id = _message(conn, 'assistant', reply, reply_to_id=identifier)['id']
        conn.execute("""INSERT INTO outreach(key,kind,ready_at,expires_at,text,state,channel,message_id)
            VALUES(?,'reply',?,?,?,'ready','telegram',?)""",
            ('reply:telegram:' + body.id,
             clock.stamp(now), clock.stamp(now + timedelta(hours=24)), reply, message_id))
    return {'accepted': True}


@router.post('/internal/telegram/claim')
def claim():
    return {'item': delivery.claim('telegram')}


@router.put('/internal/telegram/result/<path:key>')
@body(Result)
def result(key, body):
    delivery.confirm('telegram', key, body.state)
    return {'ok': True}


@router.post('/notifications/claim')
def claim_notification():
    return {'item': delivery.claim('app')}


@router.put('/notifications/<path:key>/ack')
def acknowledge_notification(key):
    delivery.confirm('app', key, 'submitted')
    return {'ok': True}


class Settings(WorkInput):
    channel: Literal['app', 'telegram']


@router.get('/delivery/settings')
def settings():
    return delivery.preference()


@router.put('/delivery/settings')
@body(Settings)
def save_settings(body):
    return delivery.save_settings(body.model_dump(exclude_unset=True))


@router.get('/trial/status')
def trial_status():
    from features.calendar import calendar

    with _connection() as conn:
        failures = conn.execute("SELECT count(*) FROM outreach WHERE state='uncertain'").fetchone()[0]
        telegram = delivery.channel_status(conn)
    state = calendar.connection()
    return {'calendar': {'connected': bool(state['refresh_token']), 'synced_at': state['synced_at']},
            'telegram': telegram, 'uncertain_sends': failures, 'model_usage': model_usage.totals()}
