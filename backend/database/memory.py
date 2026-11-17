"""Dated, source-backed memory. Forgotten rows are tombstones, never retrieval input."""
import json
import re
from datetime import datetime, timedelta
from .helpers import _connection


def initialize(c):
    columns = {r['name'] for r in c.execute('PRAGMA table_info(routine_memory)')}
    additions = {
        'kind': "TEXT NOT NULL DEFAULT 'short_term'", 'valid_from': 'TEXT',
        'updated_at': 'TEXT', 'source_message_id': 'INTEGER',
        'provenance': "TEXT NOT NULL DEFAULT 'user'", 'topic': 'TEXT',
        'state': "TEXT NOT NULL DEFAULT 'active'",
    }
    for name, definition in additions.items():
        if name not in columns:
            c.execute(f'ALTER TABLE routine_memory ADD COLUMN {name} {definition}')
    c.execute("UPDATE routine_memory SET kind='long_term' WHERE expires_at IS NULL AND updated_at IS NULL")
    c.execute('UPDATE routine_memory SET updated_at=created_at WHERE updated_at IS NULL')
    c.execute('''CREATE TABLE IF NOT EXISTS memory_revisions (
        id INTEGER PRIMARY KEY, memory_id INTEGER NOT NULL, changed_at TEXT NOT NULL,
        operation TEXT NOT NULL, previous_value TEXT NOT NULL)''')
    c.execute('CREATE TABLE IF NOT EXISTS memory_suppressed_sources (message_id INTEGER PRIMARY KEY)')
    c.execute('''CREATE TABLE IF NOT EXISTS memory_episodes (
        message_id INTEGER PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE,
        day TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL)''')


def shared_evidence(reference):
    """SQL predicate for source-backed facts, including pre-transcript facts."""
    return f"""NOT EXISTS (SELECT 1 FROM messages evidence CROSS JOIN shared_conversation timeline
        WHERE evidence.id={reference} AND evidence.conversation_id!=timeline.conversation_id)"""


def active(c, now):
    return [dict(r) for r in c.execute(f'''SELECT * FROM routine_memory WHERE state='active'
        AND (valid_from IS NULL OR valid_from<=?) AND (expires_at IS NULL OR expires_at>?)
        AND {shared_evidence('routine_memory.source_message_id')}
        ORDER BY updated_at DESC,id DESC''', (now,now))]


def paused(c, now):
    return any(r['pause_ordinary'] for r in active(c,now))


def save(values, memory_id=None, now=None, source_message_id=None):
    from . import routines as db
    now = now or db.now_utc()
    at = db.stamp(now)
    expiry = values.get('expires_at')
    start = values.get('valid_from')
    if expiry and datetime.fromisoformat(expiry) <= now:
        raise ValueError('Memory expiration must be in the future')
    if start and expiry and start >= expiry:
        raise ValueError('Expiration must follow the effective date')
    kind = values.get('kind') or ('short_term' if expiry else 'long_term')
    if kind == 'short_term' and not expiry:
        expiry = db.midnight(now)
    if values.get('pause_ordinary') and not expiry:
        expiry = db.midnight(now)
    topic = (values.get('topic') or '').strip().lower() or None
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        if source_message_id is not None and not c.execute("SELECT 1 FROM messages WHERE id=? AND role='user'",(source_message_id,)).fetchone():
            raise ValueError('Memory source must be an actual user message')
        if source_message_id and c.execute('SELECT 1 FROM memory_suppressed_sources WHERE message_id=?',(source_message_id,)).fetchone():
            raise ValueError('This historical source was corrected or forgotten; use new user evidence')
        # A stable topic gives temporary exceptions and later corrections one identity.
        if memory_id is None:
            previous = c.execute("SELECT * FROM routine_memory WHERE state='active' AND fact=?",(values['fact'],)).fetchone()
            if previous is None and topic:
                previous = c.execute("SELECT * FROM routine_memory WHERE state='active' AND topic=? AND kind=? AND COALESCE(expires_at,'')=?",(topic,kind,expiry or '')).fetchone()
            memory_id = previous['id'] if previous else None
        old = c.execute('SELECT * FROM routine_memory WHERE id=?',(memory_id,)).fetchone() if memory_id else None
        if memory_id and (not old or old['state'] != 'active'):
            raise ValueError('Memory not found or already forgotten; do not resurrect it from history')
        args = (values['fact'],expiry,int(values.get('pause_ordinary',False)),kind,start,at,source_message_id,topic)
        if old:
            fields = ('fact', 'expires_at', 'pause_ordinary', 'kind', 'valid_from')
            if all(old[field] == value for field, value in zip(fields, args)) and old['topic'] == topic:
                return {'id': memory_id}
            if old['source_message_id'] and old['source_message_id'] != source_message_id:
                c.execute('INSERT OR IGNORE INTO memory_suppressed_sources VALUES(?)',(old['source_message_id'],))
                c.execute('DELETE FROM memory_episodes WHERE message_id=?',(old['source_message_id'],))
            c.execute('INSERT INTO memory_revisions(memory_id,changed_at,operation,previous_value) VALUES(?,?,?,?)',
                      (memory_id,at,'correct',json.dumps(dict(old))))
            c.execute('''UPDATE routine_memory SET fact=?,expires_at=?,pause_ordinary=?,kind=?,valid_from=?,
                updated_at=?,source_message_id=?,topic=? WHERE id=?''',(*args,memory_id))
        else:
            memory_id = c.execute('''INSERT INTO routine_memory
                (fact,expires_at,pause_ordinary,kind,valid_from,updated_at,source_message_id,topic,created_at)
                VALUES(?,?,?,?,?,?,?,?,?)''',(*args,at)).lastrowid
    return {'id':memory_id}


