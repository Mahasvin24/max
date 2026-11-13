"""Work HTTP boundary; all mutations use the same service as foreground tools."""
from flask import Blueprint, request
from pydantic import ValidationError
from werkzeug.exceptions import NotFound, UnprocessableEntity
from database import work
from http_validation import body
from work_models import GoalCreate, GoalPatch, TaskCreate, TaskPatch, GoalAction, TaskAction

router = Blueprint('work',__name__,url_prefix='/work')


def execute(fn,*args,**kwargs):
    try:
        return fn(*args,**kwargs)
    except work.WorkNotFound as error:
        raise NotFound(description=str(error)) from error
    except (ValueError,ValidationError) as error:
        raise UnprocessableEntity(description=str(error)) from error


@router.get('/goals')
def goals():
    return execute(work.list_records,'goal',request.args.to_dict())


@router.get('/tasks')
def tasks():
    return execute(work.list_records,'task',request.args.to_dict())


@router.get('/history')
def history():
    return execute(work.history,request.args.to_dict())


@router.post('/goals')
@body(GoalCreate)
def create_goal(body):
    return execute(work.create,'goal',body.model_dump(mode='json')),201


@router.post('/tasks')
@body(TaskCreate)
def create_task(body):
    return execute(work.create,'task',body.model_dump(mode='json')),201


@router.patch('/goals/<int:identifier>')
@body(GoalPatch)
def update_goal(identifier,body):
    return execute(work.update,'goal',identifier,body.model_dump(mode='json',exclude_unset=True))


@router.patch('/tasks/<int:identifier>')
@body(TaskPatch)
def update_task(identifier,body):
    return execute(work.update,'task',identifier,body.model_dump(mode='json',exclude_unset=True))


@router.post('/goals/<int:identifier>/actions')
@body(GoalAction)
def goal_action(identifier,body):
    return execute(work.act,'goal',identifier,body.model_dump(mode='json'))


@router.post('/tasks/<int:identifier>/actions')
@body(TaskAction)
def task_action(identifier,body):
    return execute(work.act,'task',identifier,body.model_dump(mode='json'))
