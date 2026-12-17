"""Store provider-reported token counts without storing prompts or replies."""
from .helpers import _connection
from features.work.work import now


def initialize():
    with _connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS model_usage (
            id INTEGER PRIMARY KEY, recorded_at TEXT NOT NULL, model TEXT NOT NULL,
            streamed INTEGER NOT NULL, input_tokens INTEGER, output_tokens INTEGER,
            cache_read_tokens INTEGER, cache_creation_tokens INTEGER)""")


def record(model, streamed, usage):
    if not usage:
        return
    fields = ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')
    with _connection() as conn:
        conn.execute("""INSERT INTO model_usage
            (recorded_at,model,streamed,input_tokens,output_tokens,cache_read_tokens,cache_creation_tokens)
            VALUES(?,?,?,?,?,?,?)""",
            (now(), model, streamed, *(usage.get(field) for field in fields)))


def totals():
    with _connection() as conn:
        return dict(conn.execute("""SELECT count(*) AS requests, sum(input_tokens) AS input_tokens,
            sum(output_tokens) AS output_tokens, sum(cache_read_tokens) AS cache_read_tokens,
            sum(cache_creation_tokens) AS cache_creation_tokens FROM model_usage""").fetchone())
