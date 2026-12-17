from flask import Blueprint, Response
from werkzeug.exceptions import NotFound, UnprocessableEntity
from http_validation import body
import json
import time
import logging
from pydantic import ValidationError

from agent import llm
from features.chat.schemas import Message, MessageResponse
from features.chat.chat_form_models import FormInput
from features.chat import chat_forms, conversations, messages

router = Blueprint("chat", __name__)
log = logging.getLogger(__name__)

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
    conversation = conversations.resolve()
    before = optional_integer("before_id", 1)
    after = optional_integer("after_id", 0)
    limit = optional_integer("limit", 1, 100) or 50
    if before is not None and after is not None:
        raise UnprocessableEntity(description="Use one message cursor at a time.")
    return messages.page(conversation, before=before, after=after, limit=limit, recent=True)


@router.post('/chat/forms/submit')
@router.post('/chat/forms/discard', defaults={'discard': True})
@body(FormInput)
def submit_form(body, discard=False):
    from agent.turns import lock

    with lock:
        conversation_id = conversations.resolve()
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
    conv_id = conversations.resolve()

    # add user message to table
    try:
        user_message = messages.create(conv_id, "user", message.content, draft=message.form_draft)
    except chat_forms.FormConflict as error:
        return {'detail': str(error)}, 409
    except ValidationError:
        return {'detail': 'Check the draft fields and try again.'}, 422

    # agent response
    def stream():
        yield sse_format(data=json.dumps(user_message), event="accepted")
        
        pieces = []
        forms = []
        # Tool JSON resolves before the final text stream starts.
        # Headers have already been sent, so failures need a terminal SSE event.
        try:
            options = {'form_sink': forms.append} if message.supports_forms else {}
            for piece in llm.message(messages=messages.history(conv_id, user_message['id']), **options):
                if piece:
                    pieces.append(piece)
                    yield sse_format(piece)
            obj = messages.create(conv_id, "assistant", "".join(pieces),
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
