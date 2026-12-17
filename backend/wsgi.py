"""Gunicorn's Flask application entry point."""
from main import create_app

application = create_app()
