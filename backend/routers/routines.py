from flask import Blueprint, request
from werkzeug.exceptions import UnprocessableEntity
from http_validation import body as validate_body, query
from database import routines as db, night, memory, proactive
from routine_models import GroupInput, HabitInput, SettingsInput, ActionInput, AgentMemoryInput, NightPlanInput

router = Blueprint('routines', __name__, url_prefix='/routines')


def execute(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as e:
        raise UnprocessableEntity(description=str(e)) from e


@router.get('')
def get_routines():
    return db.snapshot()


@router.put('/settings')
@validate_body(SettingsInput)
def settings(body: SettingsInput):
    return db.save_settings(body.model_dump())


@router.put('/night-plan')
@validate_body(NightPlanInput)
def save_night_plan(body: NightPlanInput):
    return execute(night.save,body.model_dump())


@router.post('/groups')
@validate_body(GroupInput)
def create_group(body: GroupInput):
    return execute(db.save_group,body.model_dump())


@router.put('/groups/<int:group_id>')
@validate_body(GroupInput)
def update_group(group_id: int, body: GroupInput):
    return execute(db.save_group,body.model_dump(),group_id)


@router.delete('/groups/<int:group_id>')
def archive_group(group_id: int):
    return execute(db.archive,'group',group_id)


@router.post('/habits')
@validate_body(HabitInput)
def create_habit(body: HabitInput):
    return execute(db.save_habit,body.model_dump())


@router.put('/habits/<int:habit_id>')
@validate_body(HabitInput)
def update_habit(habit_id: int,body: HabitInput):
    return execute(db.save_habit,body.model_dump(),habit_id)


@router.delete('/habits/<int:habit_id>')
def archive_habit(habit_id: int):
    return execute(db.archive,'habit',habit_id)


@router.post('/actions')
@validate_body(ActionInput)
def act(body: ActionInput):
    return execute(db.act,**body.model_dump())


@router.post('/memory')
@validate_body(AgentMemoryInput)
def remember(body: AgentMemoryInput):
    return execute(db.remember,body.model_dump())


@router.put('/memory/<int:memory_id>')
@validate_body(AgentMemoryInput)
def update_memory(memory_id: int,body: AgentMemoryInput):
    return execute(db.remember,body.model_dump(),memory_id)


@router.delete('/memory/<int:memory_id>')
def forget(memory_id: int):
    return db.forget(memory_id)


@router.get('/notifications')
def notifications():
    return db.notifications()


@router.post('/notifications/<identifier>/ack')
def acknowledge(identifier: str):
    return db.acknowledge(identifier)


@router.get('/memory')
def list_memory():
    return memory.recall(request.args.get('query', ''),
                         query('include_episodes', boolean=True, default=False))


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


@router.post('/notifications/<identifier>/delivery')
@validate_body(DeliveryInput)
def delivery(identifier: str, body: DeliveryInput):
    return db.acknowledge(identifier,body.state)
