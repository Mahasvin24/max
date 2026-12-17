from flask import Blueprint, request

from features.chat import memory
from features.calendar import plans
from features.work import work
from http_validation import body
from features.calendar.plan_models import Draft, Revision, Version

router = Blueprint('planning', __name__)


@router.errorhandler(work.WorkNotFound)
def missing(error):
    return {'detail': str(error)}, 404


@router.errorhandler(plans.StalePlan)
def stale(error):
    return {'detail': str(error)}, 409


@router.errorhandler(ValueError)
def invalid(error):
    return {'detail': str(error)}, 422


@router.get('/plans')
def all_plans():
    return plans.list_plans()


@router.get('/plans/<int:identifier>')
def get_plan(identifier):
    return plans.get(identifier)


@router.post('/plans')
@body(Draft)
def new_plan(body):
    return plans.save(body), 201


@router.patch('/plans/<int:identifier>')
@body(Revision)
def revise_plan(identifier, body):
    return plans.save(body.draft, identifier, body.version)


@router.post('/plans/<int:identifier>/confirm')
@body(Version)
def confirm_plan(identifier, body):
    return plans.confirm(identifier, body.version)


@router.get('/memory/search')
def search():
    return memory.search_transcript(request.args.get('q', ''), recent=request.args.get('recent') == 'true')
