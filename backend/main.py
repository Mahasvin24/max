"""Flask WSGI entry point. Run the scheduler separately with routine_worker.py."""
import os
import secrets

from flask import Flask, request
from werkzeug.exceptions import HTTPException

import database
from database import routines as routine_db
from http_validation import http_error
from routers import calendar as calendar_routes, channels, chat, planning, reporting, routines, work
from database import calendar, delivery, model_usage, plans, progress
from database import work as work_db


def create_app():
    database.tables.create_tables()
    routine_db.initialize()
    work_db.initialize()
    plans.initialize()
    progress.initialize()
    model_usage.initialize()
    calendar.initialize()
    delivery.initialize()
    from agent import consolidation
    consolidation.initialize()
    channels.initialize()
    database.conversations.initialize_shared()
    app = Flask(__name__)
    app.json.sort_keys = False
    app.register_error_handler(HTTPException, http_error)
    app.register_blueprint(chat.router)
    app.register_blueprint(routines.router)
    app.register_blueprint(work.router)
    app.register_blueprint(planning.router)
    app.register_blueprint(reporting.router)
    app.register_blueprint(calendar_routes.router)
    app.register_blueprint(channels.router)

    @app.before_request
    def require_trial_token():
        expected = os.getenv('MAX_API_TOKEN', '')
        if not expected or request.path in ('/health', '/calendar/oauth/callback') or request.path.startswith('/internal/'):
            return None
        supplied = request.headers.get('Authorization', '').removeprefix('Bearer ')
        if not secrets.compare_digest(expected.encode(), supplied.encode()):
            return {'detail': 'Unauthorized'}, 401

    @app.get('/health')
    def health_check():
        return {'status': 'ok'}

    return app
