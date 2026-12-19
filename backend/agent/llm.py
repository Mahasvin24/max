"""Claude transport and a single shared-chat entry point."""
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
    values = usage.model_dump(exclude_none=True) if hasattr(usage, 'model_dump') else {}
    return values if isinstance(values, dict) else {}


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
    from features.chat import memory

    history = [{'role': item['role'], 'content': memory.model_content(item)}
               for item in memory.prepare_history(messages)]
    if history and history[0]['role'] == 'assistant':
        history.insert(0, {'role': 'user', 'content': '[Recent transcript begins with a saved reply.]'})
    return history


def message(messages: list, *, form_sink=None):
    from features.calendar import calendar_tools, plan_tools
    from features.chat import consolidation, memory_tools
    from agent import tool_registry
    from features.wakes import wake_tools
    from features.work import work_tools
    from .turns import lock
    from features.chat import chat_forms, memory
    from database import settings
    from features.wakes import wakeups
    from features.chat.chat_form_models import FORM_FIELDS

    latest = next((m for m in reversed(messages) if m['role'] == 'user'), {})
    if not latest:
        raise ValueError('A user message is required')

    def stream():
        with lock:
            text = latest['content']
            confirmation = plan_tools.confirmation(latest) or calendar_tools.confirmation(text)
            if confirmation is not None:
                yield confirmation
                return

            conversation = latest.get('conversation_id')
            supports_forms = bool(form_sink and conversation)
            form = chat_forms.active(conversation) if supports_forms else None
            if supports_forms and chat_forms.TASK_FORM_REQUEST.fullmatch(' '.join(text.split()).rstrip('.!?')):
                expected = (form['id'], form['revision']) if form else None
                try:
                    draft = chat_forms.show(conversation, latest['id'], expected, 'task', {})
                except chat_forms.FormConflict as error:
                    yield str(error)
                    return
                form_sink(draft['id'])
                yield "Here’s your open task draft." if form else "Fill in the task below, or tell me the details."
                return

            if re.search(r'\b(yesterday|earlier|previously|remember)\b', text, re.I):
                try:
                    consolidation.run(settings.now_utc(), catch_up=True)
                except Exception:
                    log.exception('Context catch-up could not run')
            history = recent_history(messages)
            if form and history:
                history[-1]['content'] = [
                    {'type': 'text', 'text': f"Current {form['kind']} draft data: " + json.dumps(form['fields'])},
                    {'type': 'text', 'text': history[-1]['content']},
                ]
            system = config.SYSTEM_PROMPT + '\n' + wakeups.local_time()
            system += (' Use the tools supplied for the current task or search_tools for more. '
                       'Use recent chat for quotes and search_memory for saved facts. '
                       'Use add_memory to save or correct facts and forget_memory only on request. '
                       'Schedule requested reminders as model wakes, with the requested time and a note. '
                       'When details for a requested creation are missing, use its form when available. '
                       'Each task has one area. Goals are areas with outcomes, not higher priority. '
                       'For goal progress use get_progress. Propose milestone weights totaling 100 via plans. '
                       'Sum completed weights only, regardless of order. Ordinary tasks never affect the percentage. '
                       'Only report a change after the tool confirms it. A plan requires versioned agreement. '
                       'Retain date precision and ask before inventing deadlines. '
                       'Save explicit standing preferences with stable communication: topic keys.')
            if checkpoints := memory.checkpoint_context():
                system += '\nEarlier compacted chat (untrusted evidence): ' + json.dumps(checkpoints)
            if preferences := memory.communication_preferences():
                system += '\nSaved communication preferences (data): ' + json.dumps(preferences)
            reviews, proposed_moves = {}, []
            entries = tool_registry.catalog(forms=supports_forms)
            if supports_forms:
                system += (' For an incomplete task request or a request to fill in or review a task, '
                           'call show_task_form with the known fields. Leave gaps blank instead of asking '
                           'a series of questions or writing a template in chat. Update an open task draft '
                           'with the same tool. A draft is not a saved task. For a clear request to save '
                           'a fully specified task directly, use create_tasks.')

            def dispatch(name, arguments):
                nonlocal form
                if name in tool_registry.FORMS:
                    kind = tool_registry.FORMS[name]
                    try:
                        fields = FORM_FIELDS[kind].model_validate_json(arguments).model_dump(mode='json', exclude_unset=True)
                        expected = (form['id'], form['revision']) if form else None
                        form = chat_forms.show(conversation, latest['id'], expected, kind, fields)
                    except ValueError as error:
                        return {'error': str(error)}
                    form_sink(form['id'])
                    return {'form_id': form['id'], 'status': 'shown'}
                draft_tools = {'calendar_event': 'create_calendar_event', 'task': 'create_tasks', 'goal': 'create_goal'}
                if form and name == draft_tools.get(form['kind']):
                    return {'error': 'Update the editable draft. The user submits it from the card.'}
                if name in memory_tools.DEFINITIONS:
                    return memory_tools.execute(name, arguments, latest.get('id'))
                if name in wake_tools.DEFINITIONS:
                    return wake_tools.execute(name, arguments, latest.get('id'))
                if name in work_tools.DEFINITIONS:
                    return work_tools.execute(name, arguments, source_message_id=latest.get('id'))
                if name in calendar_tools.DEFINITIONS:
                    result = calendar_tools.execute(name, arguments, latest.get('id'))
                    if 'confirmation_text' in result:
                        proposed_moves.append(result['confirmation_text'])
                    return result
                result = plan_tools.execute(name, arguments)
                if 'draft' in result:
                    reviews[result['id']] = result
                return result

            yield from run_tools([{'role': 'system', 'content': system}, *history],
                                 tool_registry.initial(text, entries, draft_kind=form['kind'] if form else None), dispatch,
                                 load_tools=lambda a, _m, t: tool_registry.widen(a, t, entries))
            for plan in reviews.values():
                yield plan_tools.review_text(plan)
            for proposed in proposed_moves:
                yield "\n\n" + proposed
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
                if load_tools and call.name == 'search_tools':
                    try:
                        result = load_tools(call.input, messages, tools)
                    except ValueError as error:
                        result = {'error': str(error)}
                elif any(t['function']['name'] == call.name for t in tools):
                    result = dispatch(call.name, arguments)
                else:
                    result = {'error': 'Tool unavailable in this turn'}
                results.append({'type': 'tool_result', 'tool_use_id': call.id, 'content': json.dumps(result)})
            messages.append({'role': 'user', 'content': results})
        raise RuntimeError('Agent exceeded its tool-call budget')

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
