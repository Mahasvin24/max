"""Versioned proposals and atomic application to durable work records."""
import json

from features.calendar.plan_models import Draft
from database import settings
from features.work import work
from database.helpers import _connection


class StalePlan(ValueError):
    pass


def initialize():
    with _connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT, version INTEGER NOT NULL, accepted_at TEXT,
                accepted_message_id INTEGER REFERENCES messages(id) ON DELETE SET NULL,
                result TEXT);
            CREATE TABLE IF NOT EXISTS plan_versions (
                plan_id INTEGER NOT NULL REFERENCES plans(id), version INTEGER NOT NULL,
                draft TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY(plan_id,version));
            CREATE TABLE IF NOT EXISTS plan_reviews (
                plan_id INTEGER NOT NULL, version INTEGER NOT NULL,
                PRIMARY KEY(plan_id,version),
                FOREIGN KEY(plan_id,version) REFERENCES plan_versions(plan_id,version));
            CREATE TABLE IF NOT EXISTS goal_milestones (
                task_id INTEGER PRIMARY KEY REFERENCES work_tasks(id), plan_id INTEGER NOT NULL REFERENCES plans(id));
            CREATE TABLE IF NOT EXISTS work_blocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT, plan_id INTEGER NOT NULL REFERENCES plans(id),
                task_id INTEGER NOT NULL REFERENCES work_tasks(id),
                starts_at TEXT NOT NULL, ends_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS replaced_work_blocks (
                id INTEGER PRIMARY KEY, plan_id INTEGER NOT NULL, task_id INTEGER NOT NULL,
                title TEXT NOT NULL, starts_at TEXT NOT NULL, ends_at TEXT NOT NULL,
                replaced_at TEXT NOT NULL, replacement_plan_id INTEGER NOT NULL);
            CREATE INDEX IF NOT EXISTS work_blocks_start ON work_blocks(starts_at);
        """)


def _plan(conn, identifier):
    row = conn.execute("""SELECT p.*,v.draft,v.created_at FROM plans p
        JOIN plan_versions v ON v.plan_id=p.id AND v.version=p.version WHERE p.id=?""",
        (identifier,)).fetchone()
    if row is None:
        raise work.WorkNotFound('Plan not found')
    result = dict(row)
    result['draft'] = json.loads(result['draft'])
    result['result'] = json.loads(result['result']) if result['result'] else None
    return result


def get(identifier):
    with _connection() as conn:
        return _plan(conn, identifier)


def list_plans():
    with _connection() as conn:
        return {'items': [_plan(conn, row['id']) for row in
                          conn.execute('SELECT id FROM plans ORDER BY id DESC')]}


def save(draft: Draft, identifier=None, version=None):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if identifier is None:
            version = 1
            identifier = conn.execute('INSERT INTO plans(version) VALUES(1)').lastrowid
        else:
            current = _plan(conn, identifier)
            if current['version'] != version or current['accepted_at']:
                raise StalePlan('The draft has changed or already been confirmed')
            version += 1
            conn.execute('UPDATE plans SET version=? WHERE id=?', (version, identifier))
        conn.execute('INSERT INTO plan_versions VALUES(?,?,?,?)',
                     (identifier, version, draft.model_dump_json(exclude_unset=True), work.now()))
        return _plan(conn, identifier)


def mark_shown(identifier, version):
    with _connection() as conn:
        conn.execute('INSERT OR IGNORE INTO plan_reviews VALUES(?,?)', (identifier, version))


def confirm(identifier, version, *, source_message_id=None):
    origin = 'chat' if source_message_id is not None else 'app'
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        current = _plan(conn, identifier)
        if current['version'] != version:
            raise StalePlan('Review the latest draft before confirming')
        if current['accepted_at']:
            return current
        if origin == 'chat' and not conn.execute('SELECT 1 FROM plan_reviews WHERE plan_id=? AND version=?',
                                                (identifier, version)).fetchone():
            raise StalePlan('Ask Max to show this version before confirming it in chat')
        work._source(conn, origin, source_message_id)
        draft = Draft.model_validate(current['draft'])
        goal = current['draft'].get('goal')
        goal_id = None
        if goal:
            if 'id' in goal:
                goal_id = work.update_in_transaction(
                    conn, 'goal', goal['id'], goal['changes'], origin, source_message_id)['id']
            else:
                goal_id = work._create(conn, 'goal', draft.goal.model_dump(mode='json'),
                                       origin, source_message_id)['id']

        task_ids = []
        milestone_ids = []
        for is_milestone, items, ids in ((False, draft.tasks, task_ids), (True, draft.milestones, milestone_ids)):
            for task in items:
                values = task.model_dump(mode='json')
                if values['goal_id'] is None:
                    values['goal_id'] = goal_id
                if is_milestone and values['goal_id'] is None:
                    raise ValueError('Milestones must belong to a goal')
                task_id = work._create(conn, 'task', values, origin, source_message_id)['id']
                ids.append(task_id)
                if is_milestone:
                    conn.execute('INSERT INTO goal_milestones VALUES(?,?)', (task_id, identifier))

        for edit in draft.task_changes:
            work.update_in_transaction(conn, 'task', edit.id, edit.changes.model_dump(mode='json', exclude_unset=True),
                                       origin, source_message_id)
        for block in draft.blocks:
            task_id = block.task_id if block.task_id is not None else task_ids[block.task_index]
            task = work._get(conn, 'task', task_id)
            if task['status'] != 'open':
                raise ValueError('Only open tasks can be scheduled')
            if block.replaces_block_id is not None:
                archived = conn.execute("""INSERT INTO replaced_work_blocks
                    SELECT id,plan_id,task_id,?,starts_at,ends_at,?,?
                    FROM work_blocks WHERE id=? AND task_id=?""",
                    (task['title'], work.now(), identifier, block.replaces_block_id, task_id))
                if not archived.rowcount:
                    raise StalePlan('The work block changed. Review and revise the draft.')
                conn.execute('DELETE FROM work_blocks WHERE id=?', (block.replaces_block_id,))
            conn.execute('INSERT INTO work_blocks(plan_id,task_id,starts_at,ends_at) VALUES(?,?,?,?)',
                         (identifier, task_id, settings.stamp(block.starts_at), settings.stamp(block.ends_at)))
        result = {'goal_id': goal_id, 'task_ids': task_ids, 'milestone_ids': milestone_ids}
        conn.execute('UPDATE plans SET accepted_at=?,accepted_message_id=?,result=? WHERE id=?',
                     (work.now(), source_message_id, json.dumps(result), identifier))
        return _plan(conn, identifier)
