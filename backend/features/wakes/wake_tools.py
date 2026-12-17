"""Always-available schedule and task snooze controls."""
from pydantic import AwareDatetime, Field, model_validator

from features.wakes import wakeups
from features.work.work_models import WorkInput
from typing import Literal


class Range(WorkInput):
    start: AwareDatetime
    end: AwareDatetime


class Wake(WorkInput):
    kind: Literal['check', 'reminder']
    note: str = Field(min_length=1, max_length=300)
    due_at: AwareDatetime | None = None
    expires_at: AwareDatetime | None = None
    task_id: int | None = Field(default=None, gt=0)
    event_id: str | None = Field(default=None, min_length=1, max_length=1024)
    offset_minutes: int | None = Field(default=None, ge=1, le=1440)

    @model_validator(mode='after')
    def validate_schedule(self):
        if self.event_id:
            if self.kind != 'reminder' or self.offset_minutes is None or self.due_at:
                raise ValueError('An event reminder needs event_id and offset_minutes instead of due_at')
        elif self.due_at is None or self.offset_minutes is not None:
            raise ValueError('Choose a timezone-aware due_at, or an event and its offset')
        return self


class WakeID(WorkInput):
    id: int = Field(gt=0)


class Snooze(WorkInput):
    task_id: int = Field(gt=0)
    until: AwareDatetime


class Decision(WorkInput):
    action: Literal['notify', 'wait']
    message: str = Field(default='', max_length=600)
    reason: str = Field(min_length=1, max_length=500)


DECISION = (Decision, 'Finish the wake. Notify with a relevant message or choose wait silently.')


DEFINITIONS = {
    'list_wakeups': (Range, 'Read scheduled wakes, missed outcomes and due times. Use a range of at most 31 days.'),
    'schedule_wakeup': (Wake, 'Schedule a future model turn with a private note. Use reminder only on explicit user request. Use check to assess later. Provide task_id for a task, or event_id and offset_minutes for a reminder before a synced event.'),
    'cancel_wakeup': (WakeID, 'Cancel a pending wake based on the user’s request or a stale discretionary purpose.'),
    'snooze_task_wakeups': (Snooze, 'Suppress proactive nudges for an open task until a specified time. Task deadlines and explicit reminders are unaffected.'),
}


def execute(name, arguments, source_message_id=None, *, background=False):
    try:
        values = DEFINITIONS[name][0].model_validate_json(arguments)
        if name == 'list_wakeups':
            return {'items': wakeups.list_jobs(values.start, values.end)}
        if name == 'cancel_wakeup':
            return wakeups.cancel(values.id, background=background)
        if name == 'snooze_task_wakeups':
            return wakeups.snooze(values.task_id, values.until)
        return wakeups.save(values.kind, values.note, due=values.due_at, expires=values.expires_at,
                            task_id=values.task_id, event_id=values.event_id,
                            offset_minutes=values.offset_minutes, source=source_message_id, background=background)
    except ValueError as error:
        return {'error': str(error)}
