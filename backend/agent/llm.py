"""Claude chat, routine tools, and title generation through the configured gateway."""
import json
import logging
import re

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


def recent_history(messages):
    from database import memory

    # Keep the latest turn intact and use explicit retrieval for older evidence.
    history = []
    remaining = 6000
    for item in reversed(memory.prepare_history(messages[-12:])):
        content = item['content']
        if history and len(content) > remaining:
            break
        history.append({'role': item['role'], 'content': content})
        remaining -= len(content)
    history.reverse()
    while history and history[0]['role'] != 'user':
        history.pop(0)
    return history


def message(messages: list):
    from . import calendar_tools, plan_tools, routine_tools, wake_tools, work_tools
    from database import wakeups
    latest = next((m for m in reversed(messages) if m['role'] == 'user'), {})

    def stream():
        from .turns import lock
        with lock:
            text = latest.get('content', '')
            confirmation = plan_tools.confirmation(latest) or calendar_tools.confirmation(text)
            if confirmation is not None:
                yield confirmation
                return
            history = recent_history(messages)
            system = config.SYSTEM_PROMPT + '\n' + wakeups.local_time()
            if re.fullmatch(r'(?i)(?:hi|hey|hello)(?:[, ]+max)?[!. ]*', text.strip()):
                yield from stream_reply([{'role': 'system', 'content': system}, *history[-1:]])
                return
            prepared = [{'role': 'system', 'content': system + ' ' +
                         'Use load_tools when Max should look up, remember, or change anything, '
                         'including interpreting a short answer to the previous turn. Use routines to recall facts, and plans for transcript search. '
                         'Request related read and write tools together when both are needed. Plain conversation can be answered directly.'},
                        *history]
            reviews = {}
            calendar_reviews = []
            groups = {
                'routines': (routine_tools.TOOLS, routine_tools.instructions),
                'work': (work_tools.TOOLS, lambda: work_tools.CONTEXT),
                'plans': (plan_tools.TOOLS, lambda: plan_tools.CONTEXT),
                'calendar': (calendar_tools.TOOLS, lambda: ''),
                'wakeups': (wake_tools.TOOLS, lambda: wake_tools.CONTEXT),
            }
            catalog = {tool['function']['name']: (group, tool)
                       for group, (group_tools, _) in groups.items()
                       for tool in group_tools
                       if not tool['function']['name'].startswith('decide_')}
            menu = '; '.join(
                group + ': ' + ', '.join(name for name, (owner, _) in catalog.items() if owner == group)
                for group in groups
            )
            loader = {'type': 'function', 'function': {
                'name': 'load_tools',
                'description': 'Enable specific tools by exact name. For one-off reminders and wake-ups, load schedule_wakeup and list_wakeups. For reminder channel or review schedule changes, load set_review_schedule. Load only what the request needs. ' + menu,
                'parameters': {'type': 'object', 'additionalProperties': False, 'required': ['names'],
                               'properties': {'names': {'type': 'array', 'minItems': 1, 'maxItems': 8,
                                                         'items': {'type': 'string'}}}},
            }}
            enabled_groups = set()

            def load(arguments, messages, tools):
                selected = arguments.get('names')
                if (not isinstance(selected, list) or not 1 <= len(selected) <= 8 or
                        not all(isinstance(name, str) and name in catalog for name in selected)):
                    return {'error': 'Choose up to eight exact tool names from the catalog.'}
                for name in dict.fromkeys(selected):
                    group, tool = catalog[name]
                    if tool not in tools:
                        tools.append(tool)
                    if group not in enabled_groups:
                        enabled_groups.add(group)
                        if guidance := groups[group][1]():
                            messages.append({'role': 'system', 'content': guidance})
                return {'loaded': selected}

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
                return routine_tools.execute(name, arguments, config.MODEL, source_message_id=latest.get('id'))

            yield from run_tools(prepared, [loader], dispatch, load_tools=load)
            for plan in reviews.values():
                yield plan_tools.review_text(plan)
            for review in calendar_reviews:
                yield "\n\n" + review
    return stream()


class ToolCallArgumentsError(RuntimeError):
    """An entire tool generation must validate before any local tool executes."""


def run_tools(messages, tools, dispatch, stream_final=True, *, load_tools=None):
    """Resolve complete native tool blocks; stream only final reply text."""
    messages = list(messages)
    tools = list(tools)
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
        native_tools = [dict(name=t['function']['name'], description=t['function']['description'],
                             input_schema=t['function']['parameters']) for t in tools]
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
        for _ in range(10):
            reply, calls = next_turn()
            if not calls:
                return text_content(reply)
            messages.append({'role': 'assistant', 'content': [block.model_dump() for block in reply.content]})
            results = []
            for call in calls:
                arguments = json.dumps(call.input)
                if load_tools and call.name == 'load_tools':
                    result = load_tools(call.input, messages, tools)
                elif any(t['function']['name'] == call.name for t in tools):
                    result = dispatch(call.name, arguments)
                else:
                    result = {'error': 'Tool unavailable in this turn'}
                results.append({'type': 'tool_result', 'tool_use_id': call.id, 'content': json.dumps(result)})
            messages.append({'role': 'user', 'content': results})
        raise RuntimeError('Agent exceeded its routine tool-call budget')

    if not stream_final:
        return resolve()

    def stream():
        if reply := resolve():
            yield reply
            return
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
        yield from stream_reply(final_messages, provider=provider)
    return stream()


def stream_reply(messages, *, provider=None):
    response = complete(messages, provider=provider, max_tokens=1500, stream=True)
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



def create_title(messages: list[Message]) -> str:
    prepared = [{'role': 'system', 'content': config.SYSTEM_PROMPT + '\n' + config.TITLE_GEN_PROMPT}]
    prepared.extend({'role': m['role'], 'content': m['content']} for m in messages)
    prepared.append({'role': 'user', 'content': 'Generate only the conversation title now.'})
    return text_content(complete(prepared))
