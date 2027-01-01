"""Validation shared by the work API and foreground agent tools."""
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator


class WorkInput(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class GoalCreate(WorkInput):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default='', max_length=4000)
    target_date: date | None = None


class GoalPatch(WorkInput):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    target_date: date | None = None

    @model_validator(mode='after')
    def non_null_text(self):
        for key in ('title', 'description'):
            if key in self.model_fields_set and getattr(self, key) is None:
                raise ValueError(f'{key} cannot be null')
        return self


class DeadlineInput(WorkInput):
    due_date: date | None = None
    due_at: datetime | None = None

    @model_validator(mode='before')
    @classmethod
    def accept_legacy_deadline(cls, values):
        if not isinstance(values, dict) or not ({'soft_due_date', 'soft_due_at'} & values.keys()):
            return values
        values = values.copy()
        day = values.pop('soft_due_date', None)
        instant = values.pop('soft_due_at', None)
        if not (values.get('due_date') or values.get('due_at')) and (day or instant):
            values.update(due_date=day, due_at=instant)
        return values

    @field_validator('due_at')
    @classmethod
    def aware_deadline(cls, value, info):
        if value is not None:
            if value.utcoffset() is None:
                raise ValueError(f'{info.field_name} needs a timezone offset')
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode='after')
    def one_deadline(self):
        if self.due_date is not None and self.due_at is not None:
            raise ValueError('Use either due_date or due_at, not both')
        return self


def deadline_cutoff(day, instant, zone):
    if instant:
        return datetime.fromisoformat(instant)
    if day:
        # A calendar date ends at the next local midnight, including on DST transitions.
        return datetime.combine(date.fromisoformat(day), time.max, zone)
    return None


def area_key(area):
    return ' '.join(area.split()).casefold() if area else None


Recurrence = Literal['daily', 'weekly', 'monthly']


class TaskInput(DeadlineInput):
    recurrence: Recurrence | None = None
    area: str | None = Field(default=None, min_length=1, max_length=200)

    @field_validator('area', mode='before')
    @classmethod
    def normalize_area(cls, value):
        return ' '.join(value.split()) if isinstance(value, str) else value


class TaskCreate(TaskInput):
    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(default='', max_length=4000)
    goal_id: int | None = Field(default=None, gt=0)

    @model_validator(mode='before')
    @classmethod
    def split_area_and_action(cls, values):
        if isinstance(values, dict) and 'area' not in values and isinstance(values.get('title'), str):
            area, separator, action = values['title'].partition(' - ')
            if separator and area.strip() and action.strip():
                return values | {'area': area, 'title': action}
        return values


class TaskBatch(WorkInput):
    tasks: list[TaskCreate] = Field(min_length=1, max_length=20)


class TaskSubmission(TaskBatch):
    request_id: UUID | None = None


class TaskPatch(TaskInput):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=4000)
    goal_id: int | None = Field(default=None, gt=0)

    @model_validator(mode='after')
    def non_null_text(self):
        for key in ('title', 'notes'):
            if key in self.model_fields_set and getattr(self, key) is None:
                raise ValueError(f'{key} cannot be null')
        return self


class ReportedTime(WorkInput):
    reported_date: date | None = None
    reported_at: datetime | None = None

    @field_validator('reported_at')
    @classmethod
    def aware_report(cls, value):
        if value is not None:
            if value.utcoffset() is None:
                raise ValueError('reported_at needs a timezone offset')
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode='after')
    def one_report(self):
        if self.reported_date is not None and self.reported_at is not None:
            raise ValueError('Use either reported_date or reported_at, not both')
        if (self.reported_date is not None or self.reported_at is not None) and self.action != 'complete':
            raise ValueError('Reported completion time is only valid for complete')
        return self


class GoalAction(ReportedTime):
    action: Literal['complete', 'reopen', 'archive']


class TaskAction(ReportedTime):
    action: Literal['complete', 'reopen', 'cancel']


class WorkQuery(WorkInput):
    status: str | None = None
    goal_id: int | Literal['none'] | None = None
    area: str | None = Field(default=None, min_length=1, max_length=200)
    query: str = Field(default='', max_length=200)
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class HistoryQuery(WorkInput):
    entity_type: Literal['goal', 'task']
    entity_id: int = Field(gt=0)
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
