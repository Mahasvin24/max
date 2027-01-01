"""Conversation-scoped drafts and idempotent form submission."""
import json
import re
import uuid
from urllib.error import URLError

from database.helpers import _connection
from features.work.work_models import DeadlineInput


# Only match standalone requests. Keep task details and conversational edits
# on the model path so Max can prefill the fields from context.
TASK_FORM_REQUEST = re.compile(
    r"(?:hey max[, ]+|max[, ]+)?(?:please )?(?:(?:can|could|would) you |i (?:want|need|would like) to )?"
    r"(?:please )?(?:(?:create|add|make|start|open|show|give)(?: me)? (?:a |the )?|new )?"
    r"(?:new |blank )?(?:task|to[- ]?do)(?: form| card)?(?: for me)?(?: please)?",
    re.IGNORECASE,
)


class FormConflict(ValueError):
    pass


class CalendarUnavailable(ValueError):
    pass


def initialize(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS chat_forms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
        message_id INTEGER REFERENCES messages(id) ON DELETE CASCADE,
        kind TEXT NOT NULL,
        revision INTEGER NOT NULL DEFAULT 1,
        state TEXT NOT NULL DEFAULT 'draft',
        timezone TEXT NOT NULL,
        fields TEXT NOT NULL,
        operation_id TEXT NOT NULL,
        event_id TEXT
    )""")
    conn.execute('CREATE INDEX IF NOT EXISTS chat_forms_message ON chat_forms(message_id)')
    conn.execute("""CREATE UNIQUE INDEX IF NOT EXISTS chat_forms_one_open
        ON chat_forms(conversation_id) WHERE state IN ('draft','submitting')""")


def _options(conn, kind):
    if kind == 'task':
        return [dict(row) for row in conn.execute("SELECT id,title AS name FROM work_goals WHERE status='active' ORDER BY id DESC")]
    return []


def _fields(row):
    fields = json.loads(row['fields'])
    return DeadlineInput.accept_legacy_deadline(fields) if row['kind'] == 'task' else fields


def _form(row, conn=None):
    if row is None:
        return None
    result = {key: row[key] for key in ('id', 'kind', 'revision', 'state', 'timezone', 'event_id')}
    result['fields'] = _fields(row)
    if conn is not None and row['state'] == 'draft':
        result['options'] = _options(conn, row['kind'])
        if row['kind'] == 'task':
            result['areas'] = [r['name'] for r in conn.execute(
                'SELECT name FROM work_areas WHERE goal_id IS NULL ORDER BY ordinary_key')]
    return result


def _active(conn, conversation):
    return conn.execute("""SELECT * FROM chat_forms WHERE conversation_id=?
        AND state IN ('draft','submitting')""", (conversation,)).fetchone()


def active(conversation):
    with _connection() as conn:
        return _form(_active(conn, conversation))


def _update(conn, row, fields):
    original = _fields(row)
    merged = original | fields
    if merged != original:
        conn.execute('UPDATE chat_forms SET fields=?,revision=revision+1 WHERE id=?',
                     (json.dumps(merged), row['id']))
        return _form(conn.execute('SELECT * FROM chat_forms WHERE id=?', (row['id'],)).fetchone())
    return _form(row)


def save_in_message(conn, conversation, values):
    row = _active(conn, conversation)
    if not row or row['id'] != values.id or row['revision'] != values.revision or row['state'] != 'draft':
        raise FormConflict('The draft changed. Reload the conversation and review it.')
    return _update(conn, row, values.validated_fields(row['kind']))


def show(conversation, source, expected, kind, fields):
    from database import settings

    timezone = settings.settings()['timezone']
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = _active(conn, conversation)
        if row is not None:
            if (expected is None or (row['id'], row['revision']) != expected
                    or row['state'] != 'draft' or row['kind'] != kind):
                raise FormConflict('Review or discard the open draft before starting another form.')
            return _update(conn, row, fields)
        if expected is not None:
            raise FormConflict('The draft is no longer editable.')
        identifier = conn.execute("""INSERT INTO chat_forms(conversation_id,message_id,kind,timezone,fields,operation_id)
            VALUES(?,?,?,?,?,?)""",
            (conversation, source, kind, timezone, json.dumps(fields), uuid.uuid4().hex)).lastrowid
        return _form(conn.execute('SELECT * FROM chat_forms WHERE id=?', (identifier,)).fetchone())


def attach(conn, message, form):
    row = conn.execute('SELECT * FROM chat_forms WHERE id=? AND conversation_id=?',
                       (form, message['conversation_id'])).fetchone()
    if row:
        conn.execute('UPDATE chat_forms SET message_id=? WHERE id=?', (message['id'], form))
        message['form'] = _form(row, conn)


def discard(conversation, values):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = _active(conn, conversation)
        if not row or row['id'] != values.id or row['revision'] != values.revision or row['state'] != 'draft':
            raise FormConflict('The draft changed. Reload the conversation and review it.')
        conn.execute("UPDATE chat_forms SET state='discarded',fields='{}' WHERE id=?", (values.id,))
        return _form(conn.execute('SELECT * FROM chat_forms WHERE id=?', (values.id,)).fetchone())


def submit(conversation, values):
    from features.calendar.calendar_tools import EventCreate
    from features.calendar import google_calendar

    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute('SELECT * FROM chat_forms WHERE conversation_id=? AND id=?',
                           (conversation, values.id)).fetchone()
        if not row:
            raise LookupError('Draft not found')
        if row['state'] == 'created' and row['revision'] == values.revision:
            return _form(row)
        if row['revision'] != values.revision or row['state'] not in ('draft', 'submitting'):
            raise FormConflict('The draft changed. Reload the conversation and review it.')
        fields = _fields(row)
        if row['state'] == 'draft':
            fields |= values.validated_fields(row['kind'])
        if row['kind'] != 'calendar_event':
            record = _create_local(conn, row['kind'], fields)
            if row['kind'] == 'task':
                fields['area'] = record['area']
            return _complete(conn, values.id, fields, record['id'])
        event = EventCreate.model_validate(fields)
        if not google_calendar.configured() or not conn.execute(
                'SELECT refresh_token FROM calendar_connection WHERE id=1').fetchone()[0]:
            raise CalendarUnavailable('Connect Google Calendar in Settings and try again.')
        conn.execute("UPDATE chat_forms SET fields=?,state='submitting' WHERE id=?",
                     (json.dumps(fields), values.id))
    start, end = event.google_times()
    try:
        saved = google_calendar.create_event(f"chat-form:{row['operation_id']}", event.title, start, end, event.location)
    except (URLError, OSError, ValueError):
        # Keep the exact payload for retry because the provider may have accepted it.
        return _form(row) | {'state': 'submitting', 'fields': fields}
    with _connection() as conn:
        return _complete(conn, values.id, fields, saved['id'])


def _complete(conn, identifier, fields, result_id):
    conn.execute("UPDATE chat_forms SET fields=?,state='created',event_id=? WHERE id=?",
                 (json.dumps(fields), str(result_id), identifier))
    return _form(conn.execute('SELECT * FROM chat_forms WHERE id=?', (identifier,)).fetchone())


def _create_local(conn, kind, fields):
    from features.work import work
    from features.work.work_models import GoalCreate, TaskCreate

    model = TaskCreate if kind == 'task' else GoalCreate
    values = {key: value for key, value in fields.items() if value is not None}
    return work._create(conn, kind, model.model_validate(values).model_dump(mode='json'), 'app', None)
