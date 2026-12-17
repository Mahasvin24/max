"""Typed draft fields checked against the stored form kind."""
from datetime import date

from pydantic import AwareDatetime, Field, field_validator

from routine_models import normalize_clock
from work_models import WorkInput


class EventFields(WorkInput):
    title: str | None = Field(default=None, max_length=200)
    start: AwareDatetime | None = None
    end: AwareDatetime | None = None
    location: str | None = Field(default=None, max_length=400)


class HabitFields(WorkInput):
    group_id: int | None = Field(default=None, gt=0)
    name: str | None = Field(default=None, max_length=100)
    weekdays: list[int] | None = Field(default=None, max_length=7, description='Monday is 0 and Sunday is 6.')
    medication: bool | None = None
    due_time: str | None = Field(default=None, description='A confirmed local completion time, such as 9:00 AM.')
    untimed: bool | None = Field(default=None, description='Set true only when the user wants no completion target.')

    _clock = field_validator('due_time', mode='before')(normalize_clock)

    @field_validator('weekdays')
    @classmethod
    def valid_days(cls, value):
        if value is not None and (len(set(value)) != len(value) or any(not 0 <= day <= 6 for day in value)):
            raise ValueError('Choose unique weekdays from Monday=0 to Sunday=6')
        return value


class TaskFields(WorkInput):
    area: str | None = Field(default=None, max_length=80)
    title: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=4000)
    due_date: date | None = None
    due_at: AwareDatetime | None = None
    soft_due_date: date | None = None
    soft_due_at: AwareDatetime | None = None
    goal_id: int | None = Field(default=None, gt=0)


class GoalFields(WorkInput):
    title: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    target_date: date | None = None


FORM_FIELDS = {
    'calendar_event': EventFields,
    'routine_habit': HabitFields,
    'task': TaskFields,
    'goal': GoalFields,
}


class FormInput(WorkInput):
    id: int = Field(gt=0)
    revision: int = Field(gt=0)
    fields: dict = Field(default_factory=dict)

    def validated_fields(self, kind):
        allowed = FORM_FIELDS[kind]
        # The native client sends null for cleared fields. Ignore nulls belonging to other form kinds.
        supplied = {key: value for key, value in self.fields.items() if key in allowed.model_fields or value is not None}
        return allowed.model_validate(supplied).model_dump(exclude_unset=True, mode='json')
