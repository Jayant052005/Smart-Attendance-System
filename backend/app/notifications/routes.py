"""In-app notifications API routes."""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.notifications.services import (
    dispatch_notifications,
    list_user_notifications,
    mark_all_notifications_read,
    mark_notification_read,
)
from app.pagination import filter_and_paginate
from app.security.authz import require_admin, require_roles

notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@notifications_bp.get("")
@require_roles("admin", "teacher", "student")
def list_notifications_route():
    unread_only = str(request.args.get("unreadOnly") or "").strip().lower() in {"1", "true", "yes"}
    data = list_user_notifications(current_user.id, unread_only=unread_only)
    paged = filter_and_paginate(data["items"], request.args, search_fields=("title", "message"))
    data.update(paged)
    return jsonify(data), 200


@notifications_bp.post("")
@require_admin
def create_notifications_route():
    items = dispatch_notifications(request.get_json(silent=True) or {}, actor_user_id=current_user.id)
    return jsonify({"items": items, "count": len(items)}), 201


@notifications_bp.post("/<int:notification_id>/read")
@notifications_bp.patch("/<int:notification_id>/read")
@require_roles("admin", "teacher", "student")
def read_notification_route(notification_id: int):
    return jsonify({"item": mark_notification_read(notification_id, current_user.id)}), 200


@notifications_bp.post("/read-all")
@require_roles("admin", "teacher", "student")
def read_all_notifications_route():
    return jsonify(mark_all_notifications_read(current_user.id)), 200
