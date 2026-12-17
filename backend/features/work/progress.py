"""Current goal, milestone and task progress."""
from database.helpers import _connection


def report():
    with _connection() as conn:
        goals = [dict(row) for row in conn.execute('SELECT id,title,status,target_date FROM work_goals ORDER BY id DESC')]
        for goal in goals:
            goal['tasks'] = [dict(row) for row in conn.execute("""SELECT t.id,t.title,t.status,t.due_date,t.due_at,
                t.completed_on,t.completed_at,m.task_id IS NOT NULL AS milestone
                FROM work_tasks t LEFT JOIN goal_milestones m ON m.task_id=t.id
                WHERE goal_id=? ORDER BY t.id""", (goal['id'],))]
        standalone = [dict(row) for row in conn.execute("""SELECT id,title,status,due_date,due_at,completed_on,completed_at
            FROM work_tasks WHERE goal_id IS NULL ORDER BY id DESC""")]
    return {'goals': goals, 'standalone_tasks': standalone}
