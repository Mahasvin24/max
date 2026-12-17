from flask import Blueprint, request

from features.work import progress
from http_validation import invalid_query, query
from features.work import trends

router = Blueprint('reporting', __name__)


@router.get('/progress')
def report():
    return progress.report()


@router.get('/trends')
def trend_report():
    days = query('days', default=30)
    if days not in (7, 30, 90):
        return invalid_query('days')
    goal = query('goal_id') if 'goal_id' in request.args else None
    if goal is not None and goal < 1:
        return invalid_query('goal_id')
    return trends.report(days, goal_id=goal)
