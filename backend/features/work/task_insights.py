"""Task activity, deadline outcomes, and upcoming workload from stored work."""
import json
from collections import Counter
from datetime import date, datetime, time, timedelta
from itertools import groupby
from zoneinfo import ZoneInfo

from database import settings
from features.work import trend_records
from database.helpers import _connection
from features.work.work_models import area_key, deadline_cutoff

WORKLOAD_THRESHOLD = 3


def _deadline_fields(task, kind):
    if kind == 'soft' or not (task['due_date'] or task['due_at']):
        # Historical soft-only tasks used their target as their only deadline.
        return task['soft_due_date'], task['soft_due_at']
    return task['due_date'], task['due_at']


def deadline(task, kind, zone):
    return deadline_cutoff(*_deadline_fields(task, kind), zone)


def monday(day):
    return day - timedelta(days=day.weekday())


def activity_day(row, zone):
    if row['reported_date']:
        return date.fromisoformat(row['reported_date'])
    return datetime.fromisoformat(row['reported_at'] or row['recorded_at']).astimezone(zone).date()


def window(days, now, zone):
    end = now.astimezone(zone).date()
    start = end - timedelta(days=days - 1)
    return start, end, (start.isoformat(), end.isoformat(),
                        datetime.combine(start, time(), zone).isoformat(),
                        datetime.combine(end + timedelta(days=1), time(), zone).isoformat())


def completion_outcome(row, kind, zone):
    target = deadline(row, kind, zone)
    if target is None:
        return None
    if row['reported_date']:
        day = date.fromisoformat(row['reported_date'])
        target_day = target.astimezone(zone).date()
        if day == target_day and _deadline_fields(row, kind)[1]:
            return 'unknown'
        return 'late' if day > target_day else 'on_time'
    completed_at = datetime.fromisoformat(row['reported_at'] or row['recorded_at'])
    return 'late' if completed_at > target else 'on_time'


def deadline_outcomes(history, start, now, zone, area, goal_id):
    """Measure each deadline that was in effect when it passed."""
    for _, rows in groupby(history, key=lambda row: row['entity_id']):
        revisions = list(rows)
        times = [datetime.fromisoformat(row['recorded_at']) for row in revisions]
        status_changes = iter(row for row in revisions if row['action'] in ('complete', 'reopen', 'cancel'))
        next_status = next(status_changes, None)
        state = {'status': 'open', 'due_date': None, 'due_at': None, 'soft_due_date': None, 'soft_due_at': None}
        completion = None
        for row, began, ends in zip(revisions, times, [*times[1:], now]):
            if began >= now:
                break
            for name, change in json.loads(row['changes']).items():
                state[name] = change['after']
            if row is next_status:
                completion = row if row['action'] == 'complete' else None
                next_status = next(status_changes, None)
            if state['status'] == 'cancelled' or (goal_id is not None and state.get('goal_id') != goal_id):
                continue
            if area is not None and area_key(state.get('area')) != area:
                continue
            for kind in ('hard', 'soft'):
                target = deadline(state, kind, zone)
                if target is None or not began <= target < min(ends, now):
                    continue
                day = target.astimezone(zone).date()
                if day < start:
                    continue
                evidence = completion
                if evidence is None and next_status is not None and next_status['action'] == 'complete':
                    if datetime.fromisoformat(next_status['recorded_at']) <= now:
                        evidence = next_status
                outcome = 'missed'
                if evidence is not None:
                    timing = completion_outcome(state | dict(evidence), kind, zone)
                    outcome = 'missed' if timing == 'late' else timing
                yield monday(day).isoformat(), kind, outcome


