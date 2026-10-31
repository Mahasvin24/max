"""Explicit nightly wind-down intent, separate from habit deadlines and adherence."""
import uuid
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
from .helpers import _connection
from routine_models import display_clock


def initialize(c):
    c.execute('''CREATE TABLE IF NOT EXISTS routine_night_plan (
        id INTEGER PRIMARY KEY CHECK(id=1), group_id INTEGER NOT NULL REFERENCES routine_groups(id),
        start_time TEXT NOT NULL, bedtime_target TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1)''')
    c.execute('''CREATE TABLE IF NOT EXISTS routine_night_sessions (
        day TEXT PRIMARY KEY, group_id INTEGER NOT NULL, starts_at TEXT NOT NULL,
        bedtime_at TEXT NOT NULL, next_check_at TEXT NOT NULL, snoozed_until TEXT)''')
    columns = {r['name'] for r in c.execute('PRAGMA table_info(routine_decisions)')}
    if 'kind' not in columns:
        c.execute("ALTER TABLE routine_decisions ADD COLUMN kind TEXT NOT NULL DEFAULT 'habit'")
        c.execute('ALTER TABLE routine_decisions ADD COLUMN session_day TEXT')
    group = c.execute("SELECT id FROM routine_groups WHERE lower(name)='night' AND archived=0 ORDER BY id LIMIT 1").fetchone()
    if group:
        # User's explicitly requested preference; never reset subsequent chat edits.
        c.execute('INSERT OR IGNORE INTO routine_night_plan VALUES(1,?,?,?,1)', (group['id'],'22:30','23:00'))


def plan(c):
    row = c.execute('''SELECT p.group_id,p.start_time,p.bedtime_target,p.enabled
        FROM routine_night_plan p JOIN routine_groups g ON g.id=p.group_id WHERE g.archived=0''').fetchone()
    return dict(row) if row else None


def dates(values, now, cfg):
    from .routines import stamp
    zone = ZoneInfo(cfg['timezone'])
    day = now.astimezone(zone).date()
    start = stamp(datetime.combine(day,time.fromisoformat(values['start_time']),zone))
    bedtime = stamp(datetime.combine(day,time.fromisoformat(values['bedtime_target']),zone))
    return day.isoformat(), start, bedtime


def reconcile(c, now, cfg):
    values = plan(c)
    if values and values['enabled']:
        day,start,bedtime = dates(values,now,cfg)
        c.execute('INSERT OR IGNORE INTO routine_night_sessions VALUES(?,?,?,?,?,NULL)',
                  (day,values['group_id'],start,bedtime,start))
        c.execute('''UPDATE routine_night_sessions SET group_id=?,starts_at=?,bedtime_at=?,next_check_at=?
            WHERE day=? AND (group_id!=? OR starts_at!=? OR bedtime_at!=?)''',
            (values['group_id'],start,bedtime,start,day,values['group_id'],start,bedtime))


def snapshot(c, now):
    values = plan(c)
    if values:
        values['start_time'] = display_clock(values['start_time'])
        values['bedtime_target'] = display_clock(values['bedtime_target'])
        values['enabled'] = bool(values['enabled'])
    cfg = dict(c.execute('SELECT * FROM routine_settings').fetchone())
    day = now.astimezone(ZoneInfo(cfg['timezone'])).date().isoformat()
    row = c.execute('SELECT * FROM routine_night_sessions WHERE day=?',(day,)).fetchone()
    session = dict(row) if row else None
    if session:
        session['active'] = bool(values and values['enabled'] and eligible(c,session,now))
    return values, session


def save(values):
    from . import routines as db
    cfg = db.settings()
    now = db.now_utc()
    with _connection() as c:
        if not c.execute('SELECT 1 FROM routine_groups WHERE id=? AND archived=0',(values['group_id'],)).fetchone():
            raise ValueError('Night routine group not found')
        c.execute('INSERT OR REPLACE INTO routine_night_plan VALUES(1,?,?,?,?)',
                  (values['group_id'],values['start_time'],values['bedtime_target'],values['enabled']))
        day,start,bedtime = dates(values,now,cfg)
        c.execute('''UPDATE routine_night_sessions SET group_id=?,starts_at=?,bedtime_at=?,next_check_at=?
            WHERE day=?''', (values['group_id'],start,bedtime,start,day))
        c.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE kind='wind_down' AND delivery_state IN ('pending','blocked','failed')")
        reconcile(c,now,cfg)
    return {'status':'ok'}


