"""Flask WSGI entry point. Run the scheduler separately with routine_worker.py."""
from flask import Flask
from werkzeug.exceptions import HTTPException

import database
from database import routines as routine_db
from http_validation import http_error
from routers import chat, routines, work
from database import work as work_db


def create_app():
    database.tables.create_tables()
    routine_db.initialize()
    work_db.initialize()
    app = Flask(__name__)
    app.json.sort_keys = False
    app.register_error_handler(HTTPException, http_error)
    app.register_blueprint(chat.router)
    app.register_blueprint(routines.router)
    app.register_blueprint(work.router)

    @app.get('/health')
    def health_check():
        return {'status': 'ok'}

    return app
