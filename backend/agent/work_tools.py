"""Foreground work tools. Background turns deliberately do not receive these."""
from pydantic import Field, ValidationError
from database import work
from work_models import (WorkInput, WorkQuery, HistoryQuery, GoalCreate, GoalPatch,
                         TaskCreate, TaskPatch, GoalAction, TaskAction)


class GoalList(WorkQuery):
    pass


class TaskBatch(WorkInput):
    tasks: list[TaskCreate] = Field(min_length=1,max_length=20)


class EditGoal(GoalPatch):
    goal_id: int = Field(gt=0)


class EditTask(TaskPatch):
    task_id: int = Field(gt=0)


class ActGoal(GoalAction):
    goal_id: int = Field(gt=0)


class ActTask(TaskAction):
    task_id: int = Field(gt=0)


DEFINITIONS = {
    'list_goals': (GoalList,'Retrieve durable user goals across all conversations. Default active; status=all includes completed/archived. Search title/description with query. Read before edits or potentially duplicate creation. Do not supply goal_id.'),
    'list_tasks': (WorkQuery,'Retrieve durable tasks across conversations. Default open; status=all includes done/cancelled. goal_id selects a goal; goal_id="none" selects standalone tasks. Search titles/notes with query. Follow limit/offset pagination.'),
    'get_work_history': (HistoryQuery,'Read source-backed changes and reported completion dates for a goal or task. History is not proof of current completion after a later reopening.'),
    'create_goal': (GoalCreate,'Save an explicitly requested or user-agreed goal. Assistant suggestions are not agreement. Query existing goals first. Preserve date-only target_date; leave an unspecified target unset.'),
    'create_tasks': (TaskBatch,'Save 1–20 explicitly requested or user-agreed tasks atomically. Assistant suggestions are not agreement. Query existing tasks first. Tasks can be standalone or linked to a known goal_id. Use due_date for a date only or timezone-aware due_at for an exact deadline, never both. No automatic reminders are scheduled.'),
    'update_goal': (EditGoal,'Edit a known goal only as requested/agreed by the user. Read its ID first. Supply only changed fields; null target_date clears it. Never silently change a goal because progress slipped.'),
    'update_task': (EditTask,'Edit a known task as requested/agreed. Read its ID first. Supply only changed fields; goal_id=null unassigns. To switch deadline precision explicitly clear the other deadline field. This does not schedule reminders.'),
    'goal_action': (ActGoal,'Record an explicitly reported goal completion, reopening, or archive. Closing a goal never changes its tasks. Preserve reported_date or timezone-aware reported_at if supplied; never infer completion.'),
    'task_action': (ActTask,'Record explicitly reported completion, reopening, or cancellation of a known task. User reports are trusted. Preserve a reported date/time separately from recording time; use reported_date for yesterday without an exact time. Never infer completion from silence or a passed deadline.'),
}
TOOLS = [{'type':'function','function':{'name':name,'description':description,'parameters':schema.model_json_schema()}}
         for name,(schema,description) in DEFINITIONS.items()]

CONTEXT = '''
You also share persistent goals and one-off tasks across conversations. Use work tools to inspect,
create, edit, or report them; these are separate from recurring routines and free-form memory.
Before edits or potentially duplicate creation, query current goals/tasks and reuse their IDs.
Ask if several records match. Follow pagination when needed; do not treat one page as all records.
Only explicit user requests and user-agreed commitments may be saved. Your own suggestions remain
conversation until accepted. Do not create records merely because you proposed a plan or task.
Do not silently change goals. Do not save goals/tasks as duplicate remember_context facts.
A date-only deadline has no invented hour. Interpret relative dates using the current routine
context timezone; ask when AM/PM or another meaningful ambiguity is unresolved. Leave unspecified
deadlines unset rather than demanding one. Trust reported outcomes and when they happened; retain
date-only completion precision. Silence or an elapsed deadline does not mean completed or missed.
Only claim success after a tool succeeds. This milestone records work but does not automatically
schedule task reminders, calendar entries or check-ins. Do not promise those capabilities.
'''


def execute(name, arguments, *, source_message_id=None):
    try:
        schema=DEFINITIONS[name][0]
        values=schema.model_validate_json(arguments).model_dump(mode='json',exclude_unset=True)
        source=dict(origin='chat',source_message_id=source_message_id)
        if name=='list_goals': return work.list_records('goal',values)
        if name=='list_tasks': return work.list_records('task',values)
        if name=='get_work_history': return work.history(values)
        if name=='create_goal': return work.create('goal',values,**source)
        if name=='create_tasks': return {'items':work.create_tasks(values['tasks'],**source)}
        if name in ('update_goal','goal_action'):
            identifier=values.pop('goal_id')
            return (work.update if name=='update_goal' else work.act)('goal',identifier,values,**source)
        if name in ('update_task','task_action'):
            identifier=values.pop('task_id')
            return (work.update if name=='update_task' else work.act)('task',identifier,values,**source)
        raise ValueError('Unknown work tool')
    except (ValueError,ValidationError,KeyError) as error:
        return {'error':str(error)}
