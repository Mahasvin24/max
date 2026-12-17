from pydantic import BaseModel
from features.chat.chat_form_models import FormInput

class Message(BaseModel):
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
