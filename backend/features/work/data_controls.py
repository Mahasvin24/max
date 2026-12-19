"""Preview and atomically clear the Max-owned Work category."""
from hashlib import sha256

from database.helpers import _connection

DIGEST_ROWS = (
    'SELECT id, updated_at FROM work_tasks ORDER BY id',
    'SELECT id, updated_at FROM work_goals ORDER BY id',
    'SELECT id, version, accepted_at FROM plans ORDER BY id',
    'SELECT id, starts_at, ends_at FROM work_blocks ORDER BY id',
    'SELECT id, state, due_at FROM wake_jobs WHERE task_id IS NOT NULL ORDER BY id',
)
WORK_TABLES = (
    'replaced_work_blocks', 'work_blocks', 'goal_milestones', 'plan_reviews', 'plan_versions',
    'plans', 'work_task_submissions', 'work_history', 'work_tasks', 'work_areas', 'work_goals',
)


def preview(conn):
    digest = sha256()
    for query in DIGEST_ROWS:
        digest.update(query.encode())
        for row in conn.execute(query):
            digest.update(repr(tuple(row)).encode())
    return digest.hexdigest()


def clear(expected):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        if preview(conn) != expected:
            raise ValueError('Work data changed. Review the updated counts before clearing.')
        conn.execute("""UPDATE outreach SET state='cancelled' WHERE state IN ('pending','ready')
            AND (kind='task_load' OR (kind NOT IN ('reply','change_update') AND CAST(reference AS INTEGER) IN
                 (SELECT id FROM wake_jobs WHERE task_id IS NOT NULL)))""")
        conn.execute("""UPDATE outreach SET state='cancelled' WHERE state IN ('pending','ready')
            AND kind='change_update' AND CAST(reference AS INTEGER) IN (SELECT reported_wake_id
                FROM assistant_changes WHERE entity IN ('task','goal','work_block'))""")
        conn.execute("""UPDATE wake_jobs SET state='cancelled',outcome='Work data cleared',task_id=NULL,
            note='Cleared work-related wake',deadline=NULL
            WHERE task_id IS NOT NULL OR kind='task_load'""")
        conn.execute("DELETE FROM assistant_changes WHERE entity IN ('task','goal','work_block')")
        conn.execute("DELETE FROM chat_forms WHERE kind IN ('task','goal')")
        for table in WORK_TABLES:
            conn.execute(f'DELETE FROM {table}')
