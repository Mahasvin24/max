"""Keep the JSON validation and error shape shared by the Flask endpoints."""
from functools import wraps

from flask import jsonify, request
from pydantic import ValidationError
from werkzeug.exceptions import BadRequest, HTTPException, UnsupportedMediaType


def body(model):
    def decorate(view):
        @wraps(view)
        def validated(*args, **kwargs):
            try:
                value = model.model_validate(request.get_json())
            except (BadRequest, UnsupportedMediaType):
                return jsonify(detail='Expected a valid JSON body'), 422
            except ValidationError as error:
                return jsonify(detail=error.errors(include_context=False, include_url=False)), 422
            return view(*args, body=value, **kwargs)
        return validated
    return decorate


def query(name, *, boolean=False, default=None):
    value = request.args.get(name, default)
    if value is None:
        return invalid_query(name)
    if boolean:
        if str(value).lower() in ('true', '1', 'yes', 'on'):
            return True
        if str(value).lower() in ('false', '0', 'no', 'off'):
            return False
        return invalid_query(name)
    try:
        return int(value)
    except (ValueError, TypeError):
        return invalid_query(name)


def invalid_query(name):
    from werkzeug.exceptions import UnprocessableEntity
    raise UnprocessableEntity(description=f'Invalid or missing query parameter: {name}')


def http_error(error: HTTPException):
    response = error.get_response()
    response.data = jsonify(detail=error.description).get_data()
    response.content_type = 'application/json'
    return response
