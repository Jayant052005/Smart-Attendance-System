"""Teacher QR scanning, class roster, manual attendance, and correction API routes."""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.attendance.services import (
    correct_attendance,
    get_session_attendance_summary,
    get_session_roster,
    list_session_corrections,
    record_qr_scan,
    submit_manual_attendance,
)
from app.pagination import filter_and_paginate
from app.security.authz import get_authenticated_teacher, require_roles

teacher_attendance_bp = Blueprint("teacher_attendance", __name__)


@teacher_attendance_bp.post("/teacher/sessions/<int:session_id>/scan")
@teacher_attendance_bp.post("/teachers/me/sessions/<int:session_id>/scan")
@teacher_attendance_bp.post("/teacher/attendance-sessions/<int:session_id>/scans")
@require_roles("teacher")
def scan_student_qr_route(session_id: int):
    teacher = get_authenticated_teacher()
    result = record_qr_scan(
        session_id,
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
        actor_teacher=teacher,
    )
    return jsonify(result), 200


@teacher_attendance_bp.get("/teacher/sessions/<int:session_id>/summary")
@teacher_attendance_bp.get("/teachers/me/sessions/<int:session_id>/summary")
@teacher_attendance_bp.get("/teacher/attendance-sessions/<int:session_id>/summary")
@require_roles("teacher")
def session_attendance_summary_route(session_id: int):
    teacher = get_authenticated_teacher()
    result = get_session_attendance_summary(session_id, actor_teacher=teacher)
    return jsonify(result), 200


@teacher_attendance_bp.get("/teacher/sessions/<int:session_id>/roster")
@teacher_attendance_bp.get("/teachers/me/sessions/<int:session_id>/roster")
@teacher_attendance_bp.get("/teacher/attendance-sessions/<int:session_id>/roster")
@require_roles("teacher")
def session_roster_route(session_id: int):
    teacher = get_authenticated_teacher()
    result = get_session_roster(session_id, actor_teacher=teacher)
    paged = filter_and_paginate(
        result["items"],
        request.args,
        search_fields=("rollNumber", "institutionalId", "name"),
    )
    result.update(paged)
    result["roster"] = paged["items"]
    return jsonify(result), 200


@teacher_attendance_bp.post("/teacher/sessions/<int:session_id>/attendance")
@teacher_attendance_bp.post("/teachers/me/sessions/<int:session_id>/attendance")
@teacher_attendance_bp.put("/teacher/attendance-sessions/<int:session_id>/manual-attendance")
@teacher_attendance_bp.post("/teacher/attendance-sessions/<int:session_id>/manual-attendance")
@require_roles("teacher")
def submit_manual_attendance_route(session_id: int):
    teacher = get_authenticated_teacher()
    result = submit_manual_attendance(
        session_id,
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
        actor_teacher=teacher,
    )
    return jsonify(result), 200


@teacher_attendance_bp.get("/teacher/sessions/<int:session_id>/corrections")
@teacher_attendance_bp.get("/teachers/me/sessions/<int:session_id>/corrections")
@teacher_attendance_bp.get("/teacher/attendance-sessions/<int:session_id>/corrections")
@require_roles("teacher")
def list_corrections_route(session_id: int):
    teacher = get_authenticated_teacher()
    paged = filter_and_paginate(
        list_session_corrections(session_id, actor_teacher=teacher),
        request.args,
        search_fields=("studentRoll", "studentName", "reason", "editor"),
    )
    return jsonify(paged), 200


@teacher_attendance_bp.post("/teacher/sessions/<int:session_id>/corrections")
@teacher_attendance_bp.post("/teachers/me/sessions/<int:session_id>/corrections")
@teacher_attendance_bp.post("/teacher/attendance-sessions/<int:session_id>/corrections")
@require_roles("teacher")
def create_correction_route(session_id: int):
    teacher = get_authenticated_teacher()
    result = correct_attendance(
        session_id,
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
        actor_teacher=teacher,
    )
    return jsonify(result), 201
