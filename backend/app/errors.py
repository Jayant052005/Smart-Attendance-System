"""Centralized API error classes and JSON error handlers."""

from flask import jsonify
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    """Domain/HTTP error rendered in the standard frontend API contract format."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        code: str = "BAD_REQUEST",
        field_errors: dict[str, str] | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.field_errors = field_errors


def _error_response(
    message: str,
    status_code: int,
    code: str,
    field_errors: dict[str, str] | None = None,
):
    payload: dict = {"message": message, "code": code}
    if field_errors:
        payload["fieldErrors"] = field_errors
    return jsonify(payload), status_code


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(err: ApiError):
        return _error_response(err.message, err.status_code, err.code, err.field_errors)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
            409: "CONFLICT",
            413: "PAYLOAD_TOO_LARGE",
            415: "UNSUPPORTED_MEDIA_TYPE",
            422: "VALIDATION_ERROR",
            429: "TOO_MANY_REQUESTS",
        }
        return _error_response(
            err.description or "Request failed.",
            err.code or 500,
            code_map.get(err.code, "HTTP_ERROR"),
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        app.logger.exception("Unhandled server exception: %s", type(err).__name__)
        return _error_response(
            "An unexpected server error occurred.",
            500,
            "INTERNAL_SERVER_ERROR",
        )
