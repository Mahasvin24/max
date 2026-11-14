"""Shared wake checkpoints, commitments, and atomic chat/notification publication."""
import json
import os
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from .helpers import _connection


def initialize(c):
    c.executescript('''
        CREATE TABLE IF NOT EXISTS agent_clock (
            id INTEGER PRIMARY KEY CHECK(id=1), next_check_at TEXT NOT NULL,
            lease_until TEXT, conversation_id INTEGER);
        CREATE TABLE IF NOT EXISTS agent_commitments (
            id INTEGER PRIMARY KEY, purpose TEXT NOT NULL, due_at TEXT NOT NULL,
            expires_at TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending',
            source_message_id INTEGER, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS agent_runs (
            id TEXT PRIMARY KEY, created_at TEXT NOT NULL, reasons TEXT NOT NULL,
            action TEXT NOT NULL, reason TEXT NOT NULL, next_check_at TEXT NOT NULL,
            message_id INTEGER, conversation_id INTEGER);
    ''')
    columns = {r['name'] for r in c.execute('PRAGMA table_info(routine_decisions)')}
    for name in ('message_id','conversation_id'):
        if name not in columns:
            c.execute(f'ALTER TABLE routine_decisions ADD COLUMN {name} INTEGER')
    columns = {r['name'] for r in c.execute('PRAGMA table_info(agent_commitments)')}
    for column, definition in (
        ('mode', "TEXT NOT NULL DEFAULT 'check'"),
        ('event_id', 'TEXT'),
        ('offset_minutes', 'INTEGER'),
    ):
        if column not in columns:
            c.execute(f'ALTER TABLE agent_commitments ADD COLUMN {column} {definition}')
    from . import routines as db
    clock_columns = {r['name'] for r in c.execute('PRAGMA table_info(agent_clock)')}
    if 'last_interaction_at' not in clock_columns:
        c.execute('ALTER TABLE agent_clock ADD COLUMN last_interaction_at TEXT')
    c.execute('INSERT OR IGNORE INTO agent_clock(id,next_check_at) VALUES(1,?)',
              (db.stamp(db.now_utc()+timedelta(minutes=30)),))


def routed_delivery():
    return bool(os.getenv('MAX_API_TOKEN') or os.getenv('MAX_BRIDGE_TOKEN'))


def allowed(c, now):
    cfg = dict(c.execute('SELECT * FROM routine_settings').fetchone())
    clock = now.astimezone(ZoneInfo(cfg['timezone'])).strftime('%H:%M')
    return cfg['quiet_end'] <= clock < cfg['cutoff']


def commitments(now=None):
    from . import routines as db
    at = db.stamp(now or db.now_utc())
    with _connection() as c:
        c.execute("UPDATE agent_commitments SET state='expired' WHERE mode='check' AND state='pending' AND expires_at<=?",(at,))
        return [dict(r) for r in c.execute("SELECT * FROM agent_commitments WHERE mode='check' AND state='pending' ORDER BY due_at LIMIT 30")]


def save_commitment(purpose, due_at, expires_at, commitment_id=None, source_message_id=None, *, mode='check'):
    from . import routines as db
    now = db.now_utc()
    due, expires = map(datetime.fromisoformat, (due_at, expires_at))
    if due <= now or expires <= due:
        raise ValueError('Follow-up must be in the future and expire after its due time')
    due_at, expires_at = db.stamp(due), db.stamp(expires)
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        if commitment_id is not None:
            if not c.execute("UPDATE agent_commitments SET purpose=?,due_at=?,expires_at=? WHERE id=? AND mode='check' AND state='pending'",
                             (purpose,due_at,expires_at,commitment_id)).rowcount:
                raise ValueError('Pending follow-up not found')
        else:
            existing = c.execute("SELECT id FROM agent_commitments WHERE purpose=? AND due_at=? AND mode=? AND state='pending'",
                                 (purpose,due_at,mode)).fetchone()
            commitment_id = existing['id'] if existing else c.execute('''INSERT INTO agent_commitments
                (purpose,due_at,expires_at,source_message_id,created_at,mode) VALUES(?,?,?,?,?,?)''',
                (purpose,due_at,expires_at,source_message_id,db.stamp(now),mode)).lastrowid
    return {'id':commitment_id}


