"""Claude chat, routine tools, and title generation through the configured gateway."""
import json
import logging

from database import model_usage

from anthropic import Anthropic, APIError

import config
from .schemas import Message

# config loads backend/.env before the SDK reads ANTHROPIC_API_KEY / BASE_URL.
client = Anthropic()
MAX_OUTPUT_TOKENS = 1000
log = logging.getLogger(__name__)


def reported_usage(value):
    usage = getattr(value, 'usage', None)
    return usage.model_dump(exclude_none=True) if hasattr(usage, 'model_dump') else {}


def record_usage(streamed, usage):
    try:
        model_usage.record(config.MODEL, streamed, usage)
    except Exception:
        log.exception('Could not record model usage')


def text_content(response):
    return ''.join(block.text for block in response.content if block.type == 'text')


def complete(messages, *, provider=None, max_tokens=MAX_OUTPUT_TOKENS, **kwargs):
    """Separate system instructions for Anthropic's native Messages API."""
    system = '\n'.join(m['content'] for m in messages if m['role'] == 'system')
    history = [m for m in messages if m['role'] != 'system']
    response = (provider or client.with_options(timeout=25, max_retries=2)).messages.create(
        model=config.MODEL, system=system, messages=history,
        max_tokens=max_tokens, **kwargs)
    if not kwargs.get('stream'):
        record_usage(False, reported_usage(response))
    return response


def message(messages: list):
    from .routine_tools import TOOLS, context, execute
    from . import calendar_tools, plan_tools, wake_tools, work_tools
    from database import wakeups
    latest = next((m for m in reversed(messages) if m['role'] == 'user'), {})

    def stream():
        from .turns import lock
        with lock:
            confirmation = plan_tools.confirmation(latest) or calendar_tools.confirmation(latest.get('content', ''))
            if confirmation is not None:
                yield confirmation
                return
            reviews = {}
            calendar_reviews = []
            prepared = [{'role': 'system', 'content': config.SYSTEM_PROMPT + '\n' + wakeups.local_time() + ' ' + context(latest.get('content', '')) + work_tools.CONTEXT + plan_tools.CONTEXT + wake_tools.CONTEXT}]
            from database import memory
            history = memory.prepare_history(messages[-40:])
            prepared.extend({'role': m['role'], 'content': m['content']} for m in history)
            def dispatch(name, arguments):
                if name in wake_tools.DEFINITIONS:
                    return wake_tools.execute(name, arguments, latest.get('id'))
                if name in work_tools.DEFINITIONS:
                    return work_tools.execute(name, arguments, source_message_id=latest.get('id'))
                if name in calendar_tools.DEFINITIONS:
                    result = calendar_tools.execute(name, arguments, latest.get('id'))
                    if 'confirmation_text' in result:
                        calendar_reviews.append(result['confirmation_text'])
                    return result
                if name in plan_tools.DEFINITIONS:
                    result = plan_tools.execute(name, arguments)
                    if 'draft' in result:
                        reviews[result['id']] = result
                    return result
                return execute(name, arguments, config.MODEL, source_message_id=latest.get('id'))
            yield from run_tools(prepared, TOOLS + work_tools.TOOLS + plan_tools.TOOLS + calendar_tools.TOOLS + wake_tools.TOOLS, dispatch, stream_final=True)
            for plan in reviews.values():
                yield plan_tools.review_text(plan)
            for review in calendar_reviews:
                yield "\n\n" + review
    return stream()


class ToolCallArgumentsError(RuntimeError):
    """An entire tool generation must validate before any local tool executes."""


def run_tools(messages, tools, dispatch, stream_final=True):
    """Resolve complete native tool blocks; stream only final reply text."""
    messages = list(messages)
    allowed = {t['function']['name'] for t in tools}
    native_tools = [dict(name=t['function']['name'], description=t['function']['description'],
                         input_schema=t['function']['parameters']) for t in tools]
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
        for attempt in range(2):
            try:
                response = complete(messages, provider=provider, tools=native_tools,
                    tool_choice={'type': 'auto', 'disable_parallel_tool_use': True},
                    max_tokens=1500, stream=False)
                calls = [block for block in response.content if block.type == 'tool_use']
                for call in calls:
                    if not isinstance(call.input, dict) or not call.id:
                        raise ToolCallArgumentsError('Tool arguments must be an object with a valid call ID')
                if response.stop_reason == 'max_tokens':
                    raise ToolCallArgumentsError('Tool generation exceeded its token budget')
                return response, calls
            except (APIError, ToolCallArgumentsError) as error:
                if attempt or not malformed_tool_error(error):
                    raise
                messages.append({'role': 'system', 'content':
                    'The last tool generation could not be parsed and none of its calls were executed. '
                    'Use complete valid JSON objects matching the supplied tool schemas. '
                    'Previous successful tool results remain valid; do not repeat their actions.'})
        raise RuntimeError('Unreachable tool retry state')

    def resolve():
        for _ in range(8):
            reply, calls = next_turn()
            if not calls:
                return text_content(reply)
            messages.append({'role': 'assistant', 'content': [block.model_dump() for block in reply.content]})
            results = []
            for call in calls:
                result = dispatch(call.name, json.dumps(call.input)) if call.name in allowed else {'error': 'Tool unavailable in this turn'}
                results.append({'type': 'tool_result', 'tool_use_id': call.id, 'content': json.dumps(result)})
            messages.append({'role': 'user', 'content': results})
        raise RuntimeError('Agent exceeded its routine tool-call budget')

    if not stream_final:
        return resolve()

    def stream():
        resolve()
        # UCSB's Bedrock gateway cannot disable tools while native tool blocks
        # remain in history. Render the completed exchange as text for this
        # tool-free request, keeping confirmed results and the original roles.
        final_messages = []
        for item in messages:
            content = item['content']
            if isinstance(content, list):
                content = [
                    {'type': 'text', 'text': 'Completed tool exchange (data): ' + json.dumps(block)}
                    if block['type'] in ('tool_use', 'tool_result') else block
                    for block in content]
            final_messages.append({**item, 'content': content})
        final_messages.append({'role': 'system', 'content':
            'Tool use is complete for this turn. Respond naturally using the confirmed tool results, '
            'or ask any outstanding clarification. Do not output tool calls or claim unconfirmed actions.'})
        response = complete(final_messages, provider=provider, max_tokens=1500, stream=True)
        usage = {}
        try:
            received_text = False
            for event in response:
                if event.type == 'message_start':
                    usage.update(reported_usage(event.message))
                elif event.type == 'message_delta':
                    usage.update(reported_usage(event))
                if event.type == 'content_block_delta' and event.delta.type == 'text_delta' and event.delta.text:
                    received_text = True
                    yield event.delta.text
            if not received_text:
                raise RuntimeError('The agent returned an empty final reply')
        finally:
            response.close()
            record_usage(True, usage)
    return stream()


def create_title(messages: list[Message]) -> str:
    prepared = [{'role': 'system', 'content': config.SYSTEM_PROMPT + '\n' + config.TITLE_GEN_PROMPT}]
    prepared.extend({'role': m['role'], 'content': m['content']} for m in messages)
    prepared.append({'role': 'user', 'content': 'Generate only the conversation title now.'})
    return text_content(complete(prepared))
