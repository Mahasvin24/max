"""Report recorded outcomes. Missing observations remain distinguishable."""
from datetime import timedelta
from zoneinfo import ZoneInfo

from . import routines
from .helpers import _connection


def initialize():
    with _connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS routine_baselines (
            habit_id INTEGER PRIMARY KEY REFERENCES routine_habits(id),
            percent INTEGER NOT NULL CHECK(percent BETWEEN 0 AND 100))""")


def set_baseline(habit_id, percent):
    with _connection() as conn:
        if not conn.execute('SELECT 1 FROM routine_habits WHERE id=?', (habit_id,)).fetchone():
            raise ValueError('Habit not found')
        conn.execute("""INSERT INTO routine_baselines VALUES(?,?)
            ON CONFLICT(habit_id) DO UPDATE SET percent=excluded.percent""", (habit_id, percent))
    return {'habit_id': habit_id, 'percent': percent}


def report(now=None):
    now = now or routines.now_utc()
    today = now.astimezone(ZoneInfo(routines.settings()['timezone'])).date()
    with _connection() as conn:
        goals = [dict(row) for row in conn.execute('SELECT id,title,status,target_date FROM work_goals ORDER BY id DESC')]
        for goal in goals:
            goal['tasks'] = [dict(row) for row in conn.execute("""SELECT t.id,t.title,t.status,t.due_date,t.due_at,
                t.completed_on,t.completed_at,m.task_id IS NOT NULL AS milestone
                FROM work_tasks t LEFT JOIN goal_milestones m ON m.task_id=t.id
                WHERE goal_id=? ORDER BY t.id""", (goal['id'],))]
        standalone = [dict(row) for row in conn.execute("""SELECT id,title,status,due_date,due_at,completed_on,completed_at
            FROM work_tasks WHERE goal_id IS NULL ORDER BY id DESC""")]
        habits = [dict(row) for row in conn.execute("""SELECT h.id,h.name,b.percent AS baseline
            FROM routine_habits h LEFT JOIN routine_baselines b ON h.id=b.habit_id
            WHERE h.archived=0 ORDER BY h.id""")]
        _add_legacy_windows(conn, habits, today)
    return {'goals': goals, 'standalone_tasks': standalone, 'routines': habits}


def _add_legacy_windows(conn, habits, today):
    """Retain the original denominator for /progress and scheduled reviews."""
    for habit in habits:
        habit['windows'] = []
        for days in (7, 30):
            start = (today - timedelta(days=days - 1)).isoformat()
            counts = dict(conn.execute("""SELECT status,count(*) FROM routine_occurrences
                WHERE habit_id=? AND day BETWEEN ? AND ? GROUP BY status""",
                (habit['id'], start, today.isoformat())).fetchall())
            completed = counts.get('completed', 0)
            recorded = completed + counts.get('missed', 0) + counts.get('skipped', 0)
            rate = round(100 * completed / recorded, 1) if recorded else None
            baseline = habit['baseline']
            comparison = None if rate is None or baseline is None else ('below' if rate < baseline else 'within')
            habit['windows'].append({'days': days, 'completed': completed, 'recorded': recorded,
                                     'unknown': counts.get('pending', 0), 'percent': rate,
                                     'baseline_comparison': comparison})
