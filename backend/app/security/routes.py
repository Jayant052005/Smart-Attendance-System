"""Admin Audit Log inspection and security configuration status routes."""

from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user

from app.errors import ApiError
from app.extensions import db
from app.models.security import AuditLog
from app.security.audit import record_audit_log
from app.security.authz import require_admin

admin_security_bp = Blueprint("admin_security", __name__, url_prefix="/admin")


def _parse_date(value: str | None, field_name: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ApiError(f"Invalid date for {field_name}. Expected YYYY-MM-DD.", status_code=422, code="VALIDATION_ERROR") from exc


def _to_ist_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    tz = ZoneInfo(str(current_app.config.get("TIMEZONE") or "Asia/Kolkata"))
    return dt.astimezone(tz).isoformat()


@admin_security_bp.get("/audit-logs")
@require_admin
def list_audit_logs_route():
    query = AuditLog.query

    action = (request.args.get("action") or "").strip()
    if action:
        query = query.filter(AuditLog.action == action)

    entity_type = (request.args.get("entityType") or "").strip()
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)

    entity_id = request.args.get("entityId", type=int)
    if entity_id is not None:
        query = query.filter(AuditLog.entity_id == entity_id)

    actor_user_id = request.args.get("actorUserId", type=int)
    if actor_user_id is not None:
        query = query.filter(AuditLog.actor_user_id == actor_user_id)

    date_from = _parse_date(request.args.get("dateFrom"), "dateFrom")
    date_to = _parse_date(request.args.get("dateTo"), "dateTo")
    if date_from:
        start_utc = datetime.combine(date_from, datetime.min.time(), tzinfo=ZoneInfo("Asia/Kolkata")).astimezone(timezone.utc)
        query = query.filter(AuditLog.occurred_at >= start_utc)
    if date_to:
        end_utc = datetime.combine(date_to, datetime.max.time(), tzinfo=ZoneInfo("Asia/Kolkata")).astimezone(timezone.utc)
        query = query.filter(AuditLog.occurred_at <= end_utc)

    page = max(1, request.args.get("page", default=1, type=int) or 1)
    per_page = min(100, max(1, request.args.get("perPage", default=25, type=int) or 25))
    total = query.count()
    rows = (
        query.order_by(AuditLog.occurred_at.desc(), AuditLog.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    items = [
        {
            "id": row.id,
            "actorUserId": row.actor_user_id,
            "action": row.action,
            "entityType": row.entity_type,
            "entityId": row.entity_id,
            "oldValues": row.old_values,
            "newValues": row.new_values,
            "reason": row.reason,
            "occurredAt": _to_ist_iso(row.occurred_at),
        }
        for row in rows
    ]
    return jsonify({"items": items, "total": total, "page": page, "perPage": per_page}), 200


@admin_security_bp.get("/security-status")
@require_admin
def security_status_route():
    return (
        jsonify(
            {
                "csrfEnabled": bool(current_app.config.get("CSRF_ENABLED", True)),
                "sessionCookieHttpOnly": bool(current_app.config.get("SESSION_COOKIE_HTTPONLY", True)),
                "sessionCookieSameSite": current_app.config.get("SESSION_COOKIE_SAMESITE", "Lax"),
                "sessionCookieSecure": bool(current_app.config.get("SESSION_COOKIE_SECURE", False)),
                "requireHttps": bool(current_app.config.get("REQUIRE_HTTPS", False)),
                "debug": bool(current_app.debug),
                "maxContentLength": current_app.config.get("MAX_CONTENT_LENGTH"),
            }
        ),
        200,
    )


def _default_admin_settings() -> dict:
    return dict(
        current_app.config.get(
            "ADMIN_SETTINGS",
            {
                "institutionName": "Smart College",
                "timezone": str(current_app.config.get("TIMEZONE") or "Asia/Kolkata"),
                "qrRotationDays": 90,
                "sessionGraceMinutes": 10,
                "allowManualFallback": True,
                "autoMarkAbsent": False,
            },
        )
    )


@admin_security_bp.get("/settings")
@require_admin
def get_admin_settings_route():
    return jsonify({"settings": _default_admin_settings()}), 200


@admin_security_bp.put("/settings")
@require_admin
def save_admin_settings_route():
    payload = request.get_json(silent=True) or {}
    old_settings = _default_admin_settings()
    updated = {
        **old_settings,
        **{k: v for k, v in payload.items() if v is not None},
    }
    current_app.config["ADMIN_SETTINGS"] = updated
    record_audit_log(
        actor_user_id=current_user.id,
        action="admin.settings_updated",
        entity_type="settings",
        old_values=old_settings,
        new_values=updated,
    )
    db.session.commit()
    return jsonify({"settings": updated}), 200
