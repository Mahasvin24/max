"""Weekly scheduled time and observed attendance from Calendar's records."""
from datetime import datetime, timedelta

from database import settings
from database.helpers import _connection
from . import calendar


def report(now=None):
    now = now or settings.now_utc()
    day = now.astimezone(settings.zone()).replace(hour=0, minute=0, second=0, microsecond=0)
    first = day - timedelta(days=day.weekday() + 21)
    last = first + timedelta(weeks=4)
    items = calendar.items(settings.stamp(first), settings.stamp(last))
    with _connection() as conn:
        blocks = conn.execute("""SELECT starts_at, ends_at FROM work_blocks
            WHERE julianday(starts_at)<julianday(?) AND julianday(ends_at)>julianday(?)""",
            (settings.stamp(last), settings.stamp(first))).fetchall()
        attendance = conn.execute("""SELECT a.status, s.starts_at FROM attendance a
            JOIN attendance_event_snapshots s ON s.event_id=a.event_id
            WHERE julianday(s.starts_at)>=julianday(?) AND julianday(s.starts_at)<julianday(?)""",
            (settings.stamp(first), settings.stamp(last))).fetchall()
    events = [item for item in items if item['kind'] == 'event' and not item['all_day']]

    def minutes(rows, start, end):
        total = 0
        for row in rows:
            duration = min(end, datetime.fromisoformat(row['ends_at'])) - max(start, datetime.fromisoformat(row['starts_at']))
            total += max(0, duration.total_seconds())
        return int(total // 60)

    weeks = []
    for index in range(4):
        start = first + timedelta(weeks=index)
        end = start + timedelta(weeks=1)
        counts = {'attended': 0, 'missed': 0, 'unknown': 0}
        for row in attendance:
            instant = datetime.fromisoformat(row['starts_at'])
            if instant.tzinfo is None:
                instant = instant.replace(tzinfo=start.tzinfo)
            if start <= instant < end:
                counts[row['status']] += 1
        weeks.append({'week': start.date().isoformat(), 'work_minutes': minutes(blocks, start, end),
                      'google_minutes': minutes(events, start, end), **counts})
    return {'weeks': weeks}