def forget(memory_id, now=None):
    from . import routines as db
    at = db.stamp(now or db.now_utc())
    with _connection() as c:
        old = c.execute('SELECT * FROM routine_memory WHERE id=?',(memory_id,)).fetchone()
        if old:
            # Do not preserve forgotten prose in revisions or derived episodes.
            sources = [old['source_message_id']] + [json.loads(r['previous_value']).get('source_message_id') for r in c.execute('SELECT previous_value FROM memory_revisions WHERE memory_id=?',(memory_id,))]
            c.executemany('INSERT OR IGNORE INTO memory_suppressed_sources VALUES(?)',[(source,) for source in sources if source])
            c.executemany('DELETE FROM memory_episodes WHERE message_id=?',[(source,) for source in sources if source])
            c.execute('DELETE FROM memory_revisions WHERE memory_id=?',(memory_id,))
            c.execute("UPDATE routine_memory SET fact='',pause_ordinary=0,state='forgotten',updated_at=? WHERE id=?",(at,memory_id))
    return {'status':'ok'}


def record_episode(user_message_id):
    """Only original user evidence enters episodic recall, never proactive narration."""
    from . import routines as db
    from zoneinfo import ZoneInfo
    with _connection() as c:
        row = c.execute("SELECT * FROM messages WHERE id=? AND role='user'",(user_message_id,)).fetchone()
        if row and not c.execute('SELECT 1 FROM memory_suppressed_sources WHERE message_id=?',(user_message_id,)).fetchone():
            day = db.now_utc().astimezone(ZoneInfo(db.settings()['timezone'])).date().isoformat()
            c.execute('INSERT OR IGNORE INTO memory_episodes VALUES(?,?,?,?)',
                      (row['id'],day,row['content'][:2000],db.stamp(db.now_utc())))


def recall(query='', include_episodes=False, now=None):
    from . import routines as db
    at = db.stamp(now or db.now_utc())
    terms = re.findall(r'\w+',query.lower())[:12]
    with _connection() as c:
        facts = active(c,at)
        if terms:
            facts = sorted(facts,key=lambda r:sum(t in r['fact'].lower() for t in terms),reverse=True)
        episodes = []
        if include_episodes and terms:
            # Forgotten/corrected source material is not a candidate for re-extraction.
            rows = c.execute('''SELECT e.* FROM memory_episodes e JOIN messages source ON source.id=e.message_id
                WHERE source.conversation_id=COALESCE((SELECT conversation_id FROM shared_conversation),source.conversation_id)
                AND NOT EXISTS (SELECT 1 FROM memory_suppressed_sources WHERE message_id=e.message_id)
                AND NOT EXISTS (
                SELECT 1 FROM routine_memory m WHERE m.source_message_id=e.message_id
                AND (m.state!='active' OR m.updated_at!=m.created_at)) ORDER BY e.message_id DESC LIMIT 200''').fetchall()
            episodes = [dict(r) for r in rows if any(t in r['content'].lower() for t in terms)][:8]
    return {'memory':facts[:24], 'episodes':episodes,
            'instruction':'User evidence only. Episodes are historical, not necessarily current. Temporary context overrides the baseline only during its effective dates; never re-save recalled or forgotten facts.'}


RECENT_HOURS = 48
HISTORY_BYTES = 24 * 1024
SUPPRESSED_TEXT = '[Earlier user evidence was corrected or forgotten. Use current memory and new statements.]'


def model_content(message):
    content = SUPPRESSED_TEXT if message.get('suppressed') else message['content']
    if timestamp := message.get('created_at'):
        return f"[{timestamp} · {message.get('source', 'unknown')}]\n{content}"
    return content


def budget_history(newest_first):
    history = []
    remaining = HISTORY_BYTES
    for row in newest_first:
        message = dict(row)
        if history:
            size = len(model_content(message).encode('utf-8'))
            if size > remaining:
                break
            remaining -= size
        history.append(message)
    return history[::-1]


