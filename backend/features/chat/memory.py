"""User-backed memory and the model's bounded view of the shared chat."""
import re
from datetime import timedelta

from database import settings
from database.helpers import _connection

RECENT_HOURS = 24
HISTORY_BYTES = 96 * 1024
SUPPRESSED_TEXT = '[Earlier evidence was corrected or forgotten.]'


def initialize():
    with _connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS saved_memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT NOT NULL, fact TEXT NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('short_term','long_term')),
                expires_at TEXT, source_message_id INTEGER REFERENCES messages(id) ON DELETE SET NULL,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                UNIQUE(kind,topic));
            CREATE TABLE IF NOT EXISTS memory_suppressed_sources (message_id INTEGER PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS memory_forgotten_topics (
                kind TEXT NOT NULL, topic TEXT NOT NULL, PRIMARY KEY(kind,topic));
            CREATE TABLE IF NOT EXISTS chat_checkpoints (
                first_id INTEGER PRIMARY KEY, last_id INTEGER NOT NULL, summary TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS chat_compaction (
                id INTEGER PRIMARY KEY CHECK(id=1), through_id INTEGER NOT NULL, next_at TEXT NOT NULL);
        """)
        conn.execute("INSERT OR IGNORE INTO chat_compaction VALUES(1,0,?)",
                     (settings.stamp(settings.now_utc()),))


def active(conn, now):
    return [dict(row) for row in conn.execute("""SELECT * FROM saved_memories
        WHERE expires_at IS NULL OR expires_at>?
        ORDER BY updated_at DESC,id DESC""", (now,))]


def list_memories():
    with _connection() as conn:
        return active(conn, settings.stamp(settings.now_utc()))


def source_allowed(conn, source, *, recent=False):
    cutoff = settings.stamp(settings.now_utc() - timedelta(hours=RECENT_HOURS)) if recent else None
    return conn.execute("""SELECT 1 FROM messages m JOIN shared_conversation timeline
        ON m.conversation_id=timeline.conversation_id WHERE m.id=? AND m.role='user'
        AND (? IS NULL OR julianday(m.created_at)>=julianday(?))
        AND NOT EXISTS (SELECT 1 FROM memory_suppressed_sources s WHERE s.message_id=m.id)""",
        (source, cutoff, cutoff)).fetchone() is not None


def suppress(conn, source):
    if source:
        conn.execute('INSERT OR IGNORE INTO memory_suppressed_sources VALUES(?)', (source,))
        conn.execute('DELETE FROM chat_checkpoints WHERE first_id<=? AND last_id>=?', (source, source))


def save(values, memory_id=None, now=None, source_message_id=None):
    now = now or settings.now_utc()
    at = settings.stamp(now)
    kind, topic = values['kind'], values['topic'].strip().casefold()
    expiry = values.get('expires_at')
    if kind == 'short_term':
        expiry = settings.stamp(expiry) if expiry else settings.midnight(now)
        if expiry <= at:
            raise ValueError('Short-term memory needs a future expiration')
    elif expiry:
        raise ValueError('Only short-term memories have an expiration')
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if not source_allowed(conn, source_message_id, recent=True):
            raise ValueError('Save memory from a recent user message in the shared timeline')
        old = (conn.execute('SELECT * FROM saved_memories WHERE id=?', (memory_id,)).fetchone()
               if memory_id else conn.execute('SELECT * FROM saved_memories WHERE kind=? AND topic=?', (kind, topic)).fetchone())
        if memory_id and old is None:
            raise ValueError('Memory not found')
        conn.execute('DELETE FROM memory_forgotten_topics WHERE kind=? AND topic=?', (kind, topic))
        fact = values['fact']
        if old:
            if old['fact'] != fact and old['source_message_id'] != source_message_id:
                suppress(conn, old['source_message_id'])
            conn.execute("""UPDATE saved_memories SET topic=?,fact=?,kind=?,expires_at=?,source_message_id=?,
                updated_at=? WHERE id=?""", (topic, fact, kind, expiry, source_message_id, at, old['id']))
            return {'id': old['id']}
        identifier = conn.execute("""INSERT INTO saved_memories(topic,fact,kind,expires_at,source_message_id,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?)""", (topic, fact, kind, expiry, source_message_id, at, at)).lastrowid
        return {'id': identifier}


def forget(memory_id):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        old = conn.execute('SELECT * FROM saved_memories WHERE id=?', (memory_id,)).fetchone()
        if old:
            suppress(conn, old['source_message_id'])
            conn.execute('INSERT OR IGNORE INTO memory_forgotten_topics VALUES(?,?)', (old['kind'], old['topic']))
            conn.execute('DELETE FROM saved_memories WHERE id=?', (memory_id,))
    return {'status': 'ok'}


def store_consolidated(conn, topic, fact, source_message_id, now):
    topic = topic.strip().casefold()
    if not topic or not source_allowed(conn, source_message_id):
        return
    if conn.execute("SELECT 1 FROM memory_forgotten_topics WHERE kind='long_term' AND topic=?", (topic,)).fetchone():
        return
    at = settings.stamp(now)
    conn.execute("""INSERT OR IGNORE INTO saved_memories(topic,fact,kind,source_message_id,created_at,updated_at)
        VALUES(?,?,'long_term',?,?,?)""", (topic, fact, source_message_id, at, at))


def checkpoint_context():
    with _connection() as conn:
        return [r[0] for r in conn.execute(
            "SELECT summary FROM chat_checkpoints WHERE summary!='' ORDER BY last_id DESC LIMIT 4")][::-1]


def model_content(message):
    content = SUPPRESSED_TEXT if message.get('suppressed') else message['content']
    if timestamp := message.get('created_at'):
        return f"[{timestamp} · {message.get('source', 'unknown')}]\n{content}"
    return content


def budget_history(newest_first):
    history, remaining = [], HISTORY_BYTES
    for row in newest_first:
        message = dict(row)
        remaining -= len(model_content(message).encode('utf-8'))
        if remaining < 0 and history:
            break
        history.append(message)
    return history[::-1]


def prepare_history(messages):
    ids = {identifier for msg in messages for key in ('id', 'reply_to_id')
           if (identifier := msg.get(key)) is not None}
    if not ids:
        return messages
    with _connection() as conn:
        slots = ','.join('?' for _ in ids)
        suppressed = {r[0] for r in conn.execute(
            f'SELECT message_id FROM memory_suppressed_sources WHERE message_id IN ({slots})', tuple(ids))}
    return [dict(m, content=SUPPRESSED_TEXT)
            if m.get('id') in suppressed or m.get('reply_to_id') in suppressed else m for m in messages]


def for_agent(query=''):
    words = set(re.findall(r'\w+', query.casefold()))
    def score(row):
        return len(words.intersection(re.findall(r'\w+', (row['fact'] + ' ' + row['topic']).casefold())))

    facts = list_memories()
    if words:
        facts = sorted((row for row in facts if score(row)), key=score, reverse=True)
    return {'memory': [{key: r[key] for key in ('id', 'kind', 'fact', 'topic', 'expires_at')}
                       for r in facts[:8]]}


def communication_preferences():
    return [row['fact'][:240] for row in list_memories()
            if row['kind'] == 'long_term' and row['topic'].startswith('communication:')][:4]


def search_transcript(query):
    cutoff = settings.stamp(settings.now_utc() - timedelta(hours=RECENT_HOURS))
    with _connection() as conn:
        rows = conn.execute("""SELECT m.id,m.created_at,m.source,m.role,substr(m.content,1,800) AS content
            FROM messages m JOIN shared_conversation timeline ON m.conversation_id=timeline.conversation_id
            WHERE instr(lower(m.content),lower(?))>0 AND julianday(m.created_at)>=julianday(?)
            AND NOT EXISTS (SELECT 1 FROM memory_suppressed_sources s WHERE s.message_id IN (m.id,m.reply_to_id))
            ORDER BY m.id DESC LIMIT 12""", (query, cutoff))
        return {'items': [dict(row) for row in rows]}
