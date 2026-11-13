from flask import Blueprint, request

from database import progress
from http_validation import body, invalid_query, query
from plan_models import Baseline
from services import trends

router = Blueprint('reporting', __name__)


@router.get('/progress')
def report():
    return progress.report()


@router.put('/progress/routines/<int:habit_id>/baseline')
@body(Baseline)
def set_baseline(habit_id, body):
    try:
        return progress.set_baseline(habit_id, body.percent)
    except ValueError as error:
        return {'detail': str(error)}, 422


@router.get('/trends')
def trend_report():
    days = query('days', default=30)
    if days not in (7, 30, 90):
        return invalid_query('days')
    filters = {}
    for key in ('habit_id', 'goal_id'):
        if key in request.args:
            filters[key] = query(key)
            if filters[key] < 1:
                return invalid_query(key)
    return trends.report(days, **filters)
