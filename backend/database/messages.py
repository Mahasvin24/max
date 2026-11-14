from typing import Any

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

""" CREATE """
def create(conversation_id: int, role: str, content: str) -> dict[str, Any]:
    with _connection() as conn:
        cursor = conn.cursor()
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
        return {
            "conversation_id": conversation_id,
            "id": id,
            "role": role,
            "content": content,
            "created_at": time
        }

""" READ """
def list_for_conversation(conversation_id: int, *, before=None, limit=None) -> list[dict[str, Any]]:
    with _connection() as conn:
        if limit is None:
            rows = conn.execute("SELECT * FROM messages WHERE conversation_id=? ORDER BY id", (conversation_id,))
            return [dict(row) for row in rows]
        rows = conn.execute("""SELECT * FROM messages WHERE conversation_id=? AND id<=?
            ORDER BY id DESC LIMIT ?""", (conversation_id, before, limit))
        return [dict(row) for row in rows][::-1]
