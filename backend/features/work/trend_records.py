"""Date-bounded SQLite reads for Trends. Calculations live in the reporting service."""
from itertools import chain
from features.work.work_models import area_key


def identify_areas(conn, activity, current):
    areas = [dict(row) for row in conn.execute('SELECT id,name,goal_id,ordinary_key FROM work_areas')]
    by_id = {row['id']: row for row in areas}
    by_goal = {row['goal_id']: row for row in areas if row['goal_id'] is not None}
    ordinary = {row['ordinary_key']: row for row in areas if row['ordinary_key'] is not None}
    for row in chain(activity, current):
        area = by_id.get(row['area_id']) or by_goal.get(row['goal_id'])
        standalone = row.pop('goal_recorded', True) and row['goal_id'] is None
        if area is None and standalone and row['area_id'] is None:
            area = ordinary.get(area_key(row['area'] or 'Inbox'))
        if area:
            row.update(area_id=area['id'], area_name=area['name'], area_goal_id=area['goal_id'],
                       area_group=f"area:{area['id']}")
        else:
            # Retain unresolved activity without attaching it to a task's current area.
            if row['area_id'] is not None:
                key = f"id:{row['area_id']}"
            elif row['goal_id'] is not None:
                key = f"goal:{row['goal_id']}"
            else:
                kind = 'ordinary' if standalone else 'unknown'
                key = f"{kind}:{area_key(row['area']) or ''}"
            row.update(area_name=row['area'], area_goal_id=row['goal_id'], area_group=f'legacy:{key}')


def task_records(conn, start, end, start_at, end_at, goal_id):
    # The value at the time of the change survives later categorization or deadline edits.
    fields = ','.join(f"""(
        SELECT json_extract(previous.changes,'$.{key}.after') FROM work_history previous
        WHERE previous.entity_type='task' AND previous.entity_id=t.id AND previous.id<=h.id
          AND json_type(previous.changes,'$.{key}') IS NOT NULL
        ORDER BY previous.id DESC LIMIT 1
    ) AS {key}""" for key in ('goal_id', 'area_id', 'area', 'due_date', 'due_at', 'soft_due_date', 'soft_due_at'))
    activity = [dict(row) for row in conn.execute(f"""
        SELECT h.id,h.action,h.recorded_at,h.reported_date,h.reported_at,h.origin,
               t.id AS task_id,t.title,m.task_id IS NOT NULL AS milestone,{fields},
               EXISTS(SELECT 1 FROM work_history previous
                      WHERE previous.entity_type='task' AND previous.entity_id=t.id AND previous.id<=h.id
                        AND json_type(previous.changes,'$.goal_id') IS NOT NULL) AS goal_recorded
        FROM work_history h JOIN work_tasks t ON h.entity_id=t.id
        LEFT JOIN goal_milestones m ON t.id=m.task_id
        WHERE h.entity_type='task' AND h.action IN ('created','complete','reopen')
          AND ((h.reported_date BETWEEN ? AND ?) OR
               (h.reported_date IS NULL AND julianday(coalesce(h.reported_at,h.recorded_at))>=julianday(?)
                                        AND julianday(coalesce(h.reported_at,h.recorded_at))<julianday(?)))
        ORDER BY h.id
    """, (start, end, start_at, end_at))]
    current = [dict(row) for row in conn.execute("""
        SELECT t.id,t.title,t.status,t.goal_id,t.area_id,t.area,t.due_date,t.due_at,t.soft_due_date,t.soft_due_at,t.available_on,
               m.task_id IS NOT NULL AS milestone
        FROM work_tasks t LEFT JOIN goal_milestones m ON t.id=m.task_id
        WHERE (? IS NULL OR t.goal_id=?) ORDER BY t.id DESC
    """, (goal_id, goal_id))]
    if goal_id is not None:
        activity = [row for row in activity if row['goal_id'] == goal_id]
    identify_areas(conn, activity, current)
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
