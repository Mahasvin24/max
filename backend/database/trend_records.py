"""Date-bounded SQLite reads for Trends. Calculations live in the reporting service."""
from .helpers import _connection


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
        activity = [dict(row) for row in conn.execute("""
            SELECT h.id,h.action,h.recorded_at,h.reported_date,h.reported_at,h.origin,
                   t.id AS task_id,t.title,m.task_id IS NOT NULL AS milestone,
                   (SELECT json_extract(link.changes,'$.goal_id.after') FROM work_history link
                    WHERE link.entity_type='task' AND link.entity_id=t.id AND link.id<=h.id
                    AND json_type(link.changes,'$.goal_id') IS NOT NULL
                    ORDER BY link.id DESC LIMIT 1) AS goal_id
            FROM work_history h JOIN work_tasks t ON h.entity_id=t.id
            LEFT JOIN goal_milestones m ON t.id=m.task_id
            WHERE h.entity_type='task' AND h.action IN ('complete','reopen')
              AND ((h.reported_date BETWEEN ? AND ?) OR
                   (h.reported_date IS NULL AND julianday(coalesce(h.reported_at,h.recorded_at))>=julianday(?)
                                            AND julianday(coalesce(h.reported_at,h.recorded_at))<julianday(?)))
            ORDER BY h.id
        """, (start, end, start_at, end_at))]
        current = [dict(row) for row in conn.execute("""
            SELECT t.id,t.title,t.status,t.goal_id,m.task_id IS NOT NULL AS milestone
            FROM work_tasks t LEFT JOIN goal_milestones m ON t.id=m.task_id
            WHERE (? IS NULL OR t.goal_id=?) ORDER BY t.id DESC
        """, (goal_id, goal_id))]
    return habit_id, habits, goals, occurrences, activity, current
