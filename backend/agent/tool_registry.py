"""One tool catalog for retrieval, validation, and developer documentation."""
import re
from dataclasses import dataclass

from pydantic import Field
from .tool_reference import REFERENCE
from features.work.work_models import WorkInput
from features.calendar import calendar_tools, plan_tools
from features.chat import memory_tools
from features.wakes import wake_tools
from features.work import work_tools
from features.chat.chat_form_models import FORM_FIELDS

FORMS = {'show_event_form': 'calendar_event', 'show_task_form': 'task', 'show_goal_form': 'goal'}
READ_WORK = {'list_goals', 'list_tasks', 'get_task', 'get_task_trends', 'get_task_workload',
             'find_task_time', 'get_work_history', 'get_goal_trends'}
ALWAYS = {'memory', 'wakes', 'tool search'}
MESSAGE_TOOL_LIMIT = 10
WORD = re.compile(r'[a-z0-9]+')
COMMON = set('a an and at can do for from get i in is it me my of on or the this to use what when with you your'.split())
ALIASES = {'find_task_time':'schedule homework study focus slot free available availability',
           'get_task':'finish finished completed status homework check done',
           'get_task_trends':'late missed deadline trending finished completed adherence',
           'get_goal_trends':'goal milestones progress status objective',
           'list_calendar':'meeting appointment appointment agenda availability busy events',
           'get_calendar_trends':'scheduled time attendance calendar totals hours weekly',
           'propose_plan':'plan project time block schedule reserve milestone milestones weight weights reorder',
           'get_progress':'progress milestone milestones completion percent weights',
           'move_work_block':'reschedule postpone move shift study block',
           'propose_calendar_move':'reschedule postpone move shift meeting appointment',
           'create_tasks':'add save new todo homework assignment task',
           'create_goal':'add save new target objective goal',
           'task_action':'complete done finished re-open reopen cancel',
           'update_task':'change edit fix alter update deadline title area task',
           'list_tasks':'outstanding pending open todo homework tasks',
           'get_work_history':'history changes audit done reopen',
           'list_goals':'objectives priorities projects goals',
           'create_calendar_event':'add book create meeting appointment event',
           'show_goal_form':'goal create form',
           'show_task_form':'task create form todo homework assignment',
           'show_event_form':'event create form'}
DEPENDENCIES = {'get_task':'list_tasks','task_action':'list_tasks','update_task':'list_tasks','update_goal':'list_goals',
                'goal_action':'list_goals','find_task_time':'list_tasks','move_work_block':'list_calendar',
                'propose_calendar_move':'list_calendar','resume_task':'get_task'}


class SearchTools(WorkInput):
    query: str = Field(min_length=1, max_length=250)


@dataclass(frozen=True)
class Tool:
    name: str
    owner: str
    schema: type
    description: str
    background: bool
    effect: str

    @property
    def reference(self):
        return REFERENCE[self.name]

    def definition(self):
        return {'type': 'function', 'function': {'name': self.name, 'description': self.description,
                                                'parameters': self.schema.model_json_schema()}}


def catalog(*, background=False, forms=False):
    entries = {}
    for owner, definitions in (('memory', memory_tools.DEFINITIONS), ('wakes', wake_tools.DEFINITIONS),
                               ('work', work_tools.DEFINITIONS), ('calendar', calendar_tools.DEFINITIONS),
                               ('plans', plan_tools.DEFINITIONS)):
        for name, (schema, description) in definitions.items():
            readable = name.startswith(('list_', 'get_', 'search_', 'find_'))
            permitted = (owner in ('wakes', 'memory') or name in READ_WORK or
                         name in {'list_calendar','get_calendar_trends','move_work_block','propose_calendar_move',
                                  'update_task','update_goal'})
            permitted = permitted and name != 'forget_memory'
            if background and not permitted:
                continue
            effect = 'Read' if readable else 'Change'
            entries[name] = Tool(name, owner, schema, description, permitted, effect)
    if forms:
        for name, kind in FORMS.items():
            entries[name] = Tool(name, 'chat', FORM_FIELDS[kind], f'Open or update a {kind.replace("_", " ")} form; the user submits it.', False, 'Draft')
    entries['search_tools'] = Tool('search_tools', 'tool search', SearchTools,
                                   'Find additional tools by describing the intended action.', True, 'Read')
    if background:
        schema, description = wake_tools.DECISION
        entries['decide_wake'] = Tool('decide_wake', 'wakes', schema, description, True, 'Change')
    return entries


def tokens(value):
    return set(WORD.findall(value.casefold())) - COMMON


def pick(query, entries, *, omit=(), limit=MESSAGE_TOOL_LIMIT):
    words = tokens(query)
    ranked = []
    for item in entries.values():
        if item.owner in ALWAYS or item.name in omit:
            continue
        name_words = tokens(item.name)
        aliases = tokens(ALIASES.get(item.name, ''))
        description = tokens(item.description)
        example = tokens(item.reference.example)
        score = 5 * len(words & name_words) + 3 * len(words & aliases) + len(words & (description | example))
        if score >= 3:
            ranked.append((-score, item.name))
    selected = []
    for _, name in sorted(ranked):
        dependency = DEPENDENCIES.get(name)
        for candidate in (dependency, name):
            if candidate in entries and candidate not in omit and candidate not in selected:
                selected.append(candidate)
        if len(selected) >= limit:
            break
    return selected[:limit]


def initial(query, entries, *, draft_kind=None, limit=MESSAGE_TOOL_LIMIT):
    names = [item.name for item in entries.values() if item.owner in ALWAYS]
    # Keep the open editor available even for follow-ups like "tomorrow at 3".
    editors = [name for name, kind in FORMS.items() if kind == draft_kind and name in entries]
    selected = pick(query, entries, omit=editors, limit=limit - len(editors))
    if 'create_tasks' in selected and 'show_task_form' in entries and 'show_task_form' not in editors:
        editors.append('show_task_form')
        selected = pick(query, entries, omit=editors, limit=limit - len(editors))
    return [entries[name].definition() for name in names + editors + selected]


def widen(arguments, tools, entries):
    values = SearchTools.model_validate(arguments)
    already = {t['function']['name'] for t in tools}
    names = pick(values.query, entries, omit=already, limit=7)
    tools.extend(entries[name].definition() for name in names)
    return {'loaded': names, 'hint': 'Try an action and object, such as reschedule calendar or check goal progress.' if not names else None}
