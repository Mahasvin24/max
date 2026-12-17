"""Labeled, scoped controls for Max-owned data."""
from datetime import datetime, time, timedelta

from flask import Blueprint, request
from pydantic import Field
from werkzeug.exceptions import Conflict

from agent.turns import lock
from features.wakes import activity, wakeups
from features.chat import memory
from features.work import data_controls
from database import settings
from database.helpers import _connection
from http_validation import body
from features.work.work_models import WorkInput

router = Blueprint('data', __name__, url_prefix='/data')


def _cursor(conn):
    return conn.execute('SELECT through_id FROM chat_compaction WHERE id=1').fetchone()[0]


@router.get('/overview')
def overview():
    now = settings.now_utc()
    zone = settings.zone()
    today = now.astimezone(zone).date()
    first = today - timedelta(days=today.weekday() + 21)
    weeks = {(first + timedelta(weeks=i)).isoformat(): 0 for i in range(4)}
    with _connection() as conn:
        conn.execute('BEGIN')
        cursor = _cursor(conn)
        archive = conn.execute("""SELECT count(*) FROM messages m JOIN shared_conversation t
            ON m.conversation_id=t.conversation_id WHERE m.id<=?""", (cursor,)).fetchone()[0]
        cutoff = settings.stamp(now - timedelta(hours=memory.RECENT_HOURS))
        recent = conn.execute("""SELECT count(*) FROM messages m JOIN shared_conversation t
            ON m.conversation_id=t.conversation_id WHERE julianday(m.created_at)>=julianday(?)""", (cutoff,)).fetchone()[0]
        for row in conn.execute("""SELECT m.created_at FROM messages m JOIN shared_conversation t
                ON m.conversation_id=t.conversation_id WHERE julianday(m.created_at)>=julianday(?)""",
                (settings.stamp(datetime.combine(first, time(), zone)),)):
            day = datetime.fromisoformat(row[0]).astimezone(zone).date()
            week = (day - timedelta(days=day.weekday())).isoformat()
            if week in weeks:
                weeks[week] += 1
        return {'archive_count': archive, 'archive_through': cursor, 'recent_count': recent,
                'chat_activity': [{'week': week, 'messages': count} for week, count in weeks.items()],
                'memories': memory.active(conn, settings.stamp(now)),
                'tasks': conn.execute('SELECT count(*) FROM work_tasks').fetchone()[0],
                'goals': conn.execute('SELECT count(*) FROM work_goals').fetchone()[0],
                'work_blocks': conn.execute('SELECT count(*) FROM work_blocks').fetchone()[0],
                'plans': conn.execute('SELECT count(*) FROM plans').fetchone()[0],
                'work_preview': data_controls.preview(conn),
                'synced_events': conn.execute('SELECT count(*) FROM calendar_events').fetchone()[0]}


@router.get('/archive')
def archive():
    with _connection() as conn:
        before = request.args.get('before', _cursor(conn)+1, type=int)
        rows = conn.execute("""SELECT m.* FROM messages m JOIN shared_conversation t
            ON m.conversation_id=t.conversation_id WHERE m.id<=? AND m.id<? ORDER BY m.id DESC LIMIT 51""",
            (_cursor(conn), before)).fetchall()
        return {'items': [dict(row) for row in rows[:50]], 'next_before': rows[49]['id'] if len(rows) > 50 else None}


class ClearArchive(WorkInput):
    through_id: int = Field(ge=0)


@router.post('/archive/clear')
@body(ClearArchive)
def clear_archive(body):
    with lock, _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if body.through_id != _cursor(conn):
            raise Conflict(description='The archive changed. Review the updated data before clearing.')
        if conn.execute("""SELECT 1 FROM chat_forms WHERE message_id<=? AND state='submitting'""",
                        (body.through_id,)).fetchone():
            raise Conflict(description='A Calendar form is awaiting its result.')
        conn.execute('DELETE FROM chat_checkpoints')
        conn.execute('DELETE FROM memory_suppressed_sources WHERE message_id<=?', (body.through_id,))
        removed = conn.execute("""DELETE FROM messages WHERE id<=?
            AND conversation_id=(SELECT conversation_id FROM shared_conversation)""", (body.through_id,)).rowcount
        return {'removed': removed}


@router.delete('/memory/<int:identifier>')
def forget(identifier):
    with lock:
        return memory.forget(identifier)


class ClearWork(WorkInput):
    preview: str = Field(min_length=64, max_length=64)


@router.post('/work/clear')
@body(ClearWork)
def clear_work(body):
    with lock:
        try:
            data_controls.clear(body.preview)
        except ValueError as error:
            raise Conflict(description=str(error)) from error
    return {'status': 'ok'}


@router.get('/wakes')
def list_wakes():
    return {'items': wakeups.list_jobs(), 'changes': activity.pending()}


@router.delete('/wakes/<int:identifier>')
def cancel(identifier):
    try:
        return wakeups.cancel(identifier)
    except ValueError as error:
        raise Conflict(description=str(error)) from error
