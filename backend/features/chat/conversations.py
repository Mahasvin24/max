from database.helpers import _connection, _get_time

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
    from features.chat import messages

    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        messages.migrate_metadata(conn)
        ensure_shared(conn)


def resolve():
    with _connection() as conn:
        return shared_id(conn)
