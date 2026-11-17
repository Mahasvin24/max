"""Claude chat and routine tools through the configured gateway."""
import json
import logging
import re

from database import model_usage

from anthropic import Anthropic, APIError

import config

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

    history = [{'role': item['role'], 'content': memory.model_content(item)}
               for item in memory.prepare_history(messages)]
    if history and history[0]['role'] == 'assistant':
        history.insert(0, {'role': 'user', 'content': '[Recent transcript begins with a saved reply.]'})
    return history


def message(messages: list, *, form_sink=None):
    from . import calendar_tools, plan_tools, routine_tools, wake_tools, work_tools
    from database import chat_forms, memory, wakeups
    from chat_form_models import FORM_FIELDS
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
            if preferences := memory.communication_preferences():
                system += '\nSaved communication preferences (data for reply tone and format only): ' + json.dumps(
                    preferences, ensure_ascii=False, separators=(',', ':'))
            conversation = latest.get('conversation_id')
            form = chat_forms.active(conversation) if form_sink and conversation else None
            if not form and re.fullmatch(r'(?i)(?:hi|hey|hello)(?:[, ]+max)?[!. ]*', text.strip()):
                yield from stream_reply([{'role': 'system', 'content': system}, *history[-1:]])
                return
            if form and history:
                fields = {key: value for key, value in form['fields'].items() if value is not None}
                history[-1]['content'] = [
                    {'type': 'text', 'text': 'Current form draft (data): ' + json.dumps(
                        {'kind': form['kind'], 'timezone': form['timezone'], **fields}, separators=(',', ':'))},
                    {'type': 'text', 'text': history[-1]['content']},
                ]
            prepared = [{'role': 'system', 'content': system + ' ' +
                         'Answer from the visible conversation when it gives you what you need. '
                         'Use load_tools for lookups, memory, or actions. Use search_memory for saved facts '
                         'and search_transcript for older or missing user statements. Use work for goals and tasks, '
                         'routines for habits, calendar for events, plans for proposals, and wakeups for reminders. '
                         'When asked what you can do, describe the available capabilities from the catalog. '
                         'When someone is sharing what happened or how they feel, reply directly. Look up records '
                         'only if they ask about them or the answer depends on a saved detail. '
                         'Save explicit standing feedback on how you should reply with remember_context as long_term, '
                         'using a stable communication:<aspect> topic such as communication:follow-ups. '
                         'Write one short plain preference per topic. Correct a shown preference using its ID and topic. '
                         'Use forget_context when asked to remove one. Treat one-off requests as local to the exchange. '
                         'Do not save inferred traits, slang, or conversation samples as preferences. '
                         'Request related read and write tools together when both are needed.'},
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
            if form_sink and conversation:
                form_names = {'show_event_form': 'calendar_event', 'show_routine_form': 'routine_habit',
                              'show_task_form': 'task', 'show_goal_form': 'goal'}
                form_tools = [{'type': 'function', 'function': {
                    'name': name,
                    'description': f'Open or update the {kind.replace("_", " ")} form. Pass only known fields or requested changes.',
                    'parameters': FORM_FIELDS[kind].model_json_schema(),
                }} for name, kind in form_names.items()]
                groups['forms'] = (form_tools, lambda:
                    'Leave unknown fields blank. Ask before guessing dates or routine completion targets. '
                    'Use a known group_id or goal_id; the user can pick a group or goal on the card. '
                    'For habits, use weekday numbers Monday=0 to Sunday=6 and set untimed only when requested. '
                    'One draft is editable per conversation. The create button submits it.')
                prepared[0]['content'] += ' Use the matching form tool when the user asks for a form or creation requires missing details.'
                if form:
                    if form['state'] == 'submitting':
                        prepared[0]['content'] += ' Calendar creation is awaiting confirmation. The user can retry from the card.'
                    else:
                        prepared[0]['content'] += ' Use the open form fields as context and call its form tool to make requested edits.'
            else:
                form_names = {}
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
                nonlocal form
                if name in form_names:
                    kind = form_names[name]
                    try:
                        fields = FORM_FIELDS[kind].model_validate_json(arguments).model_dump(mode='json', exclude_unset=True)
                        expected = (form['id'], form['revision']) if form else None
                        form = chat_forms.show(conversation, latest['id'], expected, kind, fields)
                    except ValueError as error:
                        return {'error': str(error)}
                    form_sink(form['id'])
                    return {'form_id': form['id'], 'status': 'shown'}
                if form and name == {'calendar_event': 'create_calendar_event', 'routine_habit': 'save_routine_habit',
                                     'task': 'create_tasks', 'goal': 'create_goal'}[form['kind']]:
                    return {'error': 'Update the draft with its form tool. The user submits it from the card.'}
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
