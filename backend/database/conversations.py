from typing import Any

from .helpers import _connection, _get_time

""" Table Schema """
def _create_conversations_table(conn):
    cursor = conn.cursor()
    cursor.execute("""
       CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            created_at TEXT,
            updated_at TEXT
        )            
    """)
    conn.execute("""CREATE TABLE IF NOT EXISTS shared_conversation (
        singleton INTEGER PRIMARY KEY CHECK(singleton=1),
        conversation_id INTEGER NOT NULL REFERENCES conversations(id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS conversation_aliases (
        id INTEGER PRIMARY KEY)""")


def shared_id(conn):
    row = conn.execute('SELECT conversation_id FROM shared_conversation WHERE singleton=1').fetchone()
    return row[0] if row else None


def ensure_shared(conn, now=None):
    if (identifier := shared_id(conn)) is not None:
        return identifier
    now = now or _get_time()
    identifier = conn.execute('INSERT INTO conversations(title,created_at,updated_at) VALUES(?,?,?)',
                              ('Max', now, now)).lastrowid
    conn.execute('INSERT INTO shared_conversation VALUES(1,?)', (identifier,))
    return identifier


def initialize_shared():
    """Merge the live surfaces while retaining primary keys and retired channel data."""
    from . import messages

    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if shared_id(conn) is not None:
            messages.migrate_metadata(conn)
            return
        tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        whatsapp = ('SELECT conversation_id FROM whatsapp_thread WHERE conversation_id IS NOT NULL'
                    if 'whatsapp_thread' in tables else 'SELECT NULL WHERE 0')
        conn.execute(f'INSERT INTO conversation_aliases SELECT id FROM conversations WHERE id NOT IN ({whatsapp})')
        old = 'SELECT id FROM conversation_aliases'
        drafts = conn.execute(f"""SELECT id,state FROM chat_forms
            WHERE conversation_id IN ({old}) AND state IN ('draft','submitting')
            ORDER BY (state='submitting') DESC,id DESC""").fetchall()
        if sum(form['state'] == 'submitting' for form in drafts) > 1:
            raise RuntimeError('Reconcile the submitting calendar forms before merging the Max timeline.')
        messages.migrate_metadata(conn)
        identifier = ensure_shared(conn)
        conn.executemany("UPDATE chat_forms SET state='discarded' WHERE id=?",
                         [(form['id'],) for form in drafts[1:]])
        conn.execute(f"""UPDATE messages SET source=CASE
            WHEN conversation_id=(SELECT conversation_id FROM telegram_thread WHERE id=1)
              OR id IN (SELECT message_id FROM outreach WHERE channel='telegram') THEN 'telegram'
            WHEN id IN (SELECT message_id FROM routine_decisions)
              OR conversation_id=(SELECT conversation_id FROM agent_clock WHERE id=1) THEN 'proactive'
            ELSE 'unknown' END
            WHERE source='unknown' AND conversation_id IN ({old})""")
        conn.execute(f"""WITH previous AS (
            SELECT id,role,source,LAG(id) OVER thread AS previous_id,LAG(role) OVER thread AS previous_role
            FROM messages WHERE conversation_id IN ({old})
            WINDOW thread AS (PARTITION BY conversation_id ORDER BY id)
        )
        UPDATE messages SET reply_to_id=previous.previous_id FROM previous
        WHERE messages.id=previous.id AND messages.reply_to_id IS NULL
          AND previous.role='assistant' AND previous.source!='proactive'
          AND previous.previous_role='user'
          AND NOT EXISTS (SELECT 1 FROM outreach WHERE message_id=messages.id AND kind!='reply')""")
        for table in ('messages', 'chat_forms', 'routine_decisions', 'agent_runs'):
            conn.execute(f'UPDATE {table} SET conversation_id=? WHERE conversation_id IN ({old})', (identifier,))
        conn.execute('UPDATE agent_clock SET conversation_id=? WHERE id=1', (identifier,))
        conn.execute('UPDATE telegram_thread SET conversation_id=? WHERE id=1', (identifier,))
        conn.execute("""UPDATE conversations SET
            created_at=COALESCE((SELECT created_at FROM messages WHERE conversation_id=? ORDER BY id LIMIT 1),created_at),
            updated_at=COALESCE((SELECT created_at FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT 1),updated_at)
            WHERE id=?""", (identifier, identifier, identifier))


def resolve(identifier=None):
    with _connection() as conn:
        current = shared_id(conn)
        if identifier in (None, -1, current):
            return current
        if conn.execute('SELECT 1 FROM conversation_aliases WHERE id=?', (identifier,)).fetchone():
            return current
    return None


def shared_listing():
    with _connection() as conn:
        return [dict(row) for row in conn.execute("""SELECT id AS conversation_id,title,created_at,updated_at
            FROM conversations WHERE id=(SELECT conversation_id FROM shared_conversation)""")]

""" CREATE """
def create(title: str) -> dict[str, Any]:
    with _connection() as conn:
        cursor = conn.cursor()
        time = _get_time()
        cursor.execute(
            "INSERT INTO conversations (title, created_at, updated_at) VALUES (?, ?, ?)",
            (title, time, time) # isoformat converts to string from datetime obj
        )
        conversation_id = cursor.lastrowid
        return {
            "conversation_id": conversation_id,
            "title": title,
            "created_at": time,
            "updated_at": time
        }

""" READ """
def list_all() -> list[dict[str, Any]]:
    with _connection() as conn:
        cursor = conn.cursor()
        tables = [row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE name IN ('whatsapp_thread','telegram_thread')")]
        private = ' AND '.join(f'id NOT IN (SELECT conversation_id FROM {table} WHERE conversation_id IS NOT NULL)'
                               for table in tables)
        cursor.execute(
            f"""
            SELECT id, title, created_at, updated_at 
            FROM conversations 
            {("WHERE " + private) if private else ""}
            ORDER BY updated_at DESC
            """
        )
        rows = cursor.fetchall()
        return [{
            "conversation_id": row["id"],
            "title": row["title"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        } for row in rows]

""" DELETE """
def delete(conversation_id: int):
    with _connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,)
        )
