"""Work HTTP boundary; all mutations use the same service as foreground tools."""
from flask import Blueprint, request
from pydantic import ValidationError
from werkzeug.exceptions import Conflict, NotFound, UnprocessableEntity
from features.work import work
from http_validation import body
from features.work.work_models import GoalCreate, GoalPatch, TaskCreate, TaskPatch, GoalAction, TaskAction, TaskSubmission

router = Blueprint('work',__name__,url_prefix='/work')


def execute(fn,*args,**kwargs):
    try:
        return fn(*args,**kwargs)
    except work.WorkNotFound as error:
        raise NotFound(description=str(error)) from error
    except work.WorkConflict as error:
        raise Conflict(description=str(error)) from error
    except (ValueError,ValidationError) as error:
        raise UnprocessableEntity(description=str(error)) from error


@router.get('/goals')
def goals():
    return execute(work.list_records,'goal',request.args.to_dict())


@router.get('/tasks')
def tasks():
    return execute(work.list_records,'task',request.args.to_dict())


@router.get('/tasks/<int:identifier>')
def task(identifier):
    return execute(work.task, identifier)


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


@router.post('/tasks/batch')
@body(TaskSubmission)
def create_tasks(body):
    values = body.model_dump(mode='json')
    # Legacy receipts were hashed before soft deadlines were normalized.
    return {'items': execute(work.create_tasks, request.get_json()['tasks'], request_id=values['request_id'])}, 201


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
