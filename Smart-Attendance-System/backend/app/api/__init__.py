"""API v1 blueprint registration."""

from flask import Blueprint, jsonify

from app.academics import admin_academics_bp
from app.attendance import teacher_attendance_bp
from app.auth import auth_bp
from app.notifications import notifications_bp
from app.qr import admin_qr_bp, student_qr_bp
from app.reports import admin_reports_bp, student_reports_bp, teacher_reports_bp
from app.security.authz import (
    require_admin,
    require_student_ownership,
    require_teacher_class_access,
)
from app.security.routes import admin_security_bp
from app.sessions import admin_sessions_bp, teacher_sessions_bp
from app.students import admin_students_bp
from app.teachers import admin_teachers_bp, teacher_portal_bp
from app.timetable import admin_timetable_bp

api_v1_bp = Blueprint("api_v1", __name__, url_prefix="/api/v1")
api_v1_bp.register_blueprint(auth_bp)
api_v1_bp.register_blueprint(admin_students_bp)
api_v1_bp.register_blueprint(admin_academics_bp)
api_v1_bp.register_blueprint(admin_teachers_bp)
api_v1_bp.register_blueprint(admin_timetable_bp)
api_v1_bp.register_blueprint(teacher_portal_bp)
api_v1_bp.register_blueprint(admin_sessions_bp)
api_v1_bp.register_blueprint(teacher_sessions_bp)
api_v1_bp.register_blueprint(teacher_attendance_bp)
api_v1_bp.register_blueprint(admin_reports_bp)
api_v1_bp.register_blueprint(teacher_reports_bp)
api_v1_bp.register_blueprint(student_reports_bp)
api_v1_bp.register_blueprint(notifications_bp)
api_v1_bp.register_blueprint(admin_security_bp)
api_v1_bp.register_blueprint(admin_qr_bp)
api_v1_bp.register_blueprint(student_qr_bp)


@api_v1_bp.get("/health")
def health_check():
    return jsonify({"status": "ok", "version": "v1"}), 200


@api_v1_bp.get("/admin/auth-check")
@require_admin
def admin_auth_check():
    return jsonify({"ok": True, "scope": "admin"}), 200


@api_v1_bp.get("/teachers/me/classes/<int:class_id>/auth-check")
def teacher_class_auth_check(class_id: int):
    teacher = require_teacher_class_access(class_id)
    return jsonify({"ok": True, "teacherId": teacher.id, "classId": class_id}), 200


@api_v1_bp.get("/student/<int:student_id>/auth-check")
def student_ownership_auth_check(student_id: int):
    student = require_student_ownership(student_id)
    return jsonify({"ok": True, "studentId": student.id}), 200
