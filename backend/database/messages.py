from typing import Any

from . import chat_forms
from .helpers import _connection, _get_time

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
            FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        )   
    """)
    conn.execute('CREATE INDEX IF NOT EXISTS messages_conversation_id ON messages(conversation_id,id)')
    chat_forms.initialize(conn)

""" CREATE """
def create(conversation_id: int, role: str, content: str, *, draft=None, form_id=None) -> dict[str, Any]:
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute('BEGIN IMMEDIATE')
        if draft is not None:
            chat_forms.save_in_message(conn, conversation_id, draft)
        time = _get_time()
        cursor.execute(
            "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (conversation_id, role, content, time)
        )
        cursor.execute(
            """
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
            """,
            (time, conversation_id)
        )
        id = cursor.lastrowid
        result = {
            "conversation_id": conversation_id,
            "id": id,
            "role": role,
            "content": content,
            "created_at": time
        }
        if form_id is not None:
            chat_forms.attach(conn, result, form_id)
        return result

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
