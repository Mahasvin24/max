from flask import Blueprint, Response
from werkzeug.exceptions import NotFound
from http_validation import body, query
import json
import time
import logging

import agent
import database as db
from schemas import Conversation, Message, MessageResponse

router = Blueprint("chat", __name__)
log = logging.getLogger(__name__)

""" List of all conversation ids """
@router.get("/conversations")
def fetch_conversation_history():
    conversations = db.conversations.list_all()
    return {
        "conversations": conversations,
        "count": len(conversations)
    }

""" Delete a conversation """
@router.delete("/conversations")
def delete_conversation():
    conversation_id = query("conversation_id")
    if db.conversations.is_whatsapp(conversation_id):
        raise NotFound()
    db.conversations.delete(conversation_id)
    return {"status": "ok"}

""" Get sequences of messages for a conversation """
@router.get("/messages")
def get_messages_for_conversation():
    conversation_id = query("conversation_id")
    if db.conversations.is_whatsapp(conversation_id):
        raise NotFound()
    return db.messages.list_for_conversation(conversation_id)

""" Send a message and get agent response. """
@router.post("/messages")
@body(Message)
def message_agent(body: Message):
    message = body
    # Create new conversation conversation_id == -1
    conv_id = message.conversation.conversation_id
    is_new = conv_id == -1

    # Route conversations
    if is_new:
        conv_id = agent.system_one.route_to_conversation(message.content)
        is_new = conv_id == -1

    # Create new ID for truly new conversations
    if conv_id == -1:
        convo = db.conversations.create(message.content)
        message.conversation = Conversation(**convo)
        conv_id = message.conversation.conversation_id

    # Invalid conversation id case
    if not db.conversations.exists(conv_id) or db.conversations.is_whatsapp(conv_id):
        raise NotFound(description=f"Conversation {conv_id} not found.")

    # add user message to table
    user_message = db.messages.create(conv_id, "user", message.content)

    from database import memory, proactive
    memory.record_episode(user_message["id"])
    proactive.note_interaction()

    # agent response
    messages = [row for row in db.messages.list_for_conversation(conv_id) if row["id"] <= user_message["id"]]

    def stream(messages):
        yield sse_format(
            data=json.dumps({"conversation_id": conv_id}),
            event="conversation",
        )
        
        pieces = []
        # Tool JSON resolves before the final text stream starts.
        # Headers have already been sent, so failures need a terminal SSE event.
        try:
            for piece in agent.llm.message(messages=messages):
                if piece:
                    pieces.append(piece)
                    yield sse_format(piece)
        except Exception:
            log.exception('Chat reply failed during agent response')
            yield sse_format(json.dumps({'message':
                "Max couldn't finish this reply. Any routine changes already completed were kept. Please try again."}), event='error')
            return

        # add agent message to table
        content = "".join(pieces)
        obj = db.messages.create(conv_id, "assistant", content)

        # create title for new conversations
        if is_new:
            messages = db.messages.list_for_conversation(conv_id)
            try:
                title = agent.llm.create_title(messages=messages)
                db.conversations.update_title(conv_id, title)
            except Exception:
                log.exception('Chat title generation failed; keeping existing title')

        # final return with metadata
        yield sse_format(data=MessageResponse(**obj).model_dump_json(), event="done")

    return Response(stream(messages), mimetype="text/event-stream",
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
