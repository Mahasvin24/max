"""Typed draft fields checked against the stored form kind."""
from datetime import date

from pydantic import AwareDatetime, Field

from features.work.work_models import WorkInput


class EventFields(WorkInput):
    title: str | None = Field(default=None, max_length=200)
    start: AwareDatetime | None = None
    end: AwareDatetime | None = None
    location: str | None = Field(default=None, max_length=400)


class TaskFields(WorkInput):
    area: str | None = Field(default=None, max_length=200)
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
