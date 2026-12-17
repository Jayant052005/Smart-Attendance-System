"""In-app notification creation, listing, and read-state management."""

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from flask import current_app

from app.errors import ApiError
from app.extensions import db
from app.models.security import Notification
from app.models.user import User
from app.security.audit import record_audit_log


def _to_ist_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    tz = ZoneInfo(str(current_app.config.get("TIMEZONE") or "Asia/Kolkata"))
    return dt.astimezone(tz).isoformat()


def serialize_notification(row: Notification) -> dict[str, Any]:
    return {
        "id": row.id,
        "userId": row.user_id,
        "title": row.title,
        "message": row.message,
        "isRead": row.read_at is not None,
        "readAt": _to_ist_iso(row.read_at),
        "createdAt": _to_ist_iso(row.created_at),
    }


def list_user_notifications(user_id: int, unread_only: bool = False) -> dict[str, Any]:
    query = Notification.query.filter_by(user_id=user_id)
    if unread_only:
        query = query.filter(Notification.read_at.is_(None))
    rows = query.order_by(Notification.created_at.desc(), Notification.id.desc()).all()
    unread_count = Notification.query.filter(
        Notification.user_id == user_id,
        Notification.read_at.is_(None),
    ).count()
    return {
        "unreadCount": unread_count,
        "items": [serialize_notification(r) for r in rows],
    }


def dispatch_notifications(payload: Mapping[str, Any], actor_user_id: int) -> list[dict[str, Any]]:
    title = str(payload.get("title") or "").strip()
    message = str(payload.get("message") or "").strip()
    field_errors = {}
    if not title:
        field_errors["title"] = "Notification title is required."
    if not message:
        field_errors["message"] = "Notification message is required."
    if field_errors:
        raise ApiError("Validation failed.", status_code=422, code="VALIDATION_ERROR", field_errors=field_errors)

    target_user_ids: list[int] = []
    if payload.get("userId") is not None:
        try:
            uid = int(payload["userId"])
        except (TypeError, ValueError) as exc:
            raise ApiError("Invalid userId.", status_code=422, code="VALIDATION_ERROR") from exc
        if not db.session.get(User, uid):
            raise ApiError("Recipient user not found.", status_code=404, code="NOT_FOUND")
        target_user_ids.append(uid)
    elif isinstance(payload.get("userIds"), list) and payload["userIds"]:
        for raw_uid in payload["userIds"]:
            try:
                uid = int(raw_uid)
            except (TypeError, ValueError) as exc:
                raise ApiError("Invalid userIds entry.", status_code=422, code="VALIDATION_ERROR") from exc
            if not db.session.get(User, uid):
                raise ApiError(f"Recipient user {uid} not found.", status_code=404, code="NOT_FOUND")
            if uid not in target_user_ids:
                target_user_ids.append(uid)
    elif payload.get("role"):
        role = str(payload["role"]).strip().lower()
        users = User.query.filter_by(role=role, is_active=True).all()
        target_user_ids = [u.id for u in users]
        if not target_user_ids:
            raise ApiError("No active recipients matched that role.", status_code=404, code="NOT_FOUND")
    else:
        raise ApiError(
            "Provide userId, userIds, or role to target notifications.",
            status_code=422,
            code="VALIDATION_ERROR",
        )

    created: list[Notification] = []
    for uid in target_user_ids:
        row = Notification(user_id=uid, title=title, message=message)
        db.session.add(row)
        created.append(row)
    db.session.flush()

    record_audit_log(
        actor_user_id=actor_user_id,
        action="notification.dispatched",
        entity_type="notification",
        entity_id=created[0].id if created else None,
        new_values={"recipientCount": len(created), "title": title},
    )
    db.session.commit()
    return [serialize_notification(r) for r in created]


def mark_notification_read(notification_id: int, user_id: int) -> dict[str, Any]:
    row = db.session.get(Notification, notification_id)
    if not row:
        raise ApiError("Notification not found.", status_code=404, code="NOT_FOUND")
    if row.user_id != user_id:
        raise ApiError(
            "You do not have permission to update another user's notification.",
            status_code=403,
            code="FORBIDDEN",
        )
    if row.read_at is None:
        row.read_at = datetime.now(timezone.utc)
        db.session.commit()
    return serialize_notification(row)


def mark_all_notifications_read(user_id: int) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    rows = Notification.query.filter(
        Notification.user_id == user_id,
        Notification.read_at.is_(None),
    ).all()
    for row in rows:
        row.read_at = now
    db.session.commit()
    return {"ok": True, "markedCount": len(rows)}
