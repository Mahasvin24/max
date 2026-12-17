"""Shared task lookups and foreground-only work mutations."""
from datetime import date, time
from typing import Literal

from pydantic import Field, ValidationError, model_validator
from database import work
from services import task_insights, task_planning
from work_models import (WorkInput, WorkQuery, HistoryQuery, GoalCreate, GoalPatch,
                         TaskBatch, TaskPatch, GoalAction, TaskAction)


class GoalList(WorkQuery):
    pass


class TaskID(WorkInput):
    task_id: int = Field(gt=0)


class TaskTrends(WorkInput):
    days: Literal[7, 30, 90] = 30
    goal_id: int | None = Field(default=None, gt=0)
    area: str | None = Field(default=None, min_length=1, max_length=80)


class Workload(WorkInput):
    days: int = Field(default=7, ge=1, le=30)
    area: str | None = Field(default=None, min_length=1, max_length=80)


class TaskTime(TaskID):
    minutes: int = Field(ge=5, le=480)
    days: int = Field(default=7, ge=1, le=14)
    start_date: date | None = None
    earliest: time = time(9)
    latest: time = time(18)

    @model_validator(mode='after')
    def valid_local_hours(self):
        if self.earliest.tzinfo or self.latest.tzinfo or self.earliest >= self.latest:
            raise ValueError('Use local hours with earliest before latest')
        return self


class EditGoal(GoalPatch):
    goal_id: int = Field(gt=0)


class EditTask(TaskPatch):
    task_id: int = Field(gt=0)


class ActGoal(GoalAction):
    goal_id: int = Field(gt=0)


class ActTask(TaskAction):
    task_id: int = Field(gt=0)


DEFINITIONS = {
    'list_goals': (GoalList,'Retrieve durable user goals across all conversations. Default active; status=all includes completed/archived. Search title/description with query. Read before edits or potentially duplicate creation. Do not supply goal_id or area.'),
    'list_tasks': (WorkQuery,'Retrieve durable tasks across conversations. Default open; status=all includes done/cancelled. Filter by exact area or goal_id; goal_id="none" selects standalone tasks. Search area, action, or notes with query. Follow limit/offset pagination.'),
    'get_task': (TaskID,'Check whether a task by ID is open, completed, or cancelled. Includes area, deadlines and recorded completion. Use list_tasks if the ID is unknown.'),
    'get_task_trends': (TaskTrends,'Read task creation and completion activity, hard and soft deadlines met or missed by due week (hard_due/soft_due), and currently overdue open tasks by area. Can filter by area or goal.'),
    'get_task_workload': (Workload,'Read upcoming dated open tasks and daily counts, including soft targets. Each task appears once at its next deadline. Does not estimate duration.'),
    'find_task_time': (TaskTime,'Suggest time slots for an open task using accepted blocks and synced calendar, before the hard deadline when present. Pass a duration estimate and optionally local date and hour bounds. Slots are provisional if calendar_coverage is not synced. Does not reserve time.'),
    'get_work_history': (HistoryQuery,'Read source-backed changes and reported completion dates for a goal or task. History is not proof of current completion after a later reopening.'),
    'create_goal': (GoalCreate,'Save an explicitly requested or user-agreed goal. Assistant suggestions are not agreement. Query existing goals first. Preserve date-only target_date; leave an unspecified target unset.'),
    'create_tasks': (TaskBatch,'Save 1–20 explicitly requested or user-agreed tasks atomically. Share the area and action (title) separately. Tasks can be standalone or linked to a known goal_id. Hard deadline: due_date or due_at. Soft target: soft_due_date or soft_due_at. Use date-only or a timezone-aware instant for each. For a bounded recurring request, save separately dated occurrences.'),
    'update_goal': (EditGoal,'Edit a known goal only as requested/agreed by the user. Read its ID first. Supply only changed fields; null target_date clears it. Never silently change a goal because progress slipped.'),
    'update_task': (EditTask,'Edit a known task as requested/agreed. Read its ID first. Supply only changed fields; goal_id=null unassigns. To switch deadline precision explicitly clear the other field of that deadline.'),
    'goal_action': (ActGoal,'Record an explicitly reported goal completion, reopening, or archive. Closing a goal never changes its tasks. Preserve reported_date or timezone-aware reported_at if supplied; never infer completion.'),
    'task_action': (ActTask,'Record explicitly reported completion, reopening, or cancellation of a known task. User reports are trusted. Preserve a reported date/time separately from recording time; use reported_date for yesterday without an exact time. Never infer completion from silence or a passed deadline.'),
}
TOOLS = [{'type':'function','function':{'name':name,'description':description,'parameters':schema.model_json_schema()}}
         for name,(schema,description) in DEFINITIONS.items()]
BACKGROUND_TOOLS = {'list_tasks', 'get_task', 'get_task_trends', 'get_task_workload', 'find_task_time'}

CONTEXT = '''
You share persistent goals and tasks across conversations. Use work tools to inspect, create, edit,
or report them. Keep a task's area and action separate. Reuse area labels from existing tasks when
they clearly match. Optional goal links and both deadlines can be left blank. A soft deadline is
a target and cannot follow a hard deadline. Durable routines represent ongoing habits; a bounded
repeat of a task is a series of separately dated, individually completable tasks.
Before edits or potentially duplicate creation, query current goals/tasks and reuse their IDs.
Ask if several records match. Follow pagination when needed; do not treat one page as all records.
Only explicit user requests and user-agreed commitments may be saved. Your own suggestions remain
conversation until accepted. Do not create records merely because you proposed a plan or task.
Do not silently change goals. Do not save goals/tasks as duplicate remember_context facts.
A date-only deadline has no invented hour. Interpret relative dates using the current routine
context timezone; ask when AM/PM or another meaningful ambiguity is unresolved. Leave unspecified
deadlines unset rather than demanding one. Trust reported outcomes and when they happened; retain
date-only completion precision. Distinguish overdue open tasks from confirmed late completions.
Use work trends for area activity and deadline outcomes; a quiet period is evidence about recorded
tasks only. Use workload and task time suggestions for planning. Check calendar coverage, name
duration assumptions, and offer a plan or work block before claiming that any time is reserved.
Only claim a write after the corresponding tool succeeds.
'''


def execute(name, arguments, *, source_message_id=None):
    try:
        model = DEFINITIONS[name][0].model_validate_json(arguments)
        if name == 'get_task':
            return work.task(model.task_id)
        if name == 'get_task_trends':
            return task_insights.report(**model.model_dump())
        if name == 'get_task_workload':
            return task_insights.workload(**model.model_dump())
        if name == 'find_task_time':
            return task_planning.suggest(**model.model_dump())
        values=model.model_dump(mode='json',exclude_unset=True)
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
