"""Read-only task activity and deadlines with goal-scoped history."""
from database import settings
from features.work import trend_records
from database.helpers import _connection
from features.work import task_insights


def report(days, goal_id=None, now=None):
    zone = settings.zone()
    now = now or settings.now_utc()
    start, end, bounds = task_insights.window(days, now, zone)
    with _connection() as conn:
        conn.execute('BEGIN')
        goals = [dict(row) for row in conn.execute('SELECT id,title FROM work_goals ORDER BY title,id')]
        activity, current, history = trend_records.task_records(conn, *bounds, goal_id)
    insights = task_insights.summarize(start, end, activity, current, history, now, zone, goal_id=goal_id)
    weeks = {w['week']: {'week': w['week'], 'completions': 0, 'reopenings': 0, 'records': []}
             for w in insights['weeks']}
    for row in activity:
        if row['action'] in ('complete', 'reopen'):
            day = task_insights.activity_day(row, zone)
            week = weeks[task_insights.monday(day).isoformat()]
            week['completions' if row['action'] == 'complete' else 'reopenings'] += 1
            week['records'].append(dict(row, day=day.isoformat()))
    for week in weeks.values():
        week['records'].sort(key=lambda row: (row['day'], row['id']), reverse=True)
    return {'start': insights['start'], 'end': insights['end'], 'timezone': zone.key,
            'goals': goals, 'weeks': list(weeks.values()), 'current_tasks': current, 'task_insights': insights}
