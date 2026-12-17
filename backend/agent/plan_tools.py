"""Plan proposals and shared progress queries for foreground chat."""
import json
import re
from typing import Literal

from pydantic import Field

from database import delivery, memory, plans, progress, work
from plan_models import Baseline, Draft, Revision
from work_models import WorkInput


class PlanID(WorkInput):
    plan_id: int = Field(gt=0)


class PlanRevision(Revision, PlanID):
    pass


class RoutineBaseline(Baseline):
    habit_id: int = Field(gt=0)


class Search(WorkInput):
    query: str = Field(min_length=1, max_length=200)
    recent: bool = False


class ReviewSettings(WorkInput):
    channel: Literal['app', 'telegram'] | None = None
    morning: str | None = Field(default=None, pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$')
    weekly_day: int | None = Field(default=None, ge=0, le=6)
    weekly_time: str | None = Field(default=None, pattern=r'^(?:[01]\d|2[0-3]):[0-5]\d$')


DEFINITIONS = {
    'list_plans': (WorkInput, 'List saved drafts and confirmed plans.'),
    'show_plan': (PlanID, 'Show the exact saved version so the user can review it.'),
    'propose_plan': (Draft, 'Save a draft proposal for review. For rescheduling, use task_changes for deadlines and replaces_block_id on the new time block. This does not commit work.'),
    'revise_plan': (PlanRevision, 'Replace the current draft with a new version and show it.'),
    'get_progress': (WorkInput, 'Read milestone, task, and routine outcomes and 7/30-day adherence.'),
    'set_routine_baseline': (RoutineBaseline, 'Set a specific habit baseline percentage only after explicit user agreement.'),
    'set_review_schedule': (ReviewSettings, 'On user request, set reminder channel, optional morning clock, or weekly review time. Use local 24-hour clocks, Monday=0. Explicit null disables a review field.'),
    'search_transcript': (Search, 'Search source-backed user messages. Set recent for the past 48 hours.'),
}
TOOLS = [{'type': 'function', 'function': {'name': name, 'description': description,
                                          'parameters': schema.model_json_schema()}}
         for name, (schema, description) in DEFINITIONS.items()]
CONTEXT = '''
When collaboratively planning, use propose_plan or revise_plan. Use show_plan when asked
to review a draft. The system will append the exact saved details and confirmation
phrase. Only that exact user phrase or the app's Confirm action can commit a draft. For an
ambiguous confirmation, show the draft again and ask the user to use the confirmation phrase.
Do not use standalone work tools to commit items from an unconfirmed collaborative draft.
'''


def execute(name, arguments):
    try:
        values = DEFINITIONS[name][0].model_validate_json(arguments)
        if name == 'list_plans':
            return plans.list_plans()
        if name == 'show_plan':
            return plans.get(values.plan_id)
        if name == 'propose_plan':
            return plans.save(values)
        if name == 'revise_plan':
            return plans.save(values.draft, values.plan_id, values.version)
        if name == 'get_progress':
            return progress.report()
        if name == 'set_routine_baseline':
            return progress.set_baseline(values.habit_id, values.percent)
        if name == 'set_review_schedule':
            settings = values.model_dump(exclude_unset=True)
            if 'channel' in settings and settings['channel'] is None:
                raise ValueError('Choose app or telegram')
            return delivery.save_settings(settings)
        return memory.search_transcript(values.query, recent=values.recent)
    except (ValueError, work.WorkNotFound) as error:
        return {'error': str(error)}


def confirmation(latest):
    match = re.fullmatch(r'confirm plan (\d{1,12}) v(\d{1,8})', latest.get('content', '').strip(), re.I)
    if not match:
        return None
    try:
        identifier, version = map(int, match.groups())
        plans.confirm(identifier, version, source_message_id=latest['id'])
        return f'Confirmed plan {identifier} v{version}. The agreed changes are saved.'
    except (ValueError, work.WorkNotFound) as error:
        return f'Could not confirm that plan. {error}'


def review_text(plan):
    draft = plan['draft']
    lines = [f"**{draft['title']} · Plan {plan['id']} v{plan['version']}**"]
    labels = {'target_date': 'target date', 'due_date': 'hard deadline', 'due_at': 'hard deadline time',
              'area': 'area', 'soft_due_date': 'soft deadline', 'soft_due_at': 'soft deadline time',
              'goal_id': 'goal', 'description': 'description', 'notes': 'notes', 'title': 'title'}

    def fields(values):
        return ', '.join(f"{labels[key]} {value if value is not None else '(clear)'}"
                         for key, value in values.items() if key in labels)

    if goal := draft.get('goal'):
        if 'id' in goal:
            lines.append(f"- Update goal {goal['id']} · {fields(goal['changes'])}")
        else:
            lines.append(f"- New goal · {fields(goal)}")
    for key, label in (('tasks', 'New task'), ('milestones', 'New milestone'), ('task_changes', 'Update task')):
        for item in draft.get(key, []):
            if 'id' in item:
                lines.append(f"- {label} {item['id']} · {fields(item['changes'])}")
            else:
                lines.append(f"- {label} · {fields(item)}")
    for block in draft.get('blocks', []):
        task_id = block.get('task_id')
        task = f'task {task_id}' if task_id else draft['tasks'][block['task_index']]['title']
        replacement = f" (replaces work block {block['replaces_block_id']})" if block.get('replaces_block_id') else ''
        lines.append(f"- Work block for {task} · {block['starts_at']} to {block['ends_at']}{replacement}")
    if not plan['accepted_at']:
        lines.append(f"\nTo confirm this version, reply **Confirm plan {plan['id']} v{plan['version']}**.")
    plans.mark_shown(plan['id'], plan['version'])
    return '\n\n' + '\n'.join(lines)
