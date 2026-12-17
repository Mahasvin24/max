"""Application time zone and stable database identity."""
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from zoneinfo import ZoneInfo

from .helpers import _connection


def now_utc():
    return datetime.now(timezone.utc)


def stamp(value):
    return value.astimezone(timezone.utc).isoformat(timespec='milliseconds')


def initialize():
    timezone_name = os.environ.get('MAX_TIMEZONE', 'America/Los_Angeles')
    ZoneInfo(timezone_name)
    with _connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS app_settings (
            id INTEGER PRIMARY KEY CHECK(id=1), timezone TEXT NOT NULL,
            quiet_start TEXT NOT NULL, quiet_end TEXT NOT NULL,
            generation TEXT NOT NULL, created_at TEXT NOT NULL)""")
        conn.execute("INSERT OR IGNORE INTO app_settings VALUES(1,?,'23:00','07:30',?,?)",
                     (timezone_name, uuid4().hex, stamp(now_utc())))


def settings():
    with _connection() as conn:
        return dict(conn.execute('SELECT * FROM app_settings WHERE id=1').fetchone())


def zone():
    return ZoneInfo(settings()['timezone'])


def midnight(now):
    local = now.astimezone(zone())
    return stamp((local + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0))


def quiet(now):
    cfg = settings()
    clock = now.astimezone(ZoneInfo(cfg['timezone'])).strftime('%H:%M')
    start, end = cfg['quiet_start'], cfg['quiet_end']
    return start <= clock < end if start <= end else clock >= start or clock < end
