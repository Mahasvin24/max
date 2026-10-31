"""Shared validation for HTTP and agent tools."""
from datetime import datetime, timezone
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RoutineInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


def normalize_clock(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError('Use a time such as 9:00 AM or 10:30 PM')
    value = value.strip().upper()
    for pattern in ('%I:%M %p', '%I %p', '%H:%M'):
        try:
            return datetime.strptime(value, pattern).strftime('%H:%M')
        except ValueError:
            continue
    raise ValueError('Use a time such as 9:00 AM or 10:30 PM')


def display_clock(value):
    if value is None:
        return None
    return datetime.strptime(value, '%H:%M').strftime('%I:%M %p').lstrip('0')


class GroupInput(RoutineInput):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)


class HabitInput(RoutineInput):
    group_id: int
    name: str = Field(min_length=1,max_length=100)
    weekdays: list[int] = Field(min_length=1,max_length=7)
    medication: bool = False
    due_time: str | None = Field(default=None, description='Confirmed completion target, e.g. 9:00 AM; null for an explicitly flexible habit.')
    _clock = field_validator('due_time', mode='before')(normalize_clock)

    @field_validator('weekdays')
    @classmethod
    def valid_days(cls, value):
        if any(d<0 or d>6 for d in value) or len(set(value))!=len(value):
            raise ValueError('Weekdays must be unique integers from Monday=0 to Sunday=6')
        return sorted(value)


class SettingsInput(BaseModel):
    timezone: str
    quiet_end: str = Field(description='When quiet hours end, e.g. 7:00 AM')
    cutoff: str = Field(description='Daily reminder cutoff, e.g. 11:00 PM')
    _clocks = field_validator('quiet_end', 'cutoff', mode='before')(normalize_clock)

    @field_validator('timezone')
    @classmethod
    def valid_zone(cls,value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError('Use an IANA timezone such as America/Los_Angeles')
        return value

    @model_validator(mode='after')
    def ordered(self):
        if self.quiet_end >= self.cutoff:
            raise ValueError('Quiet hours must end before the daily cutoff')
        return self


def aware(value):
    if value is not None:
        date = datetime.fromisoformat(value)
        if date.tzinfo is None:
            raise ValueError('Timestamp must include a timezone')
        return date.astimezone(timezone.utc).isoformat()
    return value


class ActionInput(BaseModel):
    occurrence_ids: list[int] = Field(default_factory=list,max_length=100)
    action: Literal['done','snooze','skip']
    until: str | None = None
    night_day: str | None = Field(default=None,pattern=r'^\d{4}-\d{2}-\d{2}$')
    _aware = field_validator('until')(aware)

    @model_validator(mode='after')
    def snooze_end(self):
        if self.action=='snooze' and self.until is None:
            raise ValueError('Snooze requires an end time')
        if self.night_day is not None:
            datetime.fromisoformat(self.night_day)
            if self.action != 'snooze' or self.occurrence_ids:
                raise ValueError('A wind-down action snoozes its night session, without completing habits')
        elif not self.occurrence_ids:
            raise ValueError('Select at least one occurrence')
        return self


class NightPlanInput(RoutineInput):
    group_id: int
    start_time: str = Field(description='Explicit wind-down start, e.g. 10:30 PM')
    bedtime_target: str = Field(description='Aim to be in bed before this time, e.g. 11:00 PM')
    enabled: bool = True
    _clocks = field_validator('start_time','bedtime_target',mode='before')(normalize_clock)

    @model_validator(mode='after')
    def ordered(self):
        if self.start_time >= self.bedtime_target:
            raise ValueError('Bedtime must follow wind-down start on the same evening')
        return self


class MemoryInput(RoutineInput):
    fact: str = Field(min_length=1,max_length=1000)
    expires_at: str | None = None
    pause_ordinary: bool = False
    _aware = field_validator('expires_at')(aware)


class AgentMemoryInput(MemoryInput):
    kind: Literal['short_term','long_term'] | None = None
    topic: str | None = Field(default=None,max_length=100,description='Stable topic, e.g. health or bedtime; inspect existing memory before correcting it.')
    valid_from: str | None = None
    _start = field_validator('valid_from')(aware)


class FollowUpInput(BaseModel):
    purpose: str = Field(min_length=1,max_length=500)
    due_at: str
    expires_at: str
    commitment_id: int | None = None
    _dates = field_validator('due_at','expires_at')(aware)
