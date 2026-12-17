"""Durable receipts for changes Max makes on its own."""
import json

from database import settings
from database.helpers import _connection


def initialize():
    with _connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS assistant_changes (
            id INTEGER PRIMARY KEY, wake_id INTEGER REFERENCES wake_jobs(id),
            entity TEXT NOT NULL, entity_id TEXT NOT NULL, title TEXT NOT NULL,
            before_value TEXT NOT NULL, after_value TEXT NOT NULL, recorded_at TEXT NOT NULL,
            reported_at TEXT, reported_wake_id INTEGER REFERENCES wake_jobs(id))""")


def record(conn, wake_id, entity, identifier, title, before, after):
    if before == after:
        return None
    change = {'entity': entity, 'id': identifier, 'title': title, 'before': before, 'after': after}
    if wake_id is None:
        return change
    conn.execute("""INSERT INTO assistant_changes
        (wake_id,entity,entity_id,title,before_value,after_value,recorded_at) VALUES(?,?,?,?,?,?,?)""",
        (wake_id, entity, str(identifier), title, json.dumps(before), json.dumps(after), settings.stamp(settings.now_utc())))
    return change


def pending():
    with _connection() as conn:
        return [dict(row) for row in conn.execute("""SELECT * FROM assistant_changes
            WHERE reported_at IS NULL ORDER BY id LIMIT 10""")]


def mark_reported(conn, identifiers, wake_id, when):
    conn.executemany('''UPDATE assistant_changes SET reported_at=?,reported_wake_id=?
        WHERE id=? AND reported_at IS NULL''',
        [(settings.stamp(when), wake_id, identifier) for identifier in identifiers])
