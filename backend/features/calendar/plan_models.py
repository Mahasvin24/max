from typing import Self

from pydantic import AwareDatetime, Field, model_validator

from features.work.work_models import GoalCreate, GoalPatch, TaskCreate, TaskPatch, WorkInput


class GoalChange(WorkInput):
    id: int = Field(gt=0)
    changes: GoalPatch


class TaskChange(WorkInput):
    id: int = Field(gt=0)
    changes: TaskPatch


class WorkBlock(WorkInput):
    replaces_block_id: int | None = Field(default=None, gt=0)
    task_id: int | None = Field(default=None, gt=0)
    task_index: int | None = Field(default=None, ge=0)
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode='after')
    def valid_block(self) -> Self:
        if (self.task_id is None) == (self.task_index is None):
            raise ValueError('Supply one existing task ID or zero-based draft task index')
        if self.starts_at >= self.ends_at:
            raise ValueError('Work block must end after it starts')
        return self


class Draft(WorkInput):
    title: str = Field(min_length=1, max_length=200)
    goal: GoalCreate | GoalChange | None = None
    tasks: list[TaskCreate] = Field(default_factory=list, max_length=20)
    task_changes: list[TaskChange] = Field(default_factory=list, max_length=20)
    milestones: list[TaskCreate] = Field(default_factory=list, max_length=20)
    blocks: list[WorkBlock] = Field(default_factory=list, max_length=30)

    @model_validator(mode='after')
    def valid_draft(self) -> Self:
        if not (self.goal or self.tasks or self.task_changes or self.milestones or self.blocks):
            raise ValueError('Add at least one proposed change')
        if any(b.task_index is not None and b.task_index >= len(self.tasks) for b in self.blocks):
            raise ValueError('Work block refers to an unknown draft task')
        return self


class Version(WorkInput):
    version: int = Field(gt=0)


class Revision(Version):
    draft: Draft


class Baseline(WorkInput):
    percent: int = Field(ge=0, le=100)
