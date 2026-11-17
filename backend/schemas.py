from pydantic import BaseModel
from typing import Optional
from chat_form_models import FormInput

class Conversation(BaseModel):
    conversation_id: int
    title: str
    created_at: str
    updated_at: str

class ConversationList(BaseModel):
    conversations: list[Conversation]
    count: int

class Message(BaseModel):
    conversation: Conversation | None = None
    content: str
    supports_forms: bool = False
    form_draft: FormInput | None = None

class MessageResponse(BaseModel):
    conversation_id: int
    id: int
    role: str
    content: str
    created_at: str
    source: str = "unknown"
    reply_to_id: int | None = None
    form: dict | None = None