def summarize(start, end, activity, current, history, now, zone, area=None, goal_id=None):
    areas, weeks = {}, {}
    filter_key = area_key(area)

    def stats():
        return {'created': 0, 'completions': 0,
                'hard': {'on_time': 0, 'late': 0, 'unknown': 0},
                'soft': {'on_time': 0, 'late': 0, 'unknown': 0}}

    def area_stats(row):
        key = row['area_group']
        return areas.setdefault(key, {'area': row['area_name'], 'area_id': row['area_id'],
                                     'goal_id': row['area_goal_id'], 'group_key': key, 'open': 0,
                                     'hard_overdue': 0, 'soft_overdue': 0, 'last_completion': None, **stats()})

    for offset in range((end - start).days + 1):
        week = monday(start + timedelta(days=offset)).isoformat()
        if week not in weeks:
            weeks[week] = {'week': week, **stats(),
                           'hard_due': {'on_time': 0, 'missed': 0, 'unknown': 0},
                           'soft_due': {'on_time': 0, 'missed': 0, 'unknown': 0}}
    for task in current:
        if filter_key is not None and area_key(task['area']) != filter_key:
            continue
        counts = area_stats(task)
        if task['status'] == 'open' and (not task['available_on'] or task['available_on'] <= end.isoformat()):
            counts['open'] += 1
            for kind in ('hard', 'soft'):
                if (target := deadline(task, kind, zone)) and now > target:
                    counts[kind + '_overdue'] += 1
    for row in activity:
        if row['action'] not in ('created', 'complete') or (
                filter_key is not None and area_key(row['area']) != filter_key):
            continue
        day = activity_day(row, zone)
        if not start <= day <= end:
            continue
        counts = area_stats(row)
        week = weeks[monday(day).isoformat()]
        key = 'created' if row['action'] == 'created' else 'completions'
        counts[key] += 1
        week[key] += 1
        if row['action'] == 'complete':
            counts['last_completion'] = max(day.isoformat(), counts['last_completion'] or '')
            for kind in ('hard', 'soft'):
                if outcome := completion_outcome(row, kind, zone):
                    counts[kind][outcome] += 1
                    week[kind][outcome] += 1
    for week, kind, outcome in deadline_outcomes(history, start, now, zone, filter_key, goal_id):
        weeks[week][kind + '_due'][outcome] += 1
    return {'start': start.isoformat(), 'end': end.isoformat(), 'timezone': zone.key,
            'areas': _area_rows(areas.values()),
            'weeks': list(weeks.values())}


def _area_rows(areas):
    ordered = sorted(areas, key=lambda row: (row['area'] is None, area_key(row['area']) or '', row['group_key']))
    labels = Counter(row['area'] for row in ordered)
    # Older clients use the label as the row ID, so reserve even existing labels
    # that happen to contain one of these suffixes.
    used = set(labels)
    for row in ordered:
        name = row['area']
        if labels[name] == 1:
            continue
        if row['goal_id'] is not None:
            suffix = f"Goal {row['goal_id']}"
        else:
            suffix = 'Area' if row['area_id'] is not None else 'Historical'
        label = f"{name or 'No area'} · {suffix}"
        while label in used:
            label += ' · ' + row['group_key']
        used.add(label)
        row['area'] = label
    return ordered


def report(days=30, goal_id=None, area=None, now=None):
    now = now or settings.now_utc()
    zone = ZoneInfo(settings.settings()['timezone'])
    start, end, bounds = window(days, now, zone)
    with _connection() as conn:
        conn.execute('BEGIN')
        activity, current, history = trend_records.task_records(conn, *bounds, goal_id)
    return summarize(start, end, activity, current, history, now, zone, area, goal_id)


def upcoming(conn, now, zone, today, days, area=None):
    end = today + timedelta(days=days)
    filter_key = area_key(area)
    due = []
    for row in conn.execute("""SELECT id,title,area,goal_id,due_date,due_at
                                FROM work_tasks WHERE status='open'"""):
        if filter_key is not None and area_key(row['area']) != filter_key:
            continue
        target = deadline_cutoff(row['due_date'], row['due_at'], zone)
        if target is not None and target >= now:
            day = target.astimezone(zone).date()
            if today <= day < end:
                due.append(dict(row, deadline_kind='hard', day=day.isoformat()))
    return sorted(due, key=lambda row: (deadline_cutoff(row['due_date'], row['due_at'], zone), row['id']))


def workload(days=7, area=None, now=None):
    now = now or settings.now_utc()
    zone = ZoneInfo(settings.settings()['timezone'])
    today = now.astimezone(zone).date()
    with _connection() as conn:
        due = upcoming(conn, now, zone, today, days, area)
    return {'start': today.isoformat(), 'end': (today + timedelta(days=days - 1)).isoformat(),
            'timezone': zone.key, 'daily_counts': {day: sum(row['day'] == day for row in due)
                                                   for day in sorted({row['day'] for row in due})},
            'total_due': len(due), 'items': due[:50]}
