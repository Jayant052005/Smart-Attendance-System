"""Admin and Teacher Attendance Session API routes."""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.pagination import filter_and_paginate
from app.security.authz import get_authenticated_teacher, require_admin, require_roles
from app.sessions.services import (
    activate_session,
    cancel_session,
    close_session,
    create_session,
    generate_sessions,
    get_session_detail,
    get_teacher_sessions_payload,
    list_sessions,
    mark_session_not_conducted,
)

admin_sessions_bp = Blueprint("admin_sessions", __name__, url_prefix="/admin")
teacher_sessions_bp = Blueprint("teacher_sessions", __name__)


# --- Admin Session Management ---
@admin_sessions_bp.get("/sessions")
@require_admin
def admin_list_sessions_route():
    return jsonify(
        filter_and_paginate(
            list_sessions(request.args),
            request.args,
            search_fields=("className", "subjectCode", "subjectName", "teacherName", "room", "sessionDate"),
        )
    ), 200


@admin_sessions_bp.post("/sessions/generate")
@require_admin
def admin_generate_sessions_route():
    result = generate_sessions(request.get_json(silent=True) or {}, actor_user_id=current_user.id)
    return jsonify(result), 200


@admin_sessions_bp.post("/sessions")
@require_admin
def admin_create_session_route():
    item = create_session(request.get_json(silent=True) or {}, actor_user_id=current_user.id)
    return jsonify({"item": item}), 201


@admin_sessions_bp.get("/sessions/<int:session_id>")
@require_admin
def admin_get_session_route(session_id: int):
    return jsonify({"item": get_session_detail(session_id)}), 200


@admin_sessions_bp.post("/sessions/<int:session_id>/activate")
@require_admin
def admin_activate_session_route(session_id: int):
    item = activate_session(session_id, actor_user_id=current_user.id)
    return jsonify({"item": item, "sessionState": item["sessionState"]}), 200


@admin_sessions_bp.post("/sessions/<int:session_id>/close")
@require_admin
def admin_close_session_route(session_id: int):
    item = close_session(session_id, actor_user_id=current_user.id)
    return jsonify({"item": item, "sessionState": item["sessionState"]}), 200


@admin_sessions_bp.post("/sessions/<int:session_id>/cancel")
@require_admin
def admin_cancel_session_route(session_id: int):
    item = cancel_session(
        session_id,
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
    )
    return jsonify({"item": item, "sessionState": item["sessionState"]}), 200


@admin_sessions_bp.post("/sessions/<int:session_id>/not-conducted")
@require_admin
def admin_not_conducted_session_route(session_id: int):
    item = mark_session_not_conducted(
        session_id,
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
    )
    return jsonify(
        {
            "item": item,
            "sessionState": item["sessionState"],
            "notConductedReason": item["notConductedReason"],
        }
    ), 200


# --- Teacher Session Management ---
@teacher_sessions_bp.get("/teacher/sessions")
@teacher_sessions_bp.get("/teachers/me/sessions")
@require_roles("teacher")
def teacher_list_sessions_route():
    data = get_teacher_sessions_payload(request.args)
    paged = filter_and_paginate(
        data["items"],
        request.args,
        search_fields=("className", "subjectCode", "subjectName", "room", "sessionDate"),
    )
    data.update(paged)
    data["assignedSessions"] = paged["items"]
    return jsonify(data), 200


@teacher_sessions_bp.post("/teacher/sessions")
@teacher_sessions_bp.post("/teachers/me/sessions")
@require_roles("teacher")
def teacher_create_session_route():
    teacher = get_authenticated_teacher()
    item = create_session(
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
        actor_teacher=teacher,
    )
    return jsonify({"item": item}), 201


@teacher_sessions_bp.get("/teacher/sessions/<int:session_id>")
@teacher_sessions_bp.get("/teachers/me/sessions/<int:session_id>")
@require_roles("teacher")
def teacher_get_session_route(session_id: int):
    teacher = get_authenticated_teacher()
    return jsonify({"item": get_session_detail(session_id, actor_teacher=teacher)}), 200


@teacher_sessions_bp.post("/teacher/sessions/<int:session_id>/activate")
@teacher_sessions_bp.post("/teachers/me/sessions/<int:session_id>/activate")
@require_roles("teacher")
def teacher_activate_session_route(session_id: int):
    teacher = get_authenticated_teacher()
    item = activate_session(session_id, actor_user_id=current_user.id, actor_teacher=teacher)
    return jsonify({"item": item, "sessionState": item["sessionState"]}), 200


@teacher_sessions_bp.post("/teacher/sessions/<int:session_id>/close")
@teacher_sessions_bp.post("/teachers/me/sessions/<int:session_id>/close")
@require_roles("teacher")
def teacher_close_session_route(session_id: int):
    teacher = get_authenticated_teacher()
    item = close_session(session_id, actor_user_id=current_user.id, actor_teacher=teacher)
    return jsonify({"item": item, "sessionState": item["sessionState"]}), 200


@teacher_sessions_bp.post("/teacher/sessions/<int:session_id>/cancel")
@teacher_sessions_bp.post("/teachers/me/sessions/<int:session_id>/cancel")
@require_roles("teacher")
def teacher_cancel_session_route(session_id: int):
    teacher = get_authenticated_teacher()
    item = cancel_session(
        session_id,
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
        actor_teacher=teacher,
    )
    return jsonify({"item": item, "sessionState": item["sessionState"]}), 200


@teacher_sessions_bp.post("/teacher/sessions/<int:session_id>/not-conducted")
@teacher_sessions_bp.post("/teachers/me/sessions/<int:session_id>/not-conducted")
@require_roles("teacher")
def teacher_not_conducted_session_route(session_id: int):
    teacher = get_authenticated_teacher()
    item = mark_session_not_conducted(
        session_id,
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
        actor_teacher=teacher,
    )
    return jsonify(
        {
            "item": item,
            "sessionState": item["sessionState"],
            "notConductedReason": item["notConductedReason"],
        }
    ), 200
