"""External calendar writes are foreground-only; moves require versioned agreement."""
import json
import re
from datetime import date
from urllib.error import HTTPError, URLError

from pydantic import AwareDatetime, Field, model_validator

from database import calendar, routines
from database.helpers import _connection
import google_calendar
from work_models import WorkInput


class Range(WorkInput):
    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode='after')
    def ordered(self):
        if not self.start < self.end or (self.end - self.start).days >= 91:
            raise ValueError('Supply a date range of at most 90 days')
        return self


class EventTimes(WorkInput):
    start: AwareDatetime | date
    end: AwareDatetime | date

    @model_validator(mode='after')
    def ordered(self):
        if type(self.start) != type(self.end) or not self.start < self.end:
            raise ValueError('Supply matching start/end types and an end after the start')
        return self

    def google_times(self):
        key = 'dateTime' if hasattr(self.start, 'tzinfo') else 'date'
        return {key: self.start.isoformat()}, {key: self.end.isoformat()}


class EventCreate(EventTimes):
    title: str = Field(min_length=1, max_length=200)
    location: str | None = Field(default=None, max_length=400)


class Move(EventTimes):
    event_id: str = Field(min_length=1, max_length=1024)


DEFINITIONS = {
    'list_calendar': (Range, 'Read Google events and internal task work blocks for a date range.'),
    'create_calendar_event': (EventCreate, 'Create a real Google Calendar event when details and intent are clear. Never create task work blocks here.'),
    'propose_calendar_move': (Move, 'Show a specific Google Calendar event move for the user to confirm.'),
}
TOOLS = [{'type': 'function', 'function': {'name': name, 'description': description,
                                          'parameters': schema.model_json_schema()}}
         for name, (schema, description) in DEFINITIONS.items()]


def execute(name, arguments, source):
    try:
        value = DEFINITIONS[name][0].model_validate_json(arguments)
        if name == 'list_calendar':
            return {'items': calendar.items(routines.stamp(value.start), routines.stamp(value.end))}
        if not google_calendar.configured() or not calendar.connection()['refresh_token']:
            raise ValueError('Google Calendar is not connected')
        start, end = value.google_times()
        if name == 'create_calendar_event':
            key = f"{source}:{json.dumps(value.model_dump(mode='json'), sort_keys=True)}"
            return google_calendar.create_event(key, value.title, start, end, value.location)
        event = calendar.event(value.event_id)
        with _connection() as conn:
            identifier = conn.execute('INSERT INTO calendar_moves(event_id,etag,start,end) VALUES(?,?,?,?)',
                (value.event_id, event['etag'], json.dumps(start), json.dumps(end))).lastrowid
        return {'confirmation_text': f"Move **{event.get('summary', 'Untitled event')}** to "
                f"**{value.start.isoformat()} – {value.end.isoformat()}**? "
                f"Reply **Confirm calendar move {identifier}**."}
    except (ValueError, URLError, KeyError) as error:
        return {'error': str(error)}


def confirmation(content):
    match = re.fullmatch(r'confirm calendar move (\d{1,12})', content.strip(), re.I)
    if not match:
        return None
    identifier = int(match[1])
    with _connection() as conn:
        proposal = conn.execute('SELECT * FROM calendar_moves WHERE id=?', (identifier,)).fetchone()
    if proposal is None:
        return 'Calendar move proposal not found.'
    if proposal['confirmed']:
        return 'That calendar move was already saved.'
    try:
        if not google_calendar.configured() or not calendar.connection()['refresh_token']:
            return 'Connect Google Calendar before confirming the move.'
        start, end = json.loads(proposal['start']), json.loads(proposal['end'])
        google_calendar.move_event(proposal['event_id'], proposal['etag'], start, end)
    except HTTPError as error:
        if error.code in (404, 412):
            return 'That event changed. Ask Max to review its current details and propose the move again.'
        return 'Google Calendar could not save the move. Please try again.'
    except URLError:
        return 'Google Calendar could not save the move. Please try again.'
    with _connection() as conn:
        conn.execute('UPDATE calendar_moves SET confirmed=1 WHERE id=?', (identifier,))
    return 'The Google Calendar event was moved.'
