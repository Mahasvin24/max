"""Durable goals/tasks and atomic, append-only work history."""
import hashlib
import json
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from database.helpers import _connection
from features.work.work_models import GoalCreate, GoalPatch, TaskCreate, TaskPatch, GoalAction, TaskAction, WorkQuery, HistoryQuery, area_key, deadline_cutoff


class WorkNotFound(ValueError):
    pass


class WorkConflict(ValueError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def initialize():
    with _connection() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS work_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '', target_date TEXT,
            status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','completed','archived')),
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS work_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '', goal_id INTEGER REFERENCES work_goals(id),
            due_date TEXT, due_at TEXT, area TEXT, soft_due_date TEXT, soft_due_at TEXT,
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','done','cancelled')),
            completed_on TEXT, completed_at TEXT,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            CHECK(due_date IS NULL OR due_at IS NULL));
        CREATE TABLE IF NOT EXISTS work_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_type TEXT NOT NULL CHECK(entity_type IN ('goal','task')),
            entity_id INTEGER NOT NULL, action TEXT NOT NULL, changes TEXT NOT NULL,
            recorded_at TEXT NOT NULL, reported_date TEXT, reported_at TEXT,
            origin TEXT NOT NULL CHECK(origin IN ('chat','app','agent')),
            source_message_id INTEGER REFERENCES messages(id) ON DELETE SET NULL);
        CREATE INDEX IF NOT EXISTS work_tasks_goal ON work_tasks(goal_id,status,id);
        CREATE INDEX IF NOT EXISTS work_history_entity ON work_history(entity_type,entity_id,id);
        CREATE TABLE IF NOT EXISTS work_task_submissions (
            request_id TEXT PRIMARY KEY, input_hash TEXT NOT NULL, task_ids TEXT NOT NULL);
        ''')
        c.execute('BEGIN IMMEDIATE')
        columns = {column['name'] for column in c.execute('PRAGMA table_info(work_tasks)')}
        for column in ('area', 'soft_due_date', 'soft_due_at'):
            if column not in columns:
                c.execute(f'ALTER TABLE work_tasks ADD COLUMN {column} TEXT')


def _table(kind):
    if kind not in ('goal', 'task'):
        raise ValueError('Unknown work entity type')
    return 'work_goals' if kind == 'goal' else 'work_tasks'


def _get(c, kind, identifier):
    table = _table(kind)
    row = c.execute(f'SELECT * FROM {table} WHERE id=?', (identifier,)).fetchone()
    if row is None:
        raise WorkNotFound(f'{kind.title()} not found')
    result = dict(row)
    if kind == 'goal':
        for status, key in [('open','open_task_count'), ('done','completed_task_count')]:
            result[key] = c.execute('SELECT COUNT(*) FROM work_tasks WHERE goal_id=? AND status=?', (identifier,status)).fetchone()[0]
    return result


def _source(c, origin, source_message_id):
    if origin not in ('app', 'chat', 'agent'):
        raise ValueError('Unknown work origin')
    if origin == 'chat' and source_message_id is None:
        raise ValueError('Chat changes require an original user message')
    if source_message_id is not None and not c.execute("SELECT 1 FROM messages WHERE id=? AND role='user'", (source_message_id,)).fetchone():
        raise ValueError('Work source must be an actual user message')


def _history(c, kind, identifier, action, changes, at, origin, source_message_id, report=None):
    _source(c,origin,source_message_id)
    report = report or {}
    c.execute('''INSERT INTO work_history
        (entity_type,entity_id,action,changes,recorded_at,reported_date,reported_at,origin,source_message_id)
        VALUES(?,?,?,?,?,?,?,?,?)''', (kind,identifier,action,json.dumps(changes),at,
        report.get('reported_date'),report.get('reported_at'),origin,source_message_id))


def _association(c, values):
    if values.get('goal_id') is not None:
        if not c.execute('SELECT 1 FROM work_goals WHERE id=?',(values['goal_id'],)).fetchone():
            raise ValueError('Associated goal does not exist')


def _validate_task(c, values):
    _association(c, values)
    if not (values['soft_due_date'] or values['soft_due_at']) or not (values['due_date'] or values['due_at']):
        return
    zone = ZoneInfo(c.execute('SELECT timezone FROM app_settings').fetchone()['timezone'])
    soft = deadline_cutoff(values['soft_due_date'], values['soft_due_at'], zone)
    hard = deadline_cutoff(values['due_date'], values['due_at'], zone)
    if soft > hard:
        raise ValueError('The soft deadline must be on or before the hard deadline')


def task(identifier):
    with _connection() as c:
        return _get(c, 'task', identifier)


def _create(c, kind, values, origin, source_message_id):
    if kind == 'task':
        _validate_task(c, values)
    at = now()
    fields = list(values)
    marks = ','.join('?' for _ in fields)
    identifier = c.execute(f"INSERT INTO {_table(kind)} ({','.join(fields)},created_at,updated_at) VALUES({marks},?,?)",
                           (*values.values(),at,at)).lastrowid
    _history(c,kind,identifier,'created',{key:{'before':None,'after':value} for key,value in values.items()},at,origin,source_message_id)
    return _get(c,kind,identifier)


def create(kind, values, *, origin='app', source_message_id=None):
    model = GoalCreate if kind == 'goal' else TaskCreate
    _table(kind)
    values = model.model_validate(values).model_dump(mode='json')
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        return _create(c,kind,values,origin,source_message_id)


def create_tasks(items, *, origin='app', source_message_id=None, request_id=None):
    if not isinstance(items,list) or not 1 <= len(items) <= 20:
        raise ValueError('Supply between 1 and 20 tasks')
    values = [TaskCreate.model_validate(item).model_dump(mode='json') for item in items]
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        if request_id is not None:
            fingerprint = hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()
            receipt = c.execute('SELECT * FROM work_task_submissions WHERE request_id=?', (request_id,)).fetchone()
            if receipt:
                if receipt['input_hash'] != fingerprint:
                    raise WorkConflict('This form already saved tasks with different details. Close it and review the saved tasks.')
                return [_get(c, 'task', identifier) for identifier in json.loads(receipt['task_ids'])]
        tasks = [_create(c,'task',item,origin,source_message_id) for item in values]
        if request_id is not None:
            c.execute('INSERT INTO work_task_submissions VALUES(?,?,?)',
                      (request_id, fingerprint, json.dumps([task['id'] for task in tasks])))
        return tasks


def update(kind, identifier, values, *, origin='app', source_message_id=None):
    model = GoalPatch if kind == 'goal' else TaskPatch
    patch = model.model_validate(values).model_dump(mode='json',exclude_unset=True)
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        return update_in_transaction(c, kind, identifier, patch, origin, source_message_id)


def autonomous_update(kind, identifier, values, wake_id):
    from features.wakes import activity

    model = GoalPatch if kind == 'goal' else TaskPatch
    patch = model.model_validate(values).model_dump(mode='json', exclude_unset=True)
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        before = _get(conn, kind, identifier)
        expected = 'open' if kind == 'task' else 'active'
        if before['status'] != expected:
            raise WorkConflict('The record must still be active')
        after = update_in_transaction(conn, kind, identifier, patch, 'agent', None)
        change = activity.record(conn, wake_id, kind, identifier, before['title'],
                                 {key: before[key] for key in patch}, {key: after[key] for key in patch})
        return dict(after, change=change)


def update_in_transaction(c, kind, identifier, patch, origin, source_message_id):
    old = _get(c,kind,identifier)
    _source(c,origin,source_message_id)
    merged = {key:old[key] for key in (GoalCreate if kind=='goal' else TaskCreate).model_fields}
    merged.update(patch)
    (GoalCreate if kind=='goal' else TaskCreate).model_validate(merged)
    if kind == 'task':
        _validate_task(c, merged)
    changes = {key:{'before':old[key],'after':value} for key,value in patch.items() if old[key] != value}
    if changes:
        at = now()
        fields = list(changes)
        c.execute(f"UPDATE {_table(kind)} SET {','.join(key+'=?' for key in fields)},updated_at=? WHERE id=?",
                  (*[patch[key] for key in fields],at,identifier))
        _history(c,kind,identifier,'updated',changes,at,origin,source_message_id)
    return _get(c,kind,identifier)


def act(kind, identifier, values, *, origin='app', source_message_id=None):
    data = (GoalAction if kind=='goal' else TaskAction).model_validate(values).model_dump(mode='json')
    action = data['action']
    status = ({'complete':'completed','reopen':'active','archive':'archived'} if kind=='goal' else
              {'complete':'done','reopen':'open','cancel':'cancelled'})[action]
    with _connection() as c:
        c.execute('BEGIN IMMEDIATE')
        old = _get(c,kind,identifier)
        _source(c,origin,source_message_id)
        if old['status'] == status:
            return old
        at = now()
        patch = {'status':status}
        if kind == 'task':
            patch.update(completed_on=data['reported_date'] if action=='complete' else None,
                         completed_at=(data['reported_at'] or (at if not data['reported_date'] else None)) if action=='complete' else None)
        c.execute(f"UPDATE {_table(kind)} SET {','.join(key+'=?' for key in patch)},updated_at=? WHERE id=?",
                  (*patch.values(),at,identifier))
        _history(c,kind,identifier,action,{key:{'before':old[key],'after':value} for key,value in patch.items() if old[key]!=value},at,origin,source_message_id,data)
        return _get(c,kind,identifier)


def list_records(kind, values=None):
    query = WorkQuery.model_validate(values or {})
    valid = ('active','completed','archived') if kind=='goal' else ('open','done','cancelled')
    status = query.status or valid[0]
    if status not in (*valid,'all'):
        raise ValueError('Invalid status filter')
    if kind=='goal' and (query.goal_id is not None or query.area is not None):
        raise ValueError('goal_id and area are task filters')
    where, args = [], []
    if status != 'all':
        where.append('status=?'); args.append(status)
    if query.goal_id == 'none':
        where.append('goal_id IS NULL')
    elif query.goal_id is not None:
        if query.goal_id <= 0:
            raise ValueError('Invalid goal_id')
        where.append('goal_id=?'); args.append(query.goal_id)
    if query.query:
        # instr treats user input literally, not as LIKE wildcard syntax.
        title = "coalesce(area || ' - ', '') || title" if kind == 'task' else 'title'
        where.append(f"(instr(lower({title}),lower(?))>0 OR instr(lower({'description' if kind=='goal' else 'notes'}),lower(?))>0)")
        args.extend([query.query,query.query])
    if query.area is not None:
        where.append('area_key(area)=?')
        args.append(area_key(query.area))
    sql_where = ' WHERE '+' AND '.join(where) if where else ''
    with _connection() as c:
        c.create_function('area_key', 1, area_key, deterministic=True)
        if kind=='task' and isinstance(query.goal_id,int):
            _get(c,'goal',query.goal_id)
        total = c.execute(f'SELECT COUNT(*) FROM {_table(kind)}'+sql_where,args).fetchone()[0]
        rows = c.execute(f'SELECT id FROM {_table(kind)}'+sql_where+' ORDER BY id DESC LIMIT ? OFFSET ?',(*args,query.limit,query.offset)).fetchall()
        return {'items':[_get(c,kind,row['id']) for row in rows], 'total':total,'limit':query.limit,'offset':query.offset}


def history(values):
    query = HistoryQuery.model_validate(values)
    with _connection() as c:
        _get(c,query.entity_type,query.entity_id)
        args = (query.entity_type,query.entity_id)
        total = c.execute('SELECT COUNT(*) FROM work_history WHERE entity_type=? AND entity_id=?',args).fetchone()[0]
        rows = c.execute('SELECT * FROM work_history WHERE entity_type=? AND entity_id=? ORDER BY id DESC LIMIT ? OFFSET ?',(*args,query.limit,query.offset)).fetchall()
        items = [dict(row,changes=json.loads(row['changes'])) for row in rows]
        return {'items':items,'total':total,'limit':query.limit,'offset':query.offset}
