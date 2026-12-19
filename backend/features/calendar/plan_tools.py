"""Plan proposals and shared progress queries for foreground chat."""
import re

from pydantic import Field

from features.calendar import plans
from features.work import progress, work
from features.calendar.plan_models import Draft, Revision
from features.work.work_models import WorkInput


class PlanID(WorkInput):
    plan_id: int = Field(gt=0)


class PlanRevision(Revision, PlanID):
    pass


DEFINITIONS = {
    'list_plans': (WorkInput, 'List saved drafts and confirmed plans.'),
    'show_plan': (PlanID, 'Show the exact saved version so the user can review it.'),
    'propose_plan': (Draft, 'Save a draft proposal for review. Goals are areas. For milestones use one goal, ordered independent integer weight percentages totaling 100. For changes include every existing milestone with existing_task_id, title, goal_id and weight in desired order, plus new ones. Read get_progress first. For rescheduling, use task_changes for deadlines and replaces_block_id on the new time block. This does not commit work.'),
    'revise_plan': (PlanRevision, 'Replace the current draft with a new version and show it.'),
    'get_progress': (WorkInput, 'Read current goal, milestone and task outcomes.'),
}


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
        return {'error': 'Unknown plan tool'}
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
    labels = {'weight': 'weight (%)', 'existing_task_id': 'existing milestone', 'target_date': 'target date', 'due_date': 'hard deadline', 'due_at': 'hard deadline time',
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
            if item.get('effective_area') is not None:
                item = item | {'area': item['effective_area']}
            if item.get('existing_task_id'):
                lines.append(f"- Revise milestone · {fields(item)}")
            elif 'id' in item:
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
