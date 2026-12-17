"""Admin Student Management API routes."""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.errors import ApiError
from app.extensions import db
from app.models.enrollment import StudentEnrollment
from app.models.profiles import Student
from app.security.authz import require_admin
from app.students.services import (
    list_students,
    register_student,
    serialize_student,
    set_student_status,
    transfer_student,
    update_student,
)

admin_students_bp = Blueprint("admin_students", __name__, url_prefix="/admin/students")


@admin_students_bp.post("")
@require_admin
def create_student_route():
    payload = request.get_json(silent=True) or {}
    item = register_student(payload, actor_user_id=current_user.id)
    return jsonify({"item": item}), 201


@admin_students_bp.get("")
@require_admin
def list_students_route():
    result = list_students(request.args)
    return jsonify(result), 200


@admin_students_bp.get("/<int:student_id>")
@require_admin
def get_student_route(student_id: int):
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")
    return jsonify({"item": serialize_student(student)}), 200


@admin_students_bp.get("/<int:student_id>/enrollments")
@require_admin
def get_student_enrollments_route(student_id: int):
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")
    rows = (
        StudentEnrollment.query.filter_by(student_id=student.id)
        .order_by(StudentEnrollment.id.asc())
        .all()
    )
    return jsonify(
        {
            "items": [
                {
                    "id": e.id,
                    "classId": e.class_id,
                    "termId": e.term_id,
                    "enrolledOn": e.enrolled_on.isoformat(),
                    "endedOn": e.ended_on.isoformat() if e.ended_on else None,
                    "status": e.status,
                }
                for e in rows
            ]
        }
    ), 200


@admin_students_bp.put("/<int:student_id>")
@require_admin
def update_student_route(student_id: int):
    payload = request.get_json(silent=True) or {}
    item = update_student(student_id, payload, actor_user_id=current_user.id)
    return jsonify({"item": item}), 200


@admin_students_bp.patch("/<int:student_id>")
@admin_students_bp.patch("/<int:student_id>/status")
@require_admin
def update_student_status_route(student_id: int):
    payload = request.get_json(silent=True) or {}
    if "isActive" in payload:
        is_active = bool(payload["isActive"])
    elif "status" in payload:
        is_active = str(payload["status"]).strip().lower() == "active"
    else:
        raise ApiError("Provide isActive or status.", status_code=422, code="VALIDATION_ERROR")

    item = set_student_status(student_id, is_active, actor_user_id=current_user.id)
    return jsonify({"item": item}), 200


@admin_students_bp.post("/<int:student_id>/transfer")
@require_admin
def transfer_student_route(student_id: int):
    payload = request.get_json(silent=True) or {}
    item = transfer_student(student_id, payload, actor_user_id=current_user.id)
    return jsonify({"item": item}), 200
