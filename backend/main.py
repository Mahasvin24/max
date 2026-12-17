"""Flask entry point. Run worker.py separately against the same database."""
import os
import secrets

from flask import Flask, request
from werkzeug.exceptions import HTTPException

from features.wakes import activity, wakeups
from features.calendar import calendar, plans
from features.chat import conversations, memory
from database import delivery, model_usage, settings, tables
from features.work import work as work_db
from http_validation import http_error
from routers import calendar as calendar_routes, channels, chat, data, planning, reporting, work


def create_app():
    tables.create_tables()
    for module in (settings, work_db, plans, model_usage, calendar, delivery, memory,
                   wakeups, activity, channels):
        module.initialize()
    conversations.initialize_shared()
    app = Flask(__name__)
    app.json.sort_keys = False
    app.register_error_handler(HTTPException, http_error)
    for module in (chat, work, planning, reporting, calendar_routes, channels, data):
        app.register_blueprint(module.router)

    @app.before_request
    def authorize():
        expected = os.getenv('MAX_API_TOKEN', '')
        if request.path in ('/health', '/calendar/oauth/callback') or request.path.startswith('/internal/'):
            return None
        supplied = request.headers.get('Authorization', '').removeprefix('Bearer ')
        if expected and not secrets.compare_digest(expected.encode(), supplied.encode()):
            return {'detail': 'Unauthorized'}, 401
        if (request.path != '/system' and os.getenv('MAX_REQUIRE_GENERATION') == '1' and
                request.headers.get('X-Max-Generation') != settings.settings()['generation']):
            return {'detail': 'Max has a new data store. Reconnect with the current app before retrying.'}, 409
        return None

    @app.get('/health')
    def health_check():
        return {'status': 'ok'}

    @app.get('/system')
    def identity():
        cfg = settings.settings()
        return {'generation': cfg['generation'], 'timezone': cfg['timezone']}

    return app