def cancel_commitment(commitment_id):
    with _connection() as c:
        c.execute("UPDATE agent_commitments SET state='cancelled' WHERE id=? AND mode='check' AND state='pending'",(commitment_id,))
    return {'status':'ok'}


def claim(now=None):
    from . import routines as db
    now = now or db.now_utc()
    at = db.stamp(now)
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        row = c.execute('SELECT * FROM agent_clock WHERE id=1').fetchone()
        if (row['lease_until'] and row['lease_until'] > at) or (not routed_delivery() and not allowed(c, now)):
            return None
        c.execute("UPDATE agent_commitments SET state='expired' WHERE mode!='reminder' AND state='pending' AND expires_at<=?",(at,))
        due = [dict(r) for r in c.execute("""SELECT * FROM agent_commitments
            WHERE mode!='reminder' AND state='pending' AND due_at<=? ORDER BY due_at,id LIMIT 6""", (at,))]
        heartbeat = row['next_check_at'] <= at
        if heartbeat and row['last_interaction_at'] and row['last_interaction_at'] > db.stamp(now-timedelta(minutes=10)):
            heartbeat = False
        # Also acquire a lease when only routine deadlines might be due.
        c.execute('UPDATE agent_clock SET lease_until=? WHERE id=1',(db.stamp(now+timedelta(minutes=10)),))
        return {'heartbeat':heartbeat,'commitments':due}


def release(now=None, checked=False):
    from . import routines as db
    now = now or db.now_utc()
    with _connection() as c:
        if checked:
            # Rebase on recovery: never replay old heartbeat ticks.
            c.execute('UPDATE agent_clock SET lease_until=NULL,next_check_at=CASE WHEN next_check_at<=? THEN ? ELSE next_check_at END WHERE id=1',
                      (db.stamp(now),db.stamp(now+timedelta(minutes=30))))
        else:
            c.execute('UPDATE agent_clock SET lease_until=NULL WHERE id=1')


def recent(c, now):
    from . import routines as db
    return c.execute("SELECT 1 FROM routine_decisions WHERE action='notify' AND created_at>? LIMIT 1",
                     (db.stamp(now-timedelta(minutes=20)),)).fetchone() is not None


def publish_decision(c, identifier, now, *, route=True):
    """Must run inside the decision transaction: one durable message before its outbox item."""
    from . import routines as db
    row = c.execute('SELECT * FROM routine_decisions WHERE id=?',(identifier,)).fetchone()
    if not row or row['action'] != 'notify' or row['message_id']:
        return
    # Keep legacy app-only installs working until the trial is configured.
    if (route and routed_delivery()
            and c.execute("SELECT 1 FROM sqlite_master WHERE name='outreach'").fetchone()):
        stamp = db.stamp(now)
        c.execute("""INSERT OR IGNORE INTO outreach(key,kind,reference,ready_at,expires_at,text)
            VALUES(?,'routine',?,?,?,?)""", ('routine:' + identifier, identifier, stamp,
                db.stamp(now + timedelta(hours=2)), row['message']))
        c.execute("UPDATE routine_decisions SET delivery_state='held' WHERE id=?", (identifier,))
        return
    state = c.execute('SELECT conversation_id FROM agent_clock WHERE id=1').fetchone()
    conversation_id = state['conversation_id']
    if not conversation_id or not c.execute('SELECT 1 FROM conversations WHERE id=?',(conversation_id,)).fetchone():
        conversation_id = c.execute('INSERT INTO conversations(title,created_at,updated_at) VALUES(?,?,?)',
                                    ('Max check-ins',db.stamp(now),db.stamp(now))).lastrowid
        c.execute('UPDATE agent_clock SET conversation_id=? WHERE id=1',(conversation_id,))
    message_id = c.execute('INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)',
                           (conversation_id,'assistant',row['message'],db.stamp(now))).lastrowid
    c.execute('UPDATE conversations SET updated_at=? WHERE id=?',(db.stamp(now),conversation_id))
    c.execute('UPDATE routine_decisions SET message_id=?,conversation_id=? WHERE id=?',
              (message_id,conversation_id,identifier))


