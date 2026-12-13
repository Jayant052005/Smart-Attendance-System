"""Audit logging helper (never stores passwords, secrets, or raw QR credentials)."""

from app.extensions import db
from app.models.security import AuditLog

REDACTED_KEYS = {"password", "password_hash", "secret", "token", "qrCredential", "qr_credential"}


def _sanitize(data: dict | None) -> dict | None:
    if not data:
        return None
    return {
        k: ("[REDACTED]" if k in REDACTED_KEYS else v)
        for k, v in data.items()
    }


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