def eligible(c, session, now, check_spacing=False):
    from .routines import stamp
    values = plan(c)
    if not values or not values['enabled'] or values['group_id'] != session['group_id']:
        return False
    if not session['starts_at'] <= stamp(now) < session['bedtime_at']:
        return False
    if session['snoozed_until'] and session['snoozed_until'] > stamp(now):
        return False
    cfg = dict(c.execute('SELECT * FROM routine_settings').fetchone())
    clock = now.astimezone(ZoneInfo(cfg['timezone'])).strftime('%H:%M')
    if not cfg['quiet_end'] <= clock < cfg['cutoff']:
        return False
    from . import memory
    if memory.paused(c,stamp(now)):
        return False
    if check_spacing and c.execute("SELECT 1 FROM routine_decisions WHERE group_id=? AND action='notify' AND created_at>?",(session['group_id'],stamp(now-timedelta(minutes=20)))).fetchone():
        return False
    return True


def ordinary_paused(c, group_id, now):
    from .routines import stamp
    return bool(c.execute('''SELECT 1 FROM routine_night_sessions
        WHERE group_id=? AND snoozed_until>? AND bedtime_at>?''',
        (group_id,stamp(now),stamp(now))).fetchone())


def claim(c, now):
    from .routines import stamp
    rows = c.execute('SELECT * FROM routine_night_sessions WHERE next_check_at<=? AND bedtime_at>? ORDER BY day', (stamp(now),stamp(now))).fetchall()
    for row in rows:
        session = dict(row)
        if eligible(c,session,now,check_spacing=True):
            c.execute('UPDATE routine_night_sessions SET next_check_at=? WHERE day=?', (stamp(now+timedelta(minutes=2)),session['day']))
            remaining = [dict(r) for r in c.execute("SELECT * FROM routine_occurrences WHERE group_id=? AND day=? AND status='pending' AND medication=0", (session['group_id'],session['day']))]
            return dict(kind='wind_down',group_id=session['group_id'],day=session['day'],
                        starts_at=session['starts_at'],bedtime_at=session['bedtime_at'],occurrences=remaining)
    return None


def decide(day, action, message='', reason='', minutes=20, model='fallback', now=None):
    from . import routines as db
    now = now or db.now_utc()
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        row = c.execute('SELECT * FROM routine_night_sessions WHERE day=?',(day,)).fetchone()
        if not row or not eligible(c,dict(row),now,check_spacing=True):
            return {'status':'suppressed'}
        next_at = min(db.stamp(now+timedelta(minutes=20)),row['bedtime_at'])
        previous = c.execute("SELECT action FROM routine_decisions WHERE kind='wind_down' AND session_day=? ORDER BY created_at DESC LIMIT 1",(day,)).fetchone()
        if action == 'wait' and previous and previous['action']=='wait':
            action = 'notify'
            bedtime = datetime.fromisoformat(row['bedtime_at']).astimezone(ZoneInfo(db.settings()['timezone'])).strftime('%H:%M')
            message = 'Time to wind down. Start nightly care and aim for bed before '+display_clock(bedtime)+'.'
            reason = 'Follow-up before the bedtime cutoff after a deferred start cue'
        identifier = str(uuid.uuid4())
        if action == 'notify':
            c.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE kind='wind_down' AND session_day=? AND delivery_state IN ('pending','blocked','failed')", (day,))
        c.execute('''INSERT INTO routine_decisions
            (id,group_id,occurrence_ids,created_at,action,message,reason,model,next_check_at,delivery_state,kind,session_day)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
            (identifier,row['group_id'],'[]',db.stamp(now),action,message,reason,model,next_at,
             'pending' if action=='notify' else 'none','wind_down',day))
        if action == 'notify':
            from . import proactive
            proactive.publish_decision(c,identifier,now)
        c.execute('UPDATE routine_night_sessions SET next_check_at=? WHERE day=?',(next_at,day))
        # A wind-down nudge also covers the group's due habit reminders.
        c.execute("UPDATE routine_occurrences SET next_check_at=? WHERE group_id=? AND day=? AND status='pending' AND medication=0", (next_at,row['group_id'],day))
    return {'status':'ok','id':identifier,'action':action}


def snooze(day, until, now):
    with _connection() as c:
        if not c.execute('UPDATE routine_night_sessions SET snoozed_until=?,next_check_at=? WHERE day=?', (until,until,day)).rowcount:
            raise ValueError('Night session not found')
    return {'status':'ok'}


def notice(c, row, now):
    session = c.execute('SELECT * FROM routine_night_sessions WHERE day=?',(row['session_day'],)).fetchone()
    if not session or not eligible(c,dict(session),now) or datetime.fromisoformat(row['created_at']) < now-timedelta(minutes=20):
        return None
    return dict(id=row['id'],group_id=row['group_id'],title='Night · Wind down',message=row['message'],
                occurrence_ids=[],kind='wind_down',session_day=row['session_day'])
