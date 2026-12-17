"""Date-bounded SQLite reads for Trends. Calculations live in the reporting service."""
from database.helpers import _connection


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
