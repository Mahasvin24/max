"""Persistent recurring routines, occurrence snapshots, context and notification outbox."""
import json
import uuid
from datetime import datetime, timedelta, timezone, time
from zoneinfo import ZoneInfo
from .helpers import _connection
from . import night as night_routine, memory, proactive
from routine_models import display_clock, normalize_clock

UTC = timezone.utc


def now_utc():
    return datetime.now(UTC)


def stamp(value):
    return value.astimezone(UTC).isoformat()


def initialize():
    from .tables import create_tables
    create_tables()
    with _connection() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS routine_settings (
            id INTEGER PRIMARY KEY CHECK(id=1), timezone TEXT NOT NULL,
            quiet_end TEXT NOT NULL, cutoff TEXT NOT NULL);
        INSERT OR IGNORE INTO routine_settings VALUES(1,'America/Los_Angeles','07:00','23:00');
        CREATE TABLE IF NOT EXISTS routine_migrations (name TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS routine_groups (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, start_time TEXT NOT NULL,
            end_time TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS routine_habits (
            id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES routine_groups(id),
            name TEXT NOT NULL, weekdays TEXT NOT NULL, medication INTEGER NOT NULL DEFAULT 0,
            archived INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS routine_occurrences (
            id INTEGER PRIMARY KEY, habit_id INTEGER NOT NULL REFERENCES routine_habits(id),
            group_id INTEGER NOT NULL, day TEXT NOT NULL, name TEXT NOT NULL,
            group_name TEXT NOT NULL, medication INTEGER NOT NULL, starts_at TEXT NOT NULL,
            due_at TEXT NOT NULL, cutoff_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
            completed_at TEXT, snoozed_until TEXT, next_check_at TEXT NOT NULL,
            UNIQUE(habit_id,day));
        CREATE TABLE IF NOT EXISTS routine_memory (
            id INTEGER PRIMARY KEY, fact TEXT NOT NULL, expires_at TEXT,
            pause_ordinary INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS routine_decisions (
            id TEXT PRIMARY KEY, group_id INTEGER NOT NULL, occurrence_ids TEXT NOT NULL,
            created_at TEXT NOT NULL, action TEXT NOT NULL, message TEXT NOT NULL,
            reason TEXT NOT NULL, model TEXT NOT NULL, next_check_at TEXT NOT NULL,
            delivery_state TEXT NOT NULL DEFAULT 'none');
        ''')
        c.execute('BEGIN IMMEDIATE')
        # Retain legacy columns and all completed history; old group windows were
        # not confirmed habit deadlines, so pending occurrences become untimed.
        habit_columns = {r['name'] for r in c.execute('PRAGMA table_info(routine_habits)')}
        if 'due_time' not in habit_columns:
            c.execute('ALTER TABLE routine_habits ADD COLUMN due_time TEXT')
        occurrence_columns = {r['name'] for r in c.execute('PRAGMA table_info(routine_occurrences)')}
        if 'outcome_source' not in occurrence_columns:
            c.execute('ALTER TABLE routine_occurrences ADD COLUMN outcome_source TEXT')
        if 'deadline_confirmed' not in occurrence_columns:
            c.execute('ALTER TABLE routine_occurrences ADD COLUMN deadline_confirmed INTEGER NOT NULL DEFAULT 1')
            c.execute("UPDATE routine_occurrences SET deadline_confirmed=0 WHERE status='pending'")
        if not c.execute('SELECT 1 FROM routine_groups').fetchone():
            c.executemany('INSERT INTO routine_groups(name,start_time,end_time) VALUES(?,?,?)',
                          [('Morning','00:00','00:00'), ('Night','00:00','00:00')])
        if not c.execute("SELECT 1 FROM routine_migrations WHERE name='night_group_label'").fetchone():
            cfg = dict(c.execute('SELECT * FROM routine_settings').fetchone())
            today = now_utc().astimezone(ZoneInfo(cfg['timezone'])).date().isoformat()
            evenings = c.execute("SELECT id FROM routine_groups WHERE lower(trim(name))='evening' AND archived=0").fetchall()
            for evening in evenings:
                night = c.execute("SELECT id FROM routine_groups WHERE lower(trim(name))='night' AND archived=0 ORDER BY id LIMIT 1").fetchone()
                destination = night['id'] if night else evening['id']
                if night:
                    c.execute('UPDATE routine_habits SET group_id=? WHERE group_id=?', (destination,evening['id']))
                    c.execute('UPDATE routine_groups SET archived=1 WHERE id=?', (evening['id'],))
                    c.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE group_id=? AND delivery_state='pending'", (evening['id'],))
                    c.execute('UPDATE routine_decisions SET group_id=? WHERE group_id=?', (destination,evening['id']))
                else:
                    c.execute("UPDATE routine_groups SET name='Night' WHERE id=?", (destination,))
                c.execute("UPDATE routine_occurrences SET group_id=? WHERE group_id=? AND day>=?",
                          (destination,evening['id'],today))
                c.execute("UPDATE routine_occurrences SET group_name='Night' WHERE group_id=? AND day>=? AND status='pending'", (destination,today))
            c.execute("INSERT INTO routine_migrations(name) VALUES('night_group_label')")
        memory.initialize(c)
        night_routine.initialize(c)
        proactive.initialize(c)


def settings():
    with _connection() as c:
        return dict(c.execute('SELECT timezone,quiet_end,cutoff FROM routine_settings').fetchone())


def save_settings(values):
    with _connection() as c:
        c.execute('UPDATE routine_settings SET timezone=?,quiet_end=?,cutoff=? WHERE id=1',
                  (values['timezone'], values['quiet_end'], values['cutoff']))
    return settings()


def midnight(now=None):
    local = (now or now_utc()).astimezone(ZoneInfo(settings()['timezone']))
    return stamp(datetime.combine(local.date() + timedelta(days=1), time(), local.tzinfo))


def reconcile(now=None):
    now = now or now_utc()
    cfg = settings()
    zone = ZoneInfo(cfg['timezone'])
    local = now.astimezone(zone)
    with _connection() as c:
        # Never synthesize missed history for days when no routine existed or Max was off.
        rows = c.execute('''SELECT h.*,g.name AS group_name
            FROM routine_habits h JOIN routine_groups g ON g.id=h.group_id
            WHERE h.archived=0 AND g.archived=0''').fetchall()
        for row in rows:
            if local.weekday() not in json.loads(row['weekdays']):
                continue
            def at(clock):
                return stamp(datetime.combine(local.date(), time.fromisoformat(clock), zone))
            confirmed = row['due_time'] is not None
            due = at(row['due_time']) if confirmed else at(cfg['cutoff'])
            cutoff = max(at(cfg['cutoff']), due)
            c.execute('''INSERT OR IGNORE INTO routine_occurrences
                (habit_id,group_id,day,name,group_name,medication,starts_at,due_at,cutoff_at,next_check_at,deadline_confirmed)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)''',
                (row['id'],row['group_id'],local.date().isoformat(),row['name'],row['group_name'],
                 row['medication'],at('00:00'),due,cutoff,due,int(confirmed)))
        c.execute("UPDATE routine_occurrences SET status='missed',outcome_source='cutoff' WHERE status='pending' AND deadline_confirmed=1 AND cutoff_at<=?", (stamp(now),))
        night_routine.reconcile(c,now,cfg)


def snapshot(now=None, *, include_memory=True, history_days=7):
    now = now or now_utc()
    reconcile(now)
    cfg = settings()
    day = now.astimezone(ZoneInfo(cfg['timezone'])).date()
    with _connection() as c:
        groups = [dict(r) for r in c.execute('SELECT id,name FROM routine_groups WHERE archived=0 ORDER BY id')]
        habits = [dict(r) for r in c.execute('SELECT * FROM routine_habits WHERE archived=0 ORDER BY id')]
        for h in habits:
            h['weekdays'] = json.loads(h['weekdays'])
            h['medication'] = bool(h['medication'])
            h['due_time'] = display_clock(h['due_time'])
        occurrences = [dict(r) for r in c.execute('SELECT * FROM routine_occurrences WHERE day>=? ORDER BY day DESC,due_at,id',
                                                  ((day-timedelta(days=history_days - 1)).isoformat(),))]
        for occurrence in occurrences:
            if not occurrence['deadline_confirmed']:
                occurrence['due_at'] = None
                occurrence['next_check_at'] = None
        memories = memory.active(c,stamp(now)) if include_memory else []
        night_plan, night_session = night_routine.snapshot(c,now)
    return dict(groups=groups, habits=habits, occurrences=occurrences, memory=memories,
                settings=cfg, today=day.isoformat(), now=stamp(now), night_plan=night_plan, night_session=night_session)


def save_group(values, group_id=None):
    with _connection() as c:
        args = (values['name'],'00:00','00:00')
        if group_id is None:
            group_id = c.execute('INSERT INTO routine_groups(name,start_time,end_time) VALUES(?,?,?)',args).lastrowid
        elif not c.execute('UPDATE routine_groups SET name=?,start_time=?,end_time=? WHERE id=? AND archived=0',(*args,group_id)).rowcount:
            raise ValueError('Routine group not found')
    return {'id': group_id}


def save_habit(values, habit_id=None):
    cfg = settings()
    with _connection() as c:
        return save_habit_in_transaction(c, values, cfg, habit_id)


def save_habit_in_transaction(c, values, cfg, habit_id=None):
    due_time = normalize_clock(values.get('due_time'))
    today = now_utc().astimezone(ZoneInfo(cfg['timezone'])).date()
    if not c.execute('SELECT 1 FROM routine_groups WHERE id=? AND archived=0',(values['group_id'],)).fetchone():
        raise ValueError('Routine group not found')
    args = (values['group_id'],values['name'],json.dumps(values['weekdays']),values['medication'],due_time)
    if habit_id is None:
        habit_id = c.execute('INSERT INTO routine_habits(group_id,name,weekdays,medication,due_time) VALUES(?,?,?,?,?)',args).lastrowid
    elif not c.execute('UPDATE routine_habits SET group_id=?,name=?,weekdays=?,medication=?,due_time=? WHERE id=? AND archived=0',(*args,habit_id)).rowcount:
        raise ValueError('Habit not found')
    if due_time is None:
        c.execute("UPDATE routine_occurrences SET deadline_confirmed=0 WHERE habit_id=? AND status='pending'", (habit_id,))
    else:
        # A previously unknown target can be confirmed for today immediately.
        due = stamp(datetime.combine(today, time.fromisoformat(due_time), ZoneInfo(cfg['timezone'])))
        cutoff = max(due, stamp(datetime.combine(today, time.fromisoformat(cfg['cutoff']), ZoneInfo(cfg['timezone']))))
        c.execute("""UPDATE routine_occurrences SET due_at=?,next_check_at=?,cutoff_at=?,deadline_confirmed=1
            WHERE habit_id=? AND day=? AND status='pending' AND deadline_confirmed=0""",
            (due,due,cutoff,habit_id,today.isoformat()))
    return {'id': habit_id}


def archive(kind, identifier):
    table = {'group':'routine_groups','habit':'routine_habits'}[kind]
    now = stamp(now_utc())
    with _connection() as c:
        if not c.execute(f'UPDATE {table} SET archived=1 WHERE id=?',(identifier,)).rowcount:
            raise ValueError('Routine not found')
        field = 'group_id' if kind == 'group' else 'habit_id'
        # Explicitly archiving cancels today's outstanding occurrences without deleting history.
        c.execute(f"UPDATE routine_occurrences SET status='skipped',outcome_source='archive' WHERE {field}=? AND status='pending' AND cutoff_at>?",(identifier,now))
    return {'status':'ok'}


def act(occurrence_ids, action, until=None, now=None, night_day=None):
    now = now or now_utc()
    if action == 'snooze' and (until is None or datetime.fromisoformat(until) <= now):
        raise ValueError('Snooze must end in the future')
    if night_day is not None:
        if action != 'snooze':
            raise ValueError('A wind-down cue cannot complete habits')
        return night_routine.snooze(night_day,until,now)
    with _connection() as c:
        for identifier in occurrence_ids:
            row = c.execute('SELECT * FROM routine_occurrences WHERE id=?',(identifier,)).fetchone()
            if row is None:
                raise ValueError('Occurrence not found')
            if action == 'done':
                c.execute("UPDATE routine_occurrences SET status='completed',outcome_source='checkoff',completed_at=COALESCE(completed_at,?),snoozed_until=NULL WHERE id=?",(stamp(now),identifier))
            elif action == 'skip':
                c.execute("UPDATE routine_occurrences SET status='skipped',outcome_source='explicit_skip',completed_at=NULL,snoozed_until=NULL WHERE id=?",(identifier,))
            elif row['status'] == 'pending':
                c.execute('UPDATE routine_occurrences SET snoozed_until=?,next_check_at=? WHERE id=?',(until,until,identifier))
    return {'status':'ok'}


def remember(values, memory_id=None, now=None, source_message_id=None):
    return memory.save(values,memory_id,now,source_message_id)


def forget(memory_id):
    return memory.forget(memory_id)


def eligible(c, group_id, now):
    cfg = dict(c.execute('SELECT * FROM routine_settings').fetchone())
    clock = now.astimezone(ZoneInfo(cfg['timezone'])).strftime('%H:%M')
    if not cfg['quiet_end'] <= clock < cfg['cutoff']:
        return []
    paused = memory.paused(c,stamp(now))
    paused = paused or night_routine.ordinary_paused(c,group_id,now)
    recent = c.execute("SELECT 1 FROM routine_decisions WHERE group_id=? AND kind='habit' AND action='notify' AND created_at>?",(group_id,stamp(now-timedelta(minutes=20)))).fetchone()
    if recent:
        return []
    wind_down_recent = c.execute("SELECT 1 FROM routine_decisions WHERE group_id=? AND kind='wind_down' AND action='notify' AND created_at>?",(group_id,stamp(now-timedelta(minutes=20)))).fetchone()
    paused = paused or wind_down_recent  # A general wind-down cue must not delay medication.
    rows = c.execute('''SELECT * FROM routine_occurrences WHERE group_id=? AND status='pending' AND deadline_confirmed=1
        AND due_at<=? AND cutoff_at>? AND (snoozed_until IS NULL OR snoozed_until<=?)''',
                     (group_id,stamp(now),stamp(now),stamp(now))).fetchall()
    return [dict(r) for r in rows if not (paused and not r['medication'])]


def claim_due(now=None):
    now = now or now_utc()
    reconcile(now)
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        candidate = night_routine.claim(c,now)
        if candidate:
            return candidate
        groups = c.execute("SELECT DISTINCT group_id FROM routine_occurrences WHERE status='pending' AND deadline_confirmed=1 AND next_check_at<=?",(stamp(now),)).fetchall()
        for g in groups:
            rows = eligible(c,g['group_id'],now)
            due = [r for r in rows if r['next_check_at']<=stamp(now)]
            if due:
                # Lease the whole group, preventing concurrent workers from requesting a second decision.
                c.execute("UPDATE routine_occurrences SET next_check_at=? WHERE group_id=? AND status='pending'",(stamp(now+timedelta(minutes=2)),g['group_id']))
                return dict(group_id=g['group_id'],occurrences=rows)
    return None


def decide(group_id, occurrence_ids, action, message='', reason='', minutes=20, model='fallback', now=None):
    now = now or now_utc()
    # An overdue obligation gets another decision within 30 minutes, even if the model asks for hours.
    minutes = max(20,min(30,minutes))
    next_at = stamp(now+timedelta(minutes=minutes))
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        ids = [r['id'] for r in eligible(c,group_id,now) if r['id'] in occurrence_ids]
        if not ids:
            return {'status':'suppressed'}
        waits = c.execute('''SELECT action FROM routine_decisions WHERE group_id=? AND kind='habit'
            AND created_at>=? ORDER BY created_at DESC LIMIT 2''',
            (group_id,stamp(now.replace(hour=0,minute=0,second=0,microsecond=0)))).fetchall()
        if action == 'wait' and len(waits)==2 and all(r['action']=='wait' for r in waits):
            action = 'notify'
            message = 'Still on your routine: '+', '.join(r['name'] for r in eligible(c,group_id,now) if r['id'] in ids)+'.'
            reason = 'Two deferrals reached; unfinished eligible routine needs a follow-up'
        identifier = str(uuid.uuid4())
        c.execute('''INSERT INTO routine_decisions
            (id,group_id,occurrence_ids,created_at,action,message,reason,model,next_check_at,delivery_state)
            VALUES(?,?,?,?,?,?,?,?,?,?)''',
                  (identifier,group_id,json.dumps(ids),stamp(now),action,message,reason,model,next_at,'pending' if action=='notify' else 'none'))
        if action == 'notify':
            c.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE group_id=? AND kind='habit' AND delivery_state IN ('pending','blocked','failed') AND id!=?",(group_id,identifier))
            proactive.publish_decision(c,identifier,now)
        for i in ids:
            c.execute('UPDATE routine_occurrences SET next_check_at=? WHERE id=?',(next_at,i))
    return {'status':'ok','id':identifier,'action':action}


def notifications(now=None):
    now = now or now_utc()
    reconcile(now)
    with _connection() as c:
        rows = c.execute("SELECT * FROM routine_decisions WHERE delivery_state IN ('pending','blocked','failed') ORDER BY created_at").fetchall()
        result = []
        for row in rows:
            if row['id'].startswith('reminder:'):
                from services import outreach_policy
                delivery = c.execute("SELECT * FROM outreach WHERE key=? AND channel='app'", (row['id'],)).fetchone()
                if not delivery or not outreach_policy.relevant(c, delivery, now):
                    c.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE id=?", (row['id'],))
                    continue
                if outreach_policy.allowed(c, delivery, now):
                    result.append(dict(id=row['id'], group_id=0, title='Max', message=row['message'],
                                       occurrence_ids=[], kind='checkin'))
                continue
            if proactive.routed_delivery() and c.execute(
                    "SELECT 1 FROM sqlite_master WHERE name='outreach'").fetchone():
                from services import outreach_policy
                delivery = c.execute("SELECT * FROM outreach WHERE key IN (?,?) AND channel='app'",
                                     (row['id'], 'routine:' + row['id'])).fetchone()
                policy = delivery or {'kind': 'routine', 'reference': row['id']}
                if not outreach_policy.allowed(c, policy, now):
                    continue
                if delivery and (delivery['expires_at'] <= stamp(now) or not outreach_policy.relevant(c, delivery, now)):
                    c.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE id=?", (row['id'],))
                    continue
            if row['kind'] == 'checkin':
                if not proactive.allowed(c,now) or memory.paused(c,stamp(now)) or datetime.fromisoformat(row['created_at']) < now-timedelta(minutes=20):
                    c.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE id=?",(row['id'],))
                else:
                    result.append(dict(id=row['id'],group_id=0,title='Max',message=row['message'],occurrence_ids=[],kind='checkin',conversation_id=row['conversation_id']))
                continue
            if row['kind'] == 'wind_down':
                value = night_routine.notice(c,row,now)
                if value:
                    result.append(value)
                else:
                    c.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE id=?",(row['id'],))
                continue
            ids = json.loads(row['occurrence_ids'])
            # Delivery rechecks context and user actions made while the model was thinking.
            paused = memory.paused(c,stamp(now))
            paused = paused or night_routine.ordinary_paused(c,row['group_id'],now)
            cfg = dict(c.execute('SELECT * FROM routine_settings').fetchone())
            clock = now.astimezone(ZoneInfo(cfg['timezone'])).strftime('%H:%M')
            active = [dict(r) for r in c.execute("SELECT * FROM routine_occurrences WHERE group_id=? AND status='pending' AND deadline_confirmed=1 AND cutoff_at>? AND (snoozed_until IS NULL OR snoozed_until<=?)",(row['group_id'],stamp(now),stamp(now))) if r['id'] in ids and not (paused and not r['medication'])]
            if not active or not cfg['quiet_end']<=clock<cfg['cutoff'] or datetime.fromisoformat(row['created_at'])<now-timedelta(minutes=20):
                c.execute("UPDATE routine_decisions SET delivery_state='cancelled' WHERE id=?",(row['id'],))
                continue
            result.append(dict(id=row['id'],group_id=row['group_id'],title=active[0]['group_name'],message=row['message'],occurrence_ids=[r['id'] for r in active]))
        for notice in result:
            source = c.execute('SELECT conversation_id,message_id FROM routine_decisions WHERE id=?',(notice['id'],)).fetchone()
            notice.update(dict(source))
        return result


def acknowledge(identifier, state='requested'):
    if state not in ('requested','blocked','failed'):
        raise ValueError('Invalid delivery state')
    with _connection() as c:
        c.execute("UPDATE routine_decisions SET delivery_state=? WHERE id=? AND delivery_state IN ('pending','blocked','failed')",(state,identifier))
    return {'status':'ok'}
