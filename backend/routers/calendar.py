from datetime import datetime
from typing import Literal

from flask import Blueprint, request
from pydantic import AwareDatetime

from features.calendar import calendar, trends
from database import settings
from http_validation import body
from features.calendar import google_calendar
from features.work.work_models import WorkInput

router = Blueprint('calendar', __name__)


class Attendance(WorkInput):
    observed_at: AwareDatetime
    source: Literal['user', 'device']
    status: Literal['attended', 'missed', 'unknown'] = 'attended'


@router.errorhandler(ValueError)
def invalid(error):
    return {'detail': str(error)}, 422


@router.get('/calendar')
def list_items():
    start = datetime.fromisoformat(request.args.get('start', ''))
    end = datetime.fromisoformat(request.args.get('end', ''))
    if start.utcoffset() is not None and end.utcoffset() is not None and start < end and (end - start).days <= 90:
        return {'items': calendar.items(settings.stamp(start), settings.stamp(end))}
    raise ValueError('Supply an offset-aware date range of at most 90 days')


@router.post('/calendar/connect')
def connect():
    return {'authorization_url': google_calendar.authorization_url()}


@router.get('/calendar/trends')
def trend_report():
    return trends.report()


@router.get('/calendar/oauth/callback')
def callback():
    google_calendar.finish_authorization(request.args.get('code'), request.args.get('state'))
    return 'Google Calendar connected. You can close this tab.'


@router.put('/calendar/events/<identifier>/attendance')
@body(Attendance)
def attendance(identifier, body):
    if body.source == 'device' and body.status != 'attended':
        raise ValueError('Devices may record only positive observations')
    return calendar.record_attendance(identifier, body.observed_at, body.status, body.source)