def prepare_history(messages):
    """Keep the visible transcript intact, but don't feed retracted evidence back to the agent."""
    ids = {identifier for message in messages
           for key in ('id', 'reply_to_id') if (identifier := message.get(key)) is not None}
    if not ids:
        return messages
    with _connection() as c:
        placeholders = ','.join('?' for _ in ids)
        suppressed = {r['message_id'] for r in c.execute(
            f'SELECT message_id FROM memory_suppressed_sources WHERE message_id IN ({placeholders})', tuple(ids))}
    return [dict(m,content=SUPPRESSED_TEXT)
            if m.get('id') in suppressed or m.get('reply_to_id') in suppressed else m for m in messages]


def communication_preferences(now=None):
    """Load a small set of explicit, source-backed preferences for each chat."""
    from . import routines as db
    at = db.stamp(now or db.now_utc())
    with _connection() as c:
        return [dict(row) for row in c.execute(f'''SELECT m.id, m.topic, substr(m.fact,1,240) AS fact
            FROM routine_memory m WHERE m.state='active' AND m.kind='long_term'
            AND m.topic GLOB 'communication:?*' AND m.source_message_id IS NOT NULL
            AND (m.valid_from IS NULL OR m.valid_from<=?) AND (m.expires_at IS NULL OR m.expires_at>?)
            AND NOT EXISTS (SELECT 1 FROM memory_suppressed_sources s WHERE s.message_id=m.source_message_id)
            AND {shared_evidence('m.source_message_id')}
            ORDER BY m.updated_at DESC,m.id DESC LIMIT 4''', (at, at))]


def for_agent(query='', include_episodes=False):
    """Compact relevant recall. Storage and inspection retain full records."""
    raw = recall(query, include_episodes)
    terms = {word for word in re.findall(r'\w+', query.lower()) if len(word) > 2}
    def relevance(row):
        words = re.findall(r'\w+', (row['fact'] + ' ' + (row['topic'] or '')).lower())
        return len(terms.intersection(words))

    facts = raw['memory']
    if terms:
        facts = sorted((row for row in facts if relevance(row)), key=relevance, reverse=True)
    episodes = [row for row in raw['episodes']
                if terms.intersection(re.findall(r'\w+', row['content'].lower()))]
    return {
        'memory': [{key: row[key] for key in ('id', 'kind', 'fact', 'expires_at', 'pause_ordinary')
                    if row[key]} for row in facts[:6]],
        'episodes': [{'message_id': row['message_id'], 'day': row['day'], 'content': row['content'][:350]}
                     for row in episodes[:3]],
    }


def search_transcript(query, *, recent=False):
    from . import routines

    query = query.strip()
    if not 1 <= len(query) <= 200:
        raise ValueError('Search requires 1–200 characters')
    since = routines.stamp(routines.now_utc() - timedelta(hours=RECENT_HOURS)) if recent else None
    with _connection() as conn:
        rows = conn.execute("""SELECT m.id,m.conversation_id,m.created_at,m.source,substr(m.content,max(1,instr(lower(m.content),lower(?))-160),800) AS content
            FROM messages m WHERE m.role='user' AND instr(lower(m.content),lower(?))>0
            AND m.conversation_id=(SELECT conversation_id FROM shared_conversation)
            AND (? IS NULL OR julianday(m.created_at)>=julianday(?))
            AND NOT EXISTS (SELECT 1 FROM memory_suppressed_sources s WHERE s.message_id=m.id)
            ORDER BY m.id DESC LIMIT 12""", (query, query, since, since)).fetchall()
    return {'items': [dict(row) for row in rows]}


def save_consolidated(topic, fact, source_message_id, now):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        store_consolidated(conn, topic, fact, source_message_id, now)


def store_consolidated(conn, topic, fact, source_message_id, now):
    """An older source can add a new topic but cannot replace present understanding."""
    from . import routines

    topic = topic.strip().lower()
    at = routines.stamp(now)
    if not topic or not fact.strip() or not conn.execute(f"""SELECT 1 FROM messages WHERE id=? AND role='user'
        AND {shared_evidence('messages.id')}""", (source_message_id,)).fetchone():
        return
    if conn.execute('SELECT 1 FROM memory_suppressed_sources WHERE message_id=?', (source_message_id,)).fetchone():
        return
    if conn.execute(f"""SELECT 1 FROM routine_memory WHERE (topic=? OR fact=?)
        AND {shared_evidence('routine_memory.source_message_id')}""", (topic, fact)).fetchone():
        return
    conn.execute("""INSERT INTO routine_memory(fact,pause_ordinary,kind,updated_at,source_message_id,topic,created_at)
        VALUES(?,0,'long_term',?,?,?,?)""", (fact, at, source_message_id, topic, at))
