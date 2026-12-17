from typing import Any

from features.chat import chat_forms
from database.helpers import _connection

""" Table Schema """
def _create_messages_table(conn):
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER,
            role TEXT,
            content TEXT,
            created_at TEXT,
            source TEXT NOT NULL DEFAULT 'unknown',
            reply_to_id INTEGER,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        )   
    """)
    conn.execute('CREATE INDEX IF NOT EXISTS messages_conversation_id ON messages(conversation_id,id)')
    chat_forms.initialize(conn)


def migrate_metadata(conn):
    columns = {row['name'] for row in conn.execute('PRAGMA table_info(messages)')}
    if 'source' not in columns:
        conn.execute("ALTER TABLE messages ADD COLUMN source TEXT NOT NULL DEFAULT 'unknown'")
    if 'reply_to_id' not in columns:
        conn.execute("ALTER TABLE messages ADD COLUMN reply_to_id INTEGER")


""" CREATE """
def create(conversation_id: int, role: str, content: str, *, draft=None, form_id=None, source='app', reply_to_id=None) -> dict[str, Any]:
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if draft is not None:
            chat_forms.save_in_message(conn, conversation_id, draft)
        result = append(conn, conversation_id, role, content, source=source, reply_to_id=reply_to_id)
        if form_id is not None:
            chat_forms.attach(conn, result, form_id)
        return result


def append(conn, conversation_id, role, content, *, source, reply_to_id=None, now=None):
    from database import settings

    created_at = settings.stamp(now or settings.now_utc())
    identifier = conn.execute("""INSERT INTO messages(conversation_id,role,content,created_at,source,reply_to_id)
        VALUES(?,?,?,?,?,?)""", (conversation_id, role, content, created_at, source, reply_to_id)).lastrowid
    conn.execute('UPDATE conversations SET updated_at=? WHERE id=?', (created_at, conversation_id))
    return dict(conversation_id=conversation_id, id=identifier, role=role, content=content,
                created_at=created_at, source=source, reply_to_id=reply_to_id)


def page(conversation_id, *, before=None, after=None, limit=None, recent=False):
    comparison, cursor = ('>', after) if after is not None else ('<', before)
    cursor_filter = f' AND id {comparison} ?' if cursor is not None else ''
    parameters = [conversation_id]
    if cursor is not None:
        parameters.append(cursor)
    if recent:
        from datetime import timedelta
        from features.chat import memory
        from database import settings

        cursor_filter += ' AND julianday(created_at)>=julianday(?)'
        parameters.append(settings.stamp(settings.now_utc()-timedelta(hours=memory.RECENT_HOURS)))
    parameters.append(limit if limit is not None else -1)
    direction = 'ASC' if after is not None or limit is None else 'DESC'
    with _connection() as conn:
        rows = conn.execute(f"""SELECT * FROM messages WHERE conversation_id=?{cursor_filter}
            ORDER BY id {direction} LIMIT ?""", parameters)
        result = [dict(row) for row in rows]
        if direction == 'DESC':
            result.reverse()
        return attach_forms(conn, result)


def attach_forms(conn, messages):
    for message in messages:
        row = conn.execute('SELECT * FROM chat_forms WHERE message_id=? AND conversation_id=?',
                           (message['id'], message['conversation_id'])).fetchone()
        if row:
            message['form'] = chat_forms._form(row, conn)
    return messages


def history(conversation_id, through):
    """Fetch bounded recent context through the supplied user message."""
    from datetime import timedelta
    from features.chat import memory
    from database import settings

    now = settings.now_utc()
    with _connection() as conn:
        rows = conn.execute("""SELECT m.*,
            EXISTS(SELECT 1 FROM memory_suppressed_sources s WHERE s.message_id IN (m.id,m.reply_to_id)) AS suppressed
            FROM messages m WHERE conversation_id=? AND id<=?
            AND (id=? OR julianday(created_at) BETWEEN julianday(?) AND julianday(?)) ORDER BY id DESC""",
            (conversation_id, through, through,
             settings.stamp(now - timedelta(hours=memory.RECENT_HOURS)), settings.stamp(now)))
        return memory.budget_history(rows)

""" READ """
def list_for_conversation(conversation_id: int, *, before=None, limit=None, include_forms=False) -> list[dict[str, Any]]:
    with _connection() as conn:
        if limit is None:
            rows = conn.execute("SELECT * FROM messages WHERE conversation_id=? ORDER BY id", (conversation_id,))
            messages = [dict(row) for row in rows]
        else:
            rows = conn.execute("""SELECT * FROM messages WHERE conversation_id=? AND id<=?
                ORDER BY id DESC LIMIT ?""", (conversation_id, before, limit))
            messages = [dict(row) for row in rows][::-1]
        if include_forms:
            forms = {row['message_id']: chat_forms._form(row, conn) for row in conn.execute(
                'SELECT * FROM chat_forms WHERE conversation_id=? AND message_id IS NOT NULL', (conversation_id,))}
            for message in messages:
                if message['id'] in forms:
                    message['form'] = forms[message['id']]
        return messages


def wake_context(conversation_id, now):
    from datetime import timedelta
    from features.chat import memory
    from database import settings

    cutoff = settings.stamp(now - timedelta(hours=memory.RECENT_HOURS))
    with _connection() as conn:
        rows = conn.execute("""SELECT m.*,
            EXISTS(SELECT 1 FROM memory_suppressed_sources s WHERE s.message_id IN (m.id,m.reply_to_id)) AS suppressed
            FROM messages m WHERE conversation_id=? AND julianday(created_at)>=julianday(?)
            AND julianday(created_at)<=julianday(?) ORDER BY id DESC""",
            (conversation_id, cutoff, settings.stamp(now)))
        return memory.budget_history(rows)
