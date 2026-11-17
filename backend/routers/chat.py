from flask import Blueprint, Response
from werkzeug.exceptions import NotFound, UnprocessableEntity
from http_validation import body
import json
import time
import logging
from pydantic import ValidationError

import agent
import database as db
from schemas import Message, MessageResponse
from chat_form_models import FormInput
from database import chat_forms

router = Blueprint("chat", __name__)
log = logging.getLogger(__name__)

@router.get("/conversations")
def fetch_conversation_history():
    conversations = db.conversations.shared_listing()
    return {"conversations": conversations, "count": len(conversations)}


def timeline(identifier=None):
    if (conversation := db.conversations.resolve(identifier)) is None:
        raise NotFound(description="Conversation not found.")
    return conversation


def optional_integer(name, minimum, maximum=None):
    from flask import request

    if name not in request.args:
        return None
    value = request.args.get(name, type=int)
    if value is None or value < minimum or (maximum is not None and value > maximum):
        raise UnprocessableEntity(description=f"Invalid {name}.")
    return value


@router.get("/messages")
def get_messages():

    conversation = timeline(optional_integer("conversation_id", 1))
    before = optional_integer("before_id", 1)
    after = optional_integer("after_id", 0)
    limit = optional_integer("limit", 1, 100)
    if before is not None and after is not None:
        raise UnprocessableEntity(description="Use one message cursor at a time.")
    if limit is None and (before is not None or after is not None):
        limit = 50
    return db.messages.page(conversation, before=before, after=after, limit=limit)


@router.post('/conversations/<int:conversation_id>/forms/submit')
@router.post('/conversations/<int:conversation_id>/forms/discard', defaults={'discard': True})
@body(FormInput)
def submit_form(conversation_id, body, discard=False):
    from agent.turns import lock

    with lock:
        conversation_id = timeline(conversation_id)
        try:
            return chat_forms.discard(conversation_id, body) if discard else chat_forms.submit(conversation_id, body)
        except LookupError:
            raise NotFound() from None
        except chat_forms.FormConflict as error:
            return {'detail': str(error)}, 409
        except chat_forms.CalendarUnavailable as error:
            return {'detail': str(error)}, 503
        except ValidationError:
            return {'detail': 'Check the required fields and try again.'}, 422
        except ValueError as error:
            return {'detail': str(error)}, 422

""" Send a message and get agent response. """
@router.post("/messages")
@body(Message)
def message_agent(body: Message):
    message = body
    conv_id = timeline(message.conversation.conversation_id if message.conversation else None)

    # add user message to table
    try:
        user_message = db.messages.create(conv_id, "user", message.content, draft=message.form_draft)
    except chat_forms.FormConflict as error:
        return {'detail': str(error)}, 409
    except ValidationError:
        return {'detail': 'Check the draft fields and try again.'}, 422

    from database import memory, proactive
    memory.record_episode(user_message["id"])
    proactive.note_interaction()

    # agent response
    def stream():
        yield sse_format(
            data=json.dumps({"conversation_id": conv_id, "message": user_message}),
            event="conversation",
        )
        
        pieces = []
        forms = []
        # Tool JSON resolves before the final text stream starts.
        # Headers have already been sent, so failures need a terminal SSE event.
        try:
            options = {'form_sink': forms.append} if message.supports_forms else {}
            for piece in agent.llm.message(messages=db.messages.history(conv_id, user_message['id']), **options):
                if piece:
                    pieces.append(piece)
                    yield sse_format(piece)
            obj = db.messages.create(conv_id, "assistant", "".join(pieces),
                                     form_id=forms[-1] if forms else None, reply_to_id=user_message['id'])
        except Exception:
            log.exception('Chat reply failed during agent response')
            yield sse_format(json.dumps({'message':
                "Max couldn't finish this reply. Any changes already completed were kept. Please try again."}), event='error')
            return

        # final return with metadata
        yield sse_format(data=MessageResponse(**obj).model_dump_json(exclude_none=True), event="done")

    return Response(stream(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

"""
-----  Helper(s)  -----
"""

def sse_format(data: str = "", event: str | None = None):
    lines = data.split("\n")
    res = "".join(f"data: {line}\n" for line in lines) + "\n"
    if event:
        res = f"event: {event}\n" + res
    time.sleep(0.015)
    return res
