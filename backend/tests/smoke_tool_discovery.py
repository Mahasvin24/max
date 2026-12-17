"""Optional provider probe with synthetic data. Run with PYTHONPATH=backend."""
from anthropic import Anthropic, APIError
import config

DEFINITIONS = [
    {'type': 'tool_search_tool_bm25_20251119', 'name': 'tool_search_tool_bm25'},
    {'name': 'max_probe_lookup', 'description': 'Look up the answer to the synthetic Max test fixture.',
     'defer_loading': True, 'input_schema': {'type': 'object', 'properties': {}, 'additionalProperties': False}},
]
provider = Anthropic(timeout=10, max_retries=0)
history = [{'role': 'user', 'content': 'Use native tool search to discover max_probe_lookup and call it. Do not guess the synthetic fixture result.'}]
discovered = False
try:
    for _ in range(3):
        result = provider.messages.create(model=config.MODEL, messages=history, max_tokens=500, tools=DEFINITIONS)
        print('response block types:', ', '.join(block.type for block in result.content))
        discovered |= any(block.type == 'tool_search_tool_result' for block in result.content)
        history.append({'role': 'assistant', 'content': [block.model_dump(exclude_none=True) for block in result.content]})
        calls = [block for block in result.content if block.type == 'tool_use' and block.name == 'max_probe_lookup']
        if calls:
            history.append({'role': 'user', 'content': [
                {'type': 'tool_result', 'tool_use_id': call.id, 'content': 'Synthetic fixture result is FLINT-ORCHID.'}
                for call in calls]})
            final = provider.messages.create(model=config.MODEL, messages=history, max_tokens=150, tools=DEFINITIONS)
            print('server discovery evidence:', discovered)
            print('synthetic lookup round trip:', any('FLINT-ORCHID' in block.text for block in final.content if block.type == 'text'))
            break
        if result.stop_reason != 'pause_turn':
            print('native discovery did not execute the fixture tool')
            break
except APIError as error:
    body = error.body if isinstance(error.body, dict) else {}
    print('native probe error class:', type(error).__name__)
    print('status:', getattr(error, 'status_code', None), 'code:', body.get('code') or body.get('type'))
    print('tool search request rejected:', 'tool' in str(body).casefold())
