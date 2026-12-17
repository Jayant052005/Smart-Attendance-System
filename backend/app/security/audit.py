"""Audit logging helper (never stores passwords, secrets, or raw QR credentials)."""

from typing import Any

from app.extensions import db
from app.models.security import AuditLog

REDACTED_KEYS_LOWER = {
    "password",
    "password_hash",
    "secret",
    "secret_key",
    "qr_hmac_secret",
    "token",
    "csrftoken",
    "csrf_token",
    "qrcredential",
    "qr_credential",
    "rawcredential",
    "raw_credential",
    "identifier_hash",
    "identifierhash",
    "qrcode",
    "qr_code",
    "apikey",
    "api_key",
    "authorization",
}


def sanitize_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: ("[REDACTED]" if str(k).lower() in REDACTED_KEYS_LOWER else sanitize_value(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [sanitize_value(item) for item in value]
    return value


def _sanitize(data: dict | None) -> dict | None:
    if not data:
        return None
    sanitized = sanitize_value(data)
    return sanitized if isinstance(sanitized, dict) else None


def record_audit_log(
    *,
    actor_user_id: int | None,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    old_values: dict | None = None,
    new_values: dict | None = None,
    reason: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_values=_sanitize(old_values),
        new_values=_sanitize(new_values),
        reason=reason,
    )
    db.session.add(entry)
    return entry