def complete(run_id, reasons, action, reason, message='', minutes=30, now=None, decision_id=None, addressed_follow_up_ids=None):
    """Generic heartbeat/follow-up decisions. Structured routines use their own eligibility guards."""
    from . import routines as db, memory
    now = now or db.now_utc()
    at = db.stamp(now)
    next_at = db.stamp(now+timedelta(minutes=max(1,min(180,minutes))))
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        if c.execute('SELECT 1 FROM agent_runs WHERE id=?',(run_id,)).fetchone():
            return {'status':'suppressed'}
        pending_ids = {r['id'] for r in c.execute("SELECT id FROM agent_commitments WHERE mode!='reminder' AND state='pending' AND due_at<=? AND expires_at>?",(at,at))}
        requested_ids = {item['id'] for item in reasons.get('commitments',[])}
        if decision_id is None and requested_ids and not (pending_ids & requested_ids) and not reasons.get('heartbeat'):
            action = 'wait'
        if action == 'notify' and decision_id is None and (not allowed(c,now) or recent(c,now) or memory.paused(c,at)):
            action = 'wait'
        if action == 'notify' and decision_id is None:
            if not message.strip():
                raise ValueError('A notification requires a message')
            c.execute('''INSERT INTO routine_decisions
                (id,group_id,occurrence_ids,created_at,action,message,reason,model,next_check_at,delivery_state,kind)
                VALUES(?,0,'[]',?,'notify',?,?, 'agent',?,'pending','checkin')''',
                (run_id,at,message,reason,next_at))
            publish_decision(c,run_id,now)
        if reasons.get('heartbeat'):
            c.execute('UPDATE agent_clock SET next_check_at=? WHERE id=1', (next_at,))
        for item in reasons.get('commitments',[]):
            if action == 'notify' and item['id'] in pending_ids and item['id'] in (addressed_follow_up_ids or []):
                c.execute("UPDATE agent_commitments SET state='addressed' WHERE id=? AND state='pending' AND expires_at>?",(item['id'],at))
            elif action == 'wait':
                c.execute("""UPDATE agent_commitments SET due_at=?
                    WHERE id=? AND state='pending' AND due_at=?""", (next_at,item['id'],item['due_at']))
        notice = c.execute('SELECT message_id,conversation_id FROM routine_decisions WHERE id=?',(decision_id or run_id,)).fetchone()
        c.execute('INSERT INTO agent_runs VALUES(?,?,?,?,?,?,?,?)',
                  (run_id,at,json.dumps(reasons),action,reason,next_at,notice['message_id'] if notice else None,notice['conversation_id'] if notice else None))
    return {'status':'ok','action':action,'id':run_id}


def history():
    with _connection() as c:
        return [dict(r) for r in c.execute('SELECT * FROM agent_runs ORDER BY created_at DESC LIMIT 30')]


def note_interaction():
    from . import routines as db
    with _connection() as c:
        c.execute('UPDATE agent_clock SET last_interaction_at=? WHERE id=1',(db.stamp(db.now_utc()),))


def notice_relevant(conn, identifier, now):
    from . import memory, night, routines
    row = conn.execute('SELECT * FROM routine_decisions WHERE id=?', (identifier,)).fetchone()
    if row is None or row['delivery_state'] == 'cancelled':
        return False
    if row['kind'] == 'wind_down':
        return night.notice(conn, row, now) is not None
    paused = memory.paused(conn, routines.stamp(now))
    if row['kind'] == 'checkin':
        return not paused
    paused = paused or night.ordinary_paused(conn, row['group_id'], now)
    return any(item['id'] in json.loads(row['occurrence_ids']) and (item['medication'] or not paused)
               for item in conn.execute("""SELECT id,medication FROM routine_occurrences
               WHERE group_id=? AND status='pending' AND deadline_confirmed=1 AND cutoff_at>?
               AND (snoozed_until IS NULL OR snoozed_until<=?)""",
               (row['group_id'], routines.stamp(now), routines.stamp(now))))
