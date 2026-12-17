"""User-evidenced memories and recent-chat lookup."""
from typing import Literal

from pydantic import AwareDatetime, Field

from features.chat import memory
from features.work.work_models import WorkInput


class Search(WorkInput):
    query: str = Field(min_length=1, max_length=200)


class Remember(WorkInput):
    fact: str = Field(min_length=1, max_length=500)
    topic: str = Field(min_length=1, max_length=120)
    kind: Literal['short_term', 'long_term']
    expires_at: AwareDatetime | None = None
    memory_id: int | None = Field(default=None, gt=0)
    user_message_id: int | None = Field(default=None, gt=0)


class Forget(WorkInput):
    memory_id: int = Field(gt=0)


DEFINITIONS = {
    'search_memory': (Search, 'Search saved temporary and lasting user facts.'),
    'search_transcript': (Search, 'Search unredacted messages in the last 24 hours of the shared chat.'),
    'remember_context': (Remember, 'Save a user-stated fact. Use short_term with an expiry for temporary context, long_term for durable preferences. Correct a prior memory by memory_id.'),
    'forget_context': (Forget, 'Remove a saved memory and suppress its source from model recall when the user asks to forget it.'),
}


def execute(name, arguments, source=None, *, background=False):
    try:
        value = DEFINITIONS[name][0].model_validate_json(arguments)
        if name == 'search_memory':
            return memory.for_agent(value.query)
        if name == 'search_transcript':
            return memory.search_transcript(value.query)
        if name == 'forget_context':
            if background:
                raise ValueError('Forgetting a saved fact requires a user request')
            return memory.forget(value.memory_id)
        return memory.save(value.model_dump(), value.memory_id, source_message_id=value.user_message_id or source)
    except ValueError as error:
        return {'error': str(error)}
