"""HTTPS deployment guardrails and HTTP security response headers."""

from flask import Flask, current_app, request

from app.errors import ApiError

INSECURE_PLACEHOLDER_SECRETS = {
    "",
    "dev-insecure-secret-change-me",
    "replace-with-a-long-random-secret-key",
    "replace-with-a-long-random-qr-hmac-secret",
}


def is_https_request() -> bool:
    if request.is_secure:
        return True
    forwarded_proto = request.headers.get("X-Forwarded-Proto", "")
    first_proto = forwarded_proto.split(",")[0].strip().lower()
    return first_proto == "https"


def enforce_https_request():
    if not current_app.config.get("REQUIRE_HTTPS", False):
        return
    if is_https_request():
        return
    raise ApiError(
        "HTTPS is required for this endpoint.",
        status_code=403,
        code="HTTPS_REQUIRED",
    )


def apply_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if is_https_request() or current_app.config.get("SESSION_COOKIE_SECURE") or current_app.config.get("REQUIRE_HTTPS"):
        response.headers.setdefault(
            "Strict-Transport-Security",
            "max-age=31536000; includeSubDomains",
        )
    return response


def validate_production_security(app: Flask) -> None:
    """Fail fast if production configuration violates HTTPS/secret/CORS requirements."""
    secret_key = str(app.config.get("SECRET_KEY") or "")
    qr_secret = str(app.config.get("QR_HMAC_SECRET") or "")

    if secret_key in INSECURE_PLACEHOLDER_SECRETS or len(secret_key) < 32:
        raise RuntimeError(
            "Production SECRET_KEY must be a non-default secret of at least 32 characters."
        )
    if qr_secret in INSECURE_PLACEHOLDER_SECRETS or len(qr_secret) < 32:
        raise RuntimeError(
            "Production QR_HMAC_SECRET must be a non-default secret of at least 32 characters."
        )
    if not app.config.get("SESSION_COOKIE_SECURE", False):
        raise RuntimeError("Production requires SESSION_COOKIE_SECURE=True.")
    if not app.config.get("SESSION_COOKIE_HTTPONLY", True):
        raise RuntimeError("Production requires SESSION_COOKIE_HTTPONLY=True.")
    if not app.config.get("REQUIRE_HTTPS", False):
        raise RuntimeError("Production requires REQUIRE_HTTPS=True.")

    origins = app.config.get("CORS_ORIGINS") or []
    for origin in origins:
        if origin == "*" or origin.lower().startswith("http://"):
            raise RuntimeError(
                f"Insecure production CORS origin '{origin}'. Only explicit HTTPS origins are permitted."
            )
