"""Initialize the shared chat tables before feature tables reference them."""
from features.chat.conversations import _create_conversations_table
from features.chat.messages import _create_messages_table
from .helpers import _connection


def create_tables():
    with _connection() as conn:
        _create_conversations_table(conn)
        _create_messages_table(conn)
