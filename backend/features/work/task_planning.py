"""Suggest work times around synced events and accepted task blocks."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from features.calendar import calendar
from database import settings
from features.work import work
from features.work.task_insights import deadline


def suggest(task_id, minutes, days, start_date, earliest, latest, now=None):
    now = now or settings.now_utc()
    zone = ZoneInfo(settings.settings()['timezone'])
    today = now.astimezone(zone).date()
    first = max(start_date or today, today)
    task = work.task(task_id)
    if task['status'] != 'open':
        raise ValueError('Choose an open task')

    hard, soft = (deadline(task, kind, zone) for kind in ('hard', 'soft'))
    start = datetime.combine(first, earliest, zone)
    end = datetime.combine(first + timedelta(days=days - 1), latest, zone)
    if hard:
        end = min(end, hard)
    cache = calendar.connection()
    coverage = 'not_connected'
    if cache['refresh_token']:
        synced = cache['synced_at']
        coverage = 'synced' if synced and datetime.fromisoformat(synced) >= now - timedelta(minutes=10) else 'stale'

    busy = []
    if max(start, now) < end:
        for entry in calendar.items(settings.stamp(max(start, now)), settings.stamp(end)):
            if not entry.get('busy', True):
                continue
            begins, ends = map(datetime.fromisoformat, (entry['starts_at'], entry['ends_at']))
            if entry.get('all_day'):
                begins, ends = (value.replace(tzinfo=zone) for value in (begins, ends))
            busy.append((begins.astimezone(timezone.utc), ends.astimezone(timezone.utc)))
        busy.sort()

    slots = []
    length = timedelta(minutes=minutes)
    for offset in range(days):
        day = first + timedelta(days=offset)
        cursor = max(now, datetime.combine(day, earliest, zone)).astimezone(timezone.utc)
        # Offer clean five-minute start times.
        step = timedelta(minutes=5)
        midnight = cursor.replace(hour=0, minute=0, second=0, microsecond=0)
        cursor = midnight + ((cursor - midnight + step - timedelta(microseconds=1)) // step) * step
        stop = min(end, datetime.combine(day, latest, zone)).astimezone(timezone.utc)
        day_slots = []
        for busy_start, busy_end in [*busy, (stop, stop)]:
            if busy_end <= cursor and busy_start < stop:
                continue
            free_until = min(stop, busy_start)
            if cursor + length <= free_until:
                finishes = cursor + length
                day_slots.append({'starts_at': cursor.astimezone(zone).isoformat(),
                                  'ends_at': finishes.astimezone(zone).isoformat(),
                                  'meets_soft_deadline': None if soft is None else finishes <= soft})
                if len(day_slots) == 2:
                    break
            cursor = max(cursor, busy_end)
            if cursor + length > stop:
                break
        slots.extend(day_slots)
    slots.sort(key=lambda slot: (slot['meets_soft_deadline'] is False,
                                 slot['starts_at'][:10], slot['starts_at']))
    return {'task_id': task_id, 'title': task['title'], 'area': task['area'],
            'timezone': zone.key, 'calendar_coverage': coverage, 'calendar_synced_at': cache['synced_at'],
            'window': {'start_date': first.isoformat(), 'days': days,
                       'earliest': earliest.isoformat(), 'latest': latest.isoformat()},
            'slots': slots[:8]}
