"""Server-side OAuth and Google Calendar operations for one personal account."""
import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta
from urllib.error import HTTPError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

from features.calendar import calendar
from database import settings
from database.helpers import _connection

TOKEN_URL = 'https://oauth2.googleapis.com/token'
EVENTS = 'https://www.googleapis.com/calendar/v3/calendars/primary/events'


def configured():
    return all(os.getenv(key) for key in ('MAX_GOOGLE_CLIENT_ID', 'MAX_GOOGLE_CLIENT_SECRET', 'MAX_GOOGLE_REDIRECT_URI'))


def _request(url, method='GET', headers=None, data=None):
    with urlopen(Request(url, data, headers or {}, method=method), timeout=15) as response:
        return json.load(response)


def _token(**values):
    fields = dict(client_id=os.environ['MAX_GOOGLE_CLIENT_ID'], client_secret=os.environ['MAX_GOOGLE_CLIENT_SECRET'], **values)
    return _request(TOKEN_URL, 'POST', {'Content-Type': 'application/x-www-form-urlencoded'}, urlencode(fields).encode())


def authorization_url():
    if not configured():
        raise ValueError('Google Calendar OAuth is not configured')
    state = secrets.token_urlsafe(32)
    expires = settings.stamp(settings.now_utc() + timedelta(minutes=10))
    with _connection() as conn:
        conn.execute('UPDATE calendar_connection SET oauth_state=?,oauth_expires=? WHERE id=1', (state, expires))
    return 'https://accounts.google.com/o/oauth2/v2/auth?' + urlencode(dict(
        response_type='code', client_id=os.environ['MAX_GOOGLE_CLIENT_ID'],
        redirect_uri=os.environ['MAX_GOOGLE_REDIRECT_URI'], state=state,
        scope='https://www.googleapis.com/auth/calendar.events.owned',
        access_type='offline', prompt='consent'))


def finish_authorization(code, state):
    with _connection() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute('SELECT oauth_state,oauth_expires FROM calendar_connection WHERE id=1').fetchone()
        if (not code or not state or not row['oauth_state'] or not secrets.compare_digest(state.encode(), row['oauth_state'].encode())
                or row['oauth_expires'] <= settings.stamp(settings.now_utc())):
            raise ValueError('The calendar connection request expired or is invalid')
        conn.execute('UPDATE calendar_connection SET oauth_state=NULL,oauth_expires=NULL WHERE id=1')
    token = _token(grant_type='authorization_code', code=code, redirect_uri=os.environ['MAX_GOOGLE_REDIRECT_URI'])
    with _connection() as conn:
        conn.execute('DELETE FROM calendar_events')
        conn.execute('UPDATE calendar_connection SET refresh_token=?,sync_token=NULL,synced_at=NULL WHERE id=1',
                     (token['refresh_token'],))


def _access(refresh):
    return _token(grant_type='refresh_token', refresh_token=refresh)['access_token']


def _events(token, method='GET', identifier=None, query=None, payload=None, etag=None):
    url = EVENTS + ('/' + quote(identifier, safe='') if identifier else '')
    if query:
        url += '?' + urlencode(query)
    headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
    if etag:
        headers['If-Match'] = etag
    return _request(url, method, headers, json.dumps(payload).encode() if payload is not None else None)


def sync():
    state = calendar.connection()
    if not configured() or not state['refresh_token']:
        return False
    token = _access(state['refresh_token'])
    sync_token = state['sync_token']
    for _ in range(2):
        query = {'singleEvents': 'true', 'showDeleted': 'true', 'maxResults': 2500}
        if sync_token:
            query['syncToken'] = sync_token
        events = []
        try:
            while True:
                response = _events(token, query=query)
                events.extend(response.get('items', []))
                if not response.get('nextPageToken'):
                    calendar.write_sync(events, response['nextSyncToken'], full=not sync_token)
                    return True
                query['pageToken'] = response['nextPageToken']
        except HTTPError as error:
            if error.code != 410 or not sync_token:
                raise
            with _connection() as conn:
                conn.execute('UPDATE calendar_connection SET sync_token=NULL,synced_at=NULL WHERE id=1')
            sync_token = None
    return False


def create_event(key, title, start, end, location=None):
    identifier = hashlib.sha256(key.encode()).hexdigest()
    token = _access(calendar.connection()['refresh_token'])
    payload = {'id': identifier, 'summary': title, 'start': start, 'end': end}
    if location:
        payload['location'] = location
    try:
        event = _events(token, 'POST', payload=payload)
    except HTTPError as error:
        if error.code != 409:
            raise
        event = _events(token, identifier=identifier)
    with _connection() as conn:
        calendar.store(conn, event)
    return event


def move_event(identifier, etag, start, end):
    token = _access(calendar.connection()['refresh_token'])
    event = _events(token, 'PATCH', identifier, payload={'start': start, 'end': end}, etag=etag)
    with _connection() as conn:
        calendar.store(conn, event)
    return event


def move_private_event(identifier, start, end, wake_id):
    """Only a current, ordinary, guestless event on the user's primary calendar."""
    from features.wakes import activity

    token = _access(calendar.connection()['refresh_token'])
    old = _events(token, identifier=identifier)
    if (old.get('status') != 'confirmed' or not old.get('organizer', {}).get('self') or
            old.get('attendeesOmitted') or any(not guest.get('self') or guest.get('resource') or
            guest.get('additionalGuests', 0) for guest in old.get('attendees', [])) or
            old.get('eventType', 'default') != 'default' or old.get('recurrence') or
            old.get('recurringEventId') or not old.get('etag') or
            'dateTime' not in old.get('start', {}) or 'dateTime' not in start):
        raise ValueError('Confirm this Calendar move first. Automatic moves are limited to owned guestless timed events.')
    payload = {'start': start, 'end': end}
    before = {key: old[key] for key in payload}
    if all(datetime.fromisoformat(before[key]['dateTime']) == datetime.fromisoformat(payload[key]['dateTime'])
           for key in payload):
        return {'id': identifier, 'change': None}
    event = _events(token, 'PATCH', identifier, payload=payload, etag=old['etag'], query={'sendUpdates': 'none'})
    with _connection() as conn:
        calendar.store(conn, event)
        change = activity.record(conn, wake_id, 'google_event', identifier, old.get('summary', 'Calendar event'),
                                 before, {key: event[key] for key in payload})
    return {'id': identifier, 'change': change}
