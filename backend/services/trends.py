"""Compute Trends from recorded evidence and expose the rows behind each count."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from database import routines, trend_records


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
    end = (now or routines.now_utc()).astimezone(zone).date()
    start = end - timedelta(days=days - 1)
    habit_id, habits, goals, occurrences, activity, current = trend_records.read(
        start.isoformat(), end.isoformat(),
        datetime.combine(start, time(), zone).isoformat(),
        datetime.combine(end + timedelta(days=1), time(), zone).isoformat(), habit_id, goal_id)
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
        week = (day - timedelta(days=day.weekday())).isoformat()
        weeks.setdefault(week, {'week': week, 'completions': 0, 'reopenings': 0, 'records': []})
    for row in activity:
        if goal_id is not None and row['goal_id'] != goal_id:
            continue
        if row['reported_date']:
            day = date.fromisoformat(row['reported_date'])
        else:
            instant = datetime.fromisoformat(row['reported_at'] or row['recorded_at'])
            day = instant.astimezone(zone).date()
        week = (day - timedelta(days=day.weekday())).isoformat()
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
            'weeks': list(weeks.values()), 'current_tasks': current}
