"""Admin Timetable, Holiday, and Schedule Exception API routes."""

from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user

from app.extensions import db
from app.pagination import filter_and_paginate
from app.security.audit import record_audit_log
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
    from app.academics.services import get_academic_catalog
    from app.teachers.services import list_assignments, list_teachers

    res = filter_and_paginate(
        list_timetable_entries(request.args),
        request.args,
        search_fields=("className", "subjectCode", "subjectName", "teacherName", "room", "day"),
    )
    catalog = get_academic_catalog()
    res["departments"] = catalog["departments"]
    res["programs"] = catalog["programs"]
    res["classes"] = catalog["classes"]
    res["subjects"] = catalog["subjects"]
    res["teachers"] = list_teachers({"perPage": 200})["items"]
    res["assignments"] = list_assignments({})
    return jsonify(res), 200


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
    paged = filter_and_paginate(list_holidays(), request.args, search_fields=("name", "description", "date"))
    paged["weekendSettings"] = current_app.config.get("WEEKEND_POLICY", {"saturdayOff": True, "sundayOff": True})
    return jsonify(paged), 200


@admin_timetable_bp.put("/weekend-policy")
@require_admin
def update_weekend_policy_route():
    payload = request.get_json(silent=True) or {}
    old_policy = dict(current_app.config.get("WEEKEND_POLICY", {"saturdayOff": True, "sundayOff": True}))
    new_policy = {
        "saturdayOff": bool(payload.get("saturdayOff", old_policy["saturdayOff"])),
        "sundayOff": bool(payload.get("sundayOff", old_policy["sundayOff"])),
    }
    current_app.config["WEEKEND_POLICY"] = new_policy
    record_audit_log(
        actor_user_id=current_user.id,
        action="weekend_policy.updated",
        entity_type="weekend_policy",
        old_values=old_policy,
        new_values=new_policy,
    )
    db.session.commit()
    return jsonify(new_policy), 200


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
    return jsonify(
        filter_and_paginate(
            list_timetable_exceptions(entry_id),
            request.args,
            search_fields=("exceptionType", "reason", "exceptionDate"),
        )
    ), 200


@admin_timetable_bp.post("/timetable-exceptions")
@require_admin
def create_exception_route():
    item = create_timetable_exception(request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 201


@admin_timetable_bp.delete("/timetable-exceptions/<int:exception_id>")
@require_admin
def delete_exception_route(exception_id: int):
    return jsonify(delete_timetable_exception(exception_id, current_user.id)), 200
