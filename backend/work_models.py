"""Validation shared by the work API and foreground agent tools."""
from datetime import date, datetime, timezone
from typing import Literal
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

    @field_validator('due_at')
    @classmethod
    def aware_deadline(cls, value):
        if value is not None:
            if value.utcoffset() is None:
                raise ValueError('due_at needs a timezone offset; use due_date for a date-only deadline')
            return value.astimezone(timezone.utc)
        return value

    @model_validator(mode='after')
    def one_deadline(self):
        if self.due_date is not None and self.due_at is not None:
            raise ValueError('Use either due_date or due_at, not both')
        return self


class TaskCreate(DeadlineInput):
    title: str = Field(min_length=1, max_length=200)
    notes: str = Field(default='', max_length=4000)
    goal_id: int | None = Field(default=None, gt=0)


class TaskPatch(DeadlineInput):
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
    query: str = Field(default='', max_length=200)
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class HistoryQuery(WorkInput):
    entity_type: Literal['goal', 'task']
    entity_id: int = Field(gt=0)
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
