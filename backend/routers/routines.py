from fastapi import APIRouter, HTTPException
from database import routines as db, night, memory, proactive
from routine_models import GroupInput, HabitInput, SettingsInput, ActionInput, AgentMemoryInput, NightPlanInput

router = APIRouter(prefix='/routines', tags=['routines'])


def execute(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as e:
        raise HTTPException(422,str(e)) from e


@router.get('')
def get_routines():
    return db.snapshot()


@router.put('/settings')
def settings(body: SettingsInput):
    return db.save_settings(body.model_dump())


@router.put('/night-plan')
def save_night_plan(body: NightPlanInput):
    return execute(night.save,body.model_dump())


@router.post('/groups')
def create_group(body: GroupInput):
    return execute(db.save_group,body.model_dump())


@router.put('/groups/{group_id}')
def update_group(group_id: int, body: GroupInput):
    return execute(db.save_group,body.model_dump(),group_id)


@router.delete('/groups/{group_id}')
def archive_group(group_id: int):
    return execute(db.archive,'group',group_id)


@router.post('/habits')
def create_habit(body: HabitInput):
    return execute(db.save_habit,body.model_dump())


@router.put('/habits/{habit_id}')
def update_habit(habit_id: int,body: HabitInput):
    return execute(db.save_habit,body.model_dump(),habit_id)


@router.delete('/habits/{habit_id}')
def archive_habit(habit_id: int):
    return execute(db.archive,'habit',habit_id)


@router.post('/actions')
def act(body: ActionInput):
    return execute(db.act,**body.model_dump())


@router.post('/memory')
def remember(body: AgentMemoryInput):
    return execute(db.remember,body.model_dump())


@router.put('/memory/{memory_id}')
def update_memory(memory_id: int,body: AgentMemoryInput):
    return execute(db.remember,body.model_dump(),memory_id)


@router.delete('/memory/{memory_id}')
def forget(memory_id: int):
    return db.forget(memory_id)


@router.get('/notifications')
def notifications():
    return db.notifications()


@router.post('/notifications/{identifier}/ack')
def acknowledge(identifier: str):
    return db.acknowledge(identifier)


@router.get('/memory')
def list_memory(query: str = '', include_episodes: bool = False):
    return memory.recall(query,include_episodes)


@router.get('/agent-runs')
def agent_runs():
    return proactive.history()


@router.get('/follow-ups')
def follow_ups():
    return proactive.commitments()


from pydantic import BaseModel
from typing import Literal


class DeliveryInput(BaseModel):
    state: Literal['requested','blocked','failed']


@router.post('/notifications/{identifier}/delivery')
def delivery(identifier: str, body: DeliveryInput):
    return db.acknowledge(identifier,body.state)
