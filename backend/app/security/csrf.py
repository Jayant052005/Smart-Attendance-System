"""Cookie-authenticated CSRF protection (double-submit signed token)."""

import secrets
from flask import current_app, request
from flask_login import current_user

from app.errors import ApiError

CSRF_COOKIE_NAME = "sc_csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CSRF_EXEMPT_PATHS = {"/api/v1/auth/login", "/api/v1/auth/csrf"}


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def attach_csrf_cookie(response, token: str):
    response.set_cookie(
        CSRF_COOKIE_NAME,
        token,
        httponly=False,  # Readable by same-origin JS to send in X-CSRF-Token header
        samesite=current_app.config.get("SESSION_COOKIE_SAMESITE", "Lax"),
        secure=current_app.config.get("SESSION_COOKIE_SECURE", False),
    )
    return response


def verify_csrf_on_write():
    if not current_app.config.get("CSRF_ENABLED", True):
        return
    if request.method not in UNSAFE_METHODS:
        return
    if request.path in CSRF_EXEMPT_PATHS:
        return
    if not current_user.is_authenticated:
        return

    cookie_token = request.cookies.get(CSRF_COOKIE_NAME, "")
    header_token = request.headers.get(CSRF_HEADER_NAME, "")
    if not cookie_token or not header_token or not secrets.compare_digest(cookie_token, header_token):
        raise ApiError(
            "CSRF token missing or invalid.",
            status_code=403,
            code="CSRF_FAILED",
        )
