"""Date-bounded SQLite reads for Trends. Calculations live in the reporting service."""
from .helpers import _connection


def task_records(conn, start, end, start_at, end_at, goal_id):
    # The value at the time of the change survives later categorization or deadline edits.
    fields = ','.join(f"""(
        SELECT json_extract(previous.changes,'$.{key}.after') FROM work_history previous
        WHERE previous.entity_type='task' AND previous.entity_id=t.id AND previous.id<=h.id
          AND json_type(previous.changes,'$.{key}') IS NOT NULL
        ORDER BY previous.id DESC LIMIT 1
    ) AS {key}""" for key in ('goal_id', 'area', 'due_date', 'due_at', 'soft_due_date', 'soft_due_at'))
    activity = [dict(row) for row in conn.execute(f"""
        SELECT h.id,h.action,h.recorded_at,h.reported_date,h.reported_at,h.origin,
               t.id AS task_id,t.title,m.task_id IS NOT NULL AS milestone,{fields}
        FROM work_history h JOIN work_tasks t ON h.entity_id=t.id
        LEFT JOIN goal_milestones m ON t.id=m.task_id
        WHERE h.entity_type='task' AND h.action IN ('created','complete','reopen')
          AND ((h.reported_date BETWEEN ? AND ?) OR
               (h.reported_date IS NULL AND julianday(coalesce(h.reported_at,h.recorded_at))>=julianday(?)
                                        AND julianday(coalesce(h.reported_at,h.recorded_at))<julianday(?)))
        ORDER BY h.id
    """, (start, end, start_at, end_at))]
    current = [dict(row) for row in conn.execute("""
        SELECT t.id,t.title,t.status,t.goal_id,t.area,t.due_date,t.due_at,t.soft_due_date,t.soft_due_at,
               m.task_id IS NOT NULL AS milestone
        FROM work_tasks t LEFT JOIN goal_milestones m ON t.id=m.task_id
        WHERE (? IS NULL OR t.goal_id=?) ORDER BY t.id DESC
    """, (goal_id, goal_id))]
    if goal_id is not None:
        activity = [row for row in activity if row['goal_id'] == goal_id]
    deadline_history = conn.execute("""
        SELECT entity_id,action,changes,recorded_at,reported_date,reported_at
        FROM work_history
        WHERE entity_type='task' AND entity_id IN (
            SELECT entity_id FROM work_history WHERE entity_type='task' AND
                coalesce(json_extract(changes,'$.due_date.after'),json_extract(changes,'$.due_at.after'),
                         json_extract(changes,'$.soft_due_date.after'),json_extract(changes,'$.soft_due_at.after'))
                IS NOT NULL)
        ORDER BY entity_id,id
    """).fetchall()
    return activity, current, deadline_history


def read(start, end, start_at, end_at, habit_id, goal_id):
    with _connection() as conn:
        conn.execute('BEGIN')
        habits = [dict(row) for row in conn.execute("""
            SELECT h.id,h.name,b.percent AS baseline, max(h.archived,g.archived) AS archived
            FROM routine_habits h JOIN routine_groups g ON g.id=h.group_id
            LEFT JOIN routine_baselines b ON b.habit_id=h.id ORDER BY h.name,h.id
        """)]
        if habit_id is None:
            habit_id = next((habit['id'] for habit in habits if not habit['archived']),
                            habits[0]['id'] if habits else None)
        goals = [dict(row) for row in conn.execute('SELECT id,title FROM work_goals ORDER BY title,id')]
        occurrences = [dict(row) for row in conn.execute("""
            SELECT id,day,name,status,outcome_source,completed_at,cutoff_at
            FROM routine_occurrences WHERE habit_id=? AND day BETWEEN ? AND ? ORDER BY day
        """, (habit_id, start, end))]
        activity, current, deadline_history = task_records(conn, start, end, start_at, end_at, goal_id)
    return habit_id, habits, goals, occurrences, activity, current, deadline_history
