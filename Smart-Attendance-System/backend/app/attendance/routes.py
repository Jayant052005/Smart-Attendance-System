"""Teacher QR scanning and attendance summary API routes."""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.attendance.services import get_session_attendance_summary, record_qr_scan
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
