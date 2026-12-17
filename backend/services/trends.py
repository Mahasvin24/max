"""Compute Trends from recorded evidence and expose the rows behind each count."""
from datetime import timedelta
from zoneinfo import ZoneInfo

from database import routines, trend_records
from services import task_insights


def routine_outcome(record):
    if record is None:
        return 'untracked'
    return {
        'completed': 'completed',
        'pending': 'unknown',
        'missed': 'cutoff_elapsed',
        'skipped': {'archive': 'archived', 'explicit_skip': 'skipped'}.get(
            record['outcome_source'], 'legacy_skip'),
    }[record['status']]


def report(days, habit_id=None, goal_id=None, now=None):
    zone = ZoneInfo(routines.settings()['timezone'])
    now = now or routines.now_utc()
    start, end, bounds = task_insights.window(days, now, zone)
    habit_id, habits, goals, occurrences, activity, current, history = trend_records.read(
        *bounds, habit_id, goal_id)
    selected = next((habit for habit in habits if habit['id'] == habit_id), None)
    by_day = {row['day']: row for row in occurrences}
    routine_days = []
    weeks = {}
    for offset in range(days):
        day = start + timedelta(days=offset)
        key = day.isoformat()
        occurrence = by_day.get(key)
        if selected is not None:
            routine_days.append({'day': key, 'outcome': routine_outcome(occurrence), 'record': occurrence})
        week = task_insights.monday(day).isoformat()
        weeks.setdefault(week, {'week': week, 'completions': 0, 'reopenings': 0, 'records': []})
    for row in activity:
        if row['action'] == 'created':
            continue
        day = task_insights.activity_day(row, zone)
        week = task_insights.monday(day).isoformat()
        bucket = weeks.get(week)
        if bucket is None or not start <= day <= end:
            continue
        bucket['completions' if row['action'] == 'complete' else 'reopenings'] += 1
        bucket['records'].append(dict(row, day=day.isoformat()))
    for bucket in weeks.values():
        bucket['records'].sort(key=lambda row: (row['day'], row['id']), reverse=True)
    completed = sum(day['outcome'] == 'completed' for day in routine_days)
    recorded = completed + sum(day['outcome'] == 'skipped' for day in routine_days)
    return {'start': start.isoformat(), 'end': end.isoformat(), 'timezone': zone.key,
            'habits': habits, 'goals': goals, 'habit': selected, 'routine_days': routine_days,
            'completed': completed, 'recorded': recorded,
            'unknown': sum(day['outcome'] in ('unknown', 'cutoff_elapsed', 'legacy_skip') for day in routine_days),
            'untracked': sum(day['outcome'] == 'untracked' for day in routine_days),
            'weeks': list(weeks.values()), 'current_tasks': current,
            'task_insights': task_insights.summarize(start, end, activity, current, history, now, zone,
                                                   goal_id=goal_id)}
