"""Foreground wake management and bounded background follow-up scheduling."""
from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from database import proactive, routines, wakeups
from routine_models import aware


class Range(BaseModel):
    model_config = ConfigDict(extra='forbid')
    start: str
    end: str
    _dates = field_validator('start', 'end')(aware)


class Wake(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    kind: Literal['check', 'reminder']
    note: str = Field(min_length=1, max_length=300, description='Purpose of a check, or the exact message for a reminder.')
    due_at: str | None = None
    expires_at: str | None = None
    event_id: str | None = Field(default=None, min_length=1, max_length=1024)
    offset_minutes: int | None = Field(default=None, ge=1, le=1440)
    _dates = field_validator('due_at', 'expires_at')(aware)

    @model_validator(mode='after')
    def validate_schedule(self):
        if self.event_id is not None:
            if self.kind != 'reminder' or self.offset_minutes is None or self.due_at or self.expires_at:
                raise ValueError('An event reminder needs event_id and offset_minutes. Max computes its timing.')
        elif self.due_at is None or self.offset_minutes is not None:
            raise ValueError('Supply a timezone-aware due_at, or a timed event and its offset.')
        return self


class WakeID(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: int = Field(gt=0, description='Numeric ID of a wake-up created by Max.')


DEFINITIONS = {
    'list_wakeups': (Range, 'Find upcoming wakes in an inclusive timezone-aware time range, e.g. 1:15–1:45 PM for 1:30 PM ± 15 minutes. Includes routines, tasks, calendar, heartbeat and Max-created wakes.'),
    'schedule_wakeup': (Wake, 'Save a future wake with a note. Use reminder for a user-requested message, or check for a discretionary follow-up. For a relative calendar reminder, look up the event ID with list_calendar and supply offset_minutes.'),
    'get_wakeup': (WakeID, 'Inspect a Max-created wake by ID, including its last decision or delivery status.'),
    'cancel_wakeup': (WakeID, 'Cancel a still-pending Max-created wake when the user withdraws it.'),
}
TOOLS = [{'type': 'function', 'function': {'name': name, 'description': detail, 'parameters': schema.model_json_schema()}}
         for name, (schema, detail) in DEFINITIONS.items()]

CONTEXT = (
    'Use list_wakeups for upcoming wakes and to look for duplicates or a suitable nearby flexible check. '
    'Keep exact reminders at the requested time. For distinct flexible checks that can run together, use the same due_at so the worker can assess both in one turn. '
    'Schedule a reminder to send the saved text without another model decision. '
    'Schedule a check when Max should inspect context and decide whether to speak. '
    'Use event_id and offset_minutes for a timed Google Calendar event so the reminder follows changes. '
    'Ask when the event or intended time is ambiguous. Confirm the saved time in local AM/PM only after the tool succeeds.'
)


def execute(name, arguments, source_message_id=None, *, background=False):
    try:
        schema, _ = DEFINITIONS[name]
        values = schema.model_validate_json(arguments)
        if name == 'list_wakeups':
            return wakeups.upcoming(datetime.fromisoformat(values.start), datetime.fromisoformat(values.end))
        if name == 'get_wakeup':
            return wakeups.details(values.id)
        if name == 'cancel_wakeup':
            if background:
                raise ValueError('Only foreground chat can cancel wake-ups')
            return wakeups.cancel(values.id)
        if values.kind == 'reminder':
            if background:
                raise ValueError('Only foreground chat can schedule an explicit reminder')
            return wakeups.save_reminder(values.note, values.due_at, values.expires_at,
                                         values.event_id, values.offset_minutes, source_message_id)
        due = datetime.fromisoformat(values.due_at)
        expires = datetime.fromisoformat(values.expires_at) if values.expires_at else due + timedelta(hours=2)
        if background and (due < routines.now_utc() + timedelta(minutes=5)
                           or expires > routines.now_utc() + timedelta(days=1)):
            raise ValueError('Background checks must be at least five minutes away and expire within a day')
        at, until = routines.stamp(due), routines.stamp(expires)
        result = proactive.save_commitment(values.note, at, until, source_message_id=source_message_id, mode='wake_check')
        return result | {'due_at': at, 'expires_at': until}
    except ValueError as error:
        return {'error': str(error)}
