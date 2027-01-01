"""Versioned proposals and atomic application to durable work records."""
import json

from features.calendar.plan_models import Draft
from database import settings
from features.work import work
from features.work.work_models import DeadlineInput, area_key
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


def _draft_task_goal(task, plan_goal_id, milestone):
    if task.get('goal_id') is not None:
        return task['goal_id']
    return plan_goal_id if milestone or not task.get('area') else None


def _review_areas(conn, draft):
    goal = draft.get('goal') or {}
    goal_id = goal.get('id')
    new_goal_title = goal.get('title')
    revised_title = goal.get('changes', {}).get('title')
    for key in ('tasks', 'milestones'):
        for task in draft.get(key, []):
            owner = _draft_task_goal(task, goal_id, key == 'milestones')
            if owner is not None:
                if owner == goal_id and revised_title:
                    title = revised_title
                else:
                    row = conn.execute('SELECT name FROM work_areas WHERE goal_id=?', (owner,)).fetchone()
                    title = row['name'] if row else None
            elif new_goal_title and (key == 'milestones' or not task.get('area')):
                title = new_goal_title
            else:
                title = task.get('area') or 'Inbox'
                row = conn.execute('SELECT name FROM work_areas WHERE ordinary_key=?', (area_key(title),)).fetchone()
                if row:
                    title = row['name']
            task['effective_area'] = title


def _plan(conn, identifier, *, for_review=True):
    row = conn.execute("""SELECT p.*,v.draft,v.created_at FROM plans p
        JOIN plan_versions v ON v.plan_id=p.id AND v.version=p.version WHERE p.id=?""",
        (identifier,)).fetchone()
    if row is None:
        raise work.WorkNotFound('Plan not found')
    result = dict(row)
    draft = json.loads(result['draft'])
    for key in ('tasks', 'milestones'):
        if key in draft:
            draft[key] = [DeadlineInput.accept_legacy_deadline(item) for item in draft[key]]
    for item in draft.get('task_changes', []):
        item['changes'] = DeadlineInput.accept_legacy_deadline(item['changes'])
    result['draft'] = draft
    result['result'] = json.loads(result['result']) if result['result'] else None
    if for_review and not result['accepted_at']:
        _review_areas(conn, result['draft'])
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
        # Save the actual percentages the user will review, even for unweighted proposals.
        if draft.milestones and draft.milestones[0].weight is None:
            share, extra = divmod(100, len(draft.milestones))
            for position, step in enumerate(draft.milestones):
                step.weight = share + int(position < extra)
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
        current = _plan(conn, identifier, for_review=False)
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
            for position, task in enumerate(items):
                values = task.model_dump(mode='json', exclude={'weight', 'existing_task_id'})
                values['goal_id'] = _draft_task_goal(values, goal_id, is_milestone)
                if is_milestone and values['goal_id'] is None:
                    raise ValueError('Milestones must belong to a goal')
                if not is_milestone:
                    ids.append(work._create(conn, 'task', values, origin, source_message_id)['id'])
                    continue
                if position == 0:
                    owner = values['goal_id']
                    remaining = {r[0] for r in conn.execute("""SELECT task_id FROM goal_milestones
                        JOIN work_tasks ON work_tasks.id=task_id WHERE goal_id=?""", (owner,))}
                if values['goal_id'] != owner:
                    raise ValueError('Milestones must share one goal')
                if task.existing_task_id:
                    task_id = task.existing_task_id
                    if task_id not in remaining:
                        raise ValueError('Duplicate or unrelated milestone')
                    remaining.remove(task_id)
                    changes = task.model_dump(mode='json', exclude_unset=True,
                                              exclude={'weight','existing_task_id','goal_id','area'})
                    work.update_in_transaction(conn, 'task', task_id, changes, origin, source_message_id)
                else:
                    task_id = work._create(conn, 'task', values, origin, source_message_id)['id']
                    conn.execute('INSERT INTO goal_milestones VALUES(?,?)', (task_id, identifier))
                ids.append(task_id)
                share, extra = divmod(100, len(items))
                weight = task.weight or (share + int(position < extra))
                previous = work._get(conn, 'task', task_id)
                changes = {key: {'before': previous[key], 'after': value}
                           for key, value in [('milestone_weight', weight), ('milestone_order', position)]
                           if previous[key] != value}
                if changes:
                    stamp = work.now()
                    conn.execute('UPDATE work_tasks SET milestone_weight=?,milestone_order=?,updated_at=? WHERE id=?',
                                 (weight, position, stamp, task_id))
                    work._history(conn, 'task', task_id, 'updated', changes, stamp, origin, source_message_id)
            if is_milestone and items and remaining:
                raise ValueError('Include all existing milestone IDs when changing weights or order')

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
