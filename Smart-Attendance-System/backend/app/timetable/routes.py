"""Admin Timetable, Holiday, and Schedule Exception API routes."""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.security.authz import require_admin
from app.timetable.services import (
    create_timetable_exception,
    deactivate_timetable_entry,
    delete_holiday,
    delete_timetable_exception,
    list_holidays,
    list_timetable_entries,
    list_timetable_exceptions,
    save_holiday,
    save_timetable_entry,
)

admin_timetable_bp = Blueprint("admin_timetable", __name__, url_prefix="/admin")


@admin_timetable_bp.get("/timetable")
@require_admin
def list_timetable_route():
    return jsonify({"items": list_timetable_entries(request.args)}), 200


@admin_timetable_bp.post("/timetable")
@require_admin
def create_timetable_route():
    item = save_timetable_entry(None, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 201


@admin_timetable_bp.put("/timetable/<int:entry_id>")
@require_admin
def update_timetable_route(entry_id: int):
    item = save_timetable_entry(entry_id, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 200


@admin_timetable_bp.delete("/timetable/<int:entry_id>")
@require_admin
def delete_timetable_route(entry_id: int):
    return jsonify(deactivate_timetable_entry(entry_id, current_user.id)), 200


@admin_timetable_bp.get("/holidays")
@require_admin
def list_holidays_route():
    return jsonify({"items": list_holidays()}), 200


@admin_timetable_bp.post("/holidays")
@require_admin
def create_holiday_route():
    item = save_holiday(None, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 201


@admin_timetable_bp.put("/holidays/<int:holiday_id>")
@require_admin
def update_holiday_route(holiday_id: int):
    item = save_holiday(holiday_id, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 200


@admin_timetable_bp.delete("/holidays/<int:holiday_id>")
@require_admin
def delete_holiday_route(holiday_id: int):
    return jsonify(delete_holiday(holiday_id, current_user.id)), 200


@admin_timetable_bp.get("/timetable-exceptions")
@require_admin
def list_exceptions_route():
    entry_id = request.args.get("timetableEntryId", type=int)
    return jsonify({"items": list_timetable_exceptions(entry_id)}), 200


@admin_timetable_bp.post("/timetable-exceptions")
@require_admin
def create_exception_route():
    item = create_timetable_exception(request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 201


@admin_timetable_bp.delete("/timetable-exceptions/<int:exception_id>")
@require_admin
def delete_exception_route(exception_id: int):
    return jsonify(delete_timetable_exception(exception_id, current_user.id)), 200
