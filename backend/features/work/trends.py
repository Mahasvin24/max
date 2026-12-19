"""Read-only task activity and deadlines with goal-scoped history."""
from collections import Counter
from datetime import datetime, timedelta, time, timezone
from database import settings
from features.calendar import calendar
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
        dashboard = None
        if goal_id is None:
            dashboard = _dashboard(conn, start, end, bounds, now, zone, days, activity, current, history)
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
            'dashboard': dashboard, 'goals': goals, 'weeks': list(weeks.values()), 'current_tasks': current, 'task_insights': insights}


def _dashboard(conn, start, end, bounds, now, zone, days, activity, current, history):
    """Daily bins use the account timezone. Count scheduled time independently of attendance."""
    previous_end = datetime.combine(start, time(), zone)
    previous_start = start - timedelta(days=days)
    previous_bounds = (previous_start.isoformat(), (start - timedelta(days=1)).isoformat(),
                       datetime.combine(previous_start, time(), zone).isoformat(), bounds[2])
    previous, _, _ = trend_records.task_records(conn, *previous_bounds, None)
    outcomes = Counter(outcome for _, kind, outcome in task_insights.deadline_outcomes(
        history, previous_start, previous_end, zone, None, None) if kind == 'hard')
    counts = Counter((task_insights.activity_day(item, zone), item['action']) for item in activity)
    upcoming = Counter()
    for task in current:
        if task['status'] == 'open' and (due := task_insights.deadline(task, 'hard', zone)) and due >= now:
            upcoming[due.astimezone(zone).date()] += 1
    first, last = (settings.stamp(datetime.fromisoformat(x)) for x in bounds[2:])
    scheduled = [(e['starts_at'], e['ends_at']) for e in calendar.items(first, last)
                 if e['kind'] == 'event' and not e['all_day']]
    scheduled.extend(conn.execute("""SELECT starts_at,ends_at FROM work_blocks
        WHERE julianday(starts_at)<julianday(?) AND julianday(ends_at)>julianday(?)""", (last, first)))
    spans = [(datetime.fromisoformat(a).astimezone(timezone.utc), datetime.fromisoformat(b).astimezone(timezone.utc))
             for a, b in scheduled]
    daily = []
    for index in range(days):
        day = start + timedelta(days=index)
        future = end + timedelta(days=index)
        lo = datetime.combine(day, time(), zone).astimezone(timezone.utc)
        hi = datetime.combine(day + timedelta(days=1), time(), zone).astimezone(timezone.utc)
        seconds = sum(max(0, (min(b, hi) - max(a, lo)).total_seconds()) for a, b in spans)
        daily.append(dict(day=day.isoformat(), created=counts[day, 'created'], completed=counts[day, 'complete'],
                          hours=round(seconds / 3600, 2), future=future.isoformat(), deadlines=upcoming[future]))
    goals = [dict(r) for r in conn.execute("""SELECT g.id,g.title,
        CASE WHEN sum(t.milestone_weight)=100 THEN
        sum(CASE WHEN t.status='done' THEN t.milestone_weight ELSE 0 END) END AS percent
        FROM work_goals g LEFT JOIN work_tasks t ON t.goal_id=g.id
        WHERE g.status='active' GROUP BY g.id ORDER BY g.title""")]
    return dict(daily=daily, goals=goals, previous_completed=sum(r['action']=='complete' for r in previous),
                previous_on_time=outcomes['on_time'], previous_missed=outcomes['missed'])
