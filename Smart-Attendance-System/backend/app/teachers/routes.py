"""Admin Teacher/Assignment API routes and Teacher-scoped API routes."""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.errors import ApiError
from app.security.authz import require_admin, require_roles
from app.teachers.services import (
    create_teacher_assignment,
    deactivate_assignment,
    get_assigned_class_student_detail,
    get_assigned_class_students,
    get_my_assigned_classes,
    get_my_assignments,
    get_my_timetable,
    list_assignments,
    list_teachers,
    register_teacher,
    serialize_teacher,
    set_teacher_status,
    update_teacher,
)
from app.extensions import db
from app.models.profiles import Teacher

admin_teachers_bp = Blueprint("admin_teachers", __name__, url_prefix="/admin")
teacher_portal_bp = Blueprint("teacher_portal", __name__)


def _extract_is_active(payload: dict) -> bool:
    if "isActive" in payload:
        return bool(payload["isActive"])
    if "status" in payload:
        return str(payload["status"]).strip().lower() == "active"
    raise ApiError("Provide isActive or status.", status_code=422, code="VALIDATION_ERROR")


# --- Admin Teacher Management ---
@admin_teachers_bp.get("/teachers")
@require_admin
def list_teachers_route():
    return jsonify(list_teachers(request.args)), 200


@admin_teachers_bp.post("/teachers")
@require_admin
def create_teacher_route():
    item = register_teacher(request.get_json(silent=True) or {}, actor_user_id=current_user.id)
    return jsonify({"item": item}), 201


@admin_teachers_bp.get("/teachers/<int:teacher_id>")
@require_admin
def get_teacher_route(teacher_id: int):
    teacher = db.session.get(Teacher, teacher_id)
    if not teacher:
        raise ApiError("Teacher not found.", status_code=404, code="NOT_FOUND")
    return jsonify({"item": serialize_teacher(teacher)}), 200


@admin_teachers_bp.put("/teachers/<int:teacher_id>")
@require_admin
def update_teacher_route(teacher_id: int):
    item = update_teacher(teacher_id, request.get_json(silent=True) or {}, actor_user_id=current_user.id)
    return jsonify({"item": item}), 200


@admin_teachers_bp.patch("/teachers/<int:teacher_id>/status")
@require_admin
def status_teacher_route(teacher_id: int):
    is_active = _extract_is_active(request.get_json(silent=True) or {})
    return jsonify({"item": set_teacher_status(teacher_id, is_active, current_user.id)}), 200


# --- Admin Teacher Assignments ---
@admin_teachers_bp.get("/assignments")
@require_admin
def list_assignments_route():
    return jsonify({"items": list_assignments(request.args)}), 200


@admin_teachers_bp.post("/assignments")
@admin_teachers_bp.post("/teacher-assignments")
@require_admin
def create_assignment_route():
    item = create_teacher_assignment(request.get_json(silent=True) or {}, actor_user_id=current_user.id)
    return jsonify({"item": item}), 201


@admin_teachers_bp.get("/teachers/<int:teacher_id>/assignments")
@require_admin
def list_specific_teacher_assignments_route(teacher_id: int):
    if not db.session.get(Teacher, teacher_id):
        raise ApiError("Teacher not found.", status_code=404, code="NOT_FOUND")
    return jsonify({"items": list_assignments({"teacherId": teacher_id})}), 200


@admin_teachers_bp.post("/teachers/<int:teacher_id>/assignments")
@require_admin
def assign_specific_teacher_route(teacher_id: int):
    item = create_teacher_assignment(
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
        teacher_id_override=teacher_id,
    )
    return jsonify({"item": item}), 201


@admin_teachers_bp.delete("/assignments/<int:assignment_id>")
@require_admin
def delete_assignment_route(assignment_id: int):
    item = deactivate_assignment(assignment_id, actor_user_id=current_user.id)
    return jsonify({"ok": True, "item": item}), 200


# --- Teacher-Scoped Portal Routes ---
@teacher_portal_bp.get("/teachers/me/assignments")
@teacher_portal_bp.get("/teacher/me/assignments")
@require_roles("teacher")
def my_assignments_route():
    return jsonify({"items": get_my_assignments()}), 200


@teacher_portal_bp.get("/teachers/me/classes")
@teacher_portal_bp.get("/teacher/classes")
@require_roles("teacher")
def my_classes_route():
    return jsonify({"items": get_my_assigned_classes()}), 200


@teacher_portal_bp.get("/teachers/me/classes/<int:class_id>/students")
@require_roles("teacher")
def my_class_students_route(class_id: int):
    return jsonify(get_assigned_class_students(class_id, search_q=request.args.get("q"))), 200


@teacher_portal_bp.get("/teachers/me/classes/<int:class_id>/students/<int:student_id>")
@require_roles("teacher")
def my_class_student_detail_route(class_id: int, student_id: int):
    return jsonify(get_assigned_class_student_detail(class_id, student_id)), 200


@teacher_portal_bp.get("/teachers/me/timetable")
@teacher_portal_bp.get("/teacher/timetable")
@require_roles("teacher")
def my_timetable_route():
    return jsonify({"items": get_my_timetable()}), 200
