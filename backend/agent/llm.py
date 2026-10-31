from groq import Groq, APIError
from dotenv import load_dotenv

import config
from .schemas import Message

load_dotenv() # groq key

client = Groq()

MAX_OUTPUT_TOKENS = 1000

""" Streams an agent's response (returns generator) """
def message(messages: list):
    from .routine_tools import TOOLS, context, execute
    latest = next((m for m in reversed(messages) if m["role"] == "user"), {})
    # Still returns raw Groq chunks: the /messages SSE contract is unchanged.
    def stream():
        from .turns import lock
        with lock:
            prepared = [{"role": "system", "content": config.SYSTEM_PROMPT + "\n" + context(latest.get("content", ""))}]
            from database import memory
            history = memory.prepare_history(messages[-40:])
            prepared.extend({"role": m["role"], "content": m["content"]} for m in history)
            yield from run_tools(prepared, TOOLS,
                lambda name, args: execute(name,args,config.MODEL,source_message_id=latest.get('id')),
                stream_final=True)
    return stream()



class ToolCallArgumentsError(RuntimeError):
    """An entire tool generation must validate before any local tool executes."""


def run_tools(messages, tools, dispatch, stream_final=True):
    """Resolve tool turns as complete JSON; stream only the final, tool-free reply."""
    import json
    messages = list(messages)
    allowed = {t['function']['name'] for t in tools}
    provider = client.with_options(timeout=25, max_retries=2)

    def malformed_tool_error(error):
        if isinstance(error, ToolCallArgumentsError):
            return True
        description = error.message.lower()
        body = error.body if isinstance(error.body, dict) else {}
        nested = body.get('error')
        code = body.get('code') or (nested.get('code') if isinstance(nested, dict) else None)
        return code == 'tool_use_failed' or ('tool' in description and ('json' in description or 'failed to call' in description))

    def next_turn():
        # Retry only a failed generation, never previously executed tool turns.
        for attempt in range(2):
            try:
                response = provider.chat.completions.create(
                    model=config.MODEL, messages=messages, tools=tools,
                    tool_choice="auto", parallel_tool_calls=False, temperature=0,
                    max_completion_tokens=1500, reasoning_effort="low", stream=False)
                reply = response.choices[0].message
                calls = [call.model_dump() for call in reply.tool_calls or []]
                for call in calls:
                    try:
                        arguments = json.loads(call['function']['arguments'])
                    except (ValueError, TypeError, KeyError) as error:
                        raise ToolCallArgumentsError('Tool arguments must be a complete JSON object') from error
                    if not isinstance(arguments, dict) or not call.get('id'):
                        raise ToolCallArgumentsError('Tool arguments must be an object with a valid call ID')
                return reply, calls
            except (APIError, ToolCallArgumentsError) as error:
                if attempt or not malformed_tool_error(error):
                    raise
                messages.append({'role':'system','content':
                    'The last tool generation could not be parsed and none of its calls were executed. '
                    'Use complete valid JSON objects matching the supplied tool schemas. '
                    'Previous successful tool results remain valid; do not repeat their actions.'})
        raise RuntimeError('Unreachable tool retry state')

    def resolve():
        for _ in range(8):
            reply, calls = next_turn()
            if not calls:
                return reply.content
            messages.append({"role":"assistant","content":reply.content,"tool_calls":calls})
            for call in calls:
                name, arguments = call['function']['name'], call['function']['arguments']
                result = dispatch(name, arguments) if name in allowed else {"error":"Tool unavailable in this turn"}
                messages.append({"role":"tool","tool_call_id":call['id'],"content":json.dumps(result)})
        raise RuntimeError("Agent exceeded its routine tool-call budget")

    if not stream_final:
        return resolve()

    def stream():
        resolve()
        # Groq's streaming tool parser can reject malformed JSON mid-response.
        # All side effects have resolved above; this stream has no tool definitions.
        final_messages = messages + [{'role':'system','content':
            'Tool use is complete for this turn. Respond naturally using the confirmed tool results, '
            'or ask any outstanding clarification. Do not output tool calls or claim unconfirmed actions.'}]
        response = provider.chat.completions.create(
            model=config.MODEL, messages=final_messages, temperature=0,
            max_completion_tokens=1500, reasoning_effort="low", stream=True)
        try:
            received_text = False
            for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    received_text = True
                    yield chunk
            if not received_text:
                raise RuntimeError('The agent returned an empty final reply')
        finally:
            response.close()
    return stream()

""" Create titles for conversations. """
def create_title(messages: list[Message]) -> str:
    # Setup w/ system prompt
    messages = [Message(role=m["role"], content=m["content"]) for m in messages]
    sys_msg = Message(role="system", content=config.SYSTEM_PROMPT)
    title_msg = Message(role="system", content=config.TITLE_GEN_PROMPT)
    messages = [sys_msg, title_msg] + messages

    # API
    response = client.chat.completions.create(
        model=config.MODEL,
        messages=messages,
        temperature=0,
        max_completion_tokens=MAX_OUTPUT_TOKENS
    )

    return response.choices[0].message.content
