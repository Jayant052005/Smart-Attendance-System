"""Student, Teacher, and Admin attendance reporting and export API routes."""

from flask import Blueprint, Response, jsonify, request

from app.reports.services import (
    export_admin_report_bytes,
    export_student_report_bytes,
    export_teacher_report_bytes,
    get_admin_attendance_report,
    get_admin_grouped_report,
    get_admin_overview_analytics,
    get_admin_students_report,
    get_student_attendance_report,
    get_teacher_class_attendance_report,
    get_teacher_reports,
)
from app.security.authz import get_authenticated_student, get_authenticated_teacher, require_admin, require_roles

student_reports_bp = Blueprint("student_reports", __name__, url_prefix="/student")
teacher_reports_bp = Blueprint("teacher_reports", __name__)
admin_reports_bp = Blueprint("admin_reports", __name__, url_prefix="/admin")


def _file_response(data: bytes, mimetype: str, filename: str) -> Response:
    resp = Response(data, status=200, mimetype=mimetype)
    resp.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


# --- Student Reports ---
@student_reports_bp.get("/attendance")
@student_reports_bp.get("/me/attendance")
@student_reports_bp.get("/reports")
@student_reports_bp.get("/me/attendance/summary")
@require_roles("student")
def student_reports_route():
    student = get_authenticated_student()
    return jsonify(get_student_attendance_report(student, request.args)), 200


@student_reports_bp.get("/reports/export")
@require_roles("student")
def student_export_route():
    student = get_authenticated_student()
    fmt = request.args.get("format", "xlsx")
    payload, mimetype, ext = export_student_report_bytes(student, request.args, fmt)
    return _file_response(payload, mimetype, f"student-attendance-report.{ext}")


# --- Teacher Reports ---
@teacher_reports_bp.get("/teacher/reports")
@require_roles("teacher")
def teacher_reports_route():
    teacher = get_authenticated_teacher()
    return jsonify(get_teacher_reports(teacher, request.args)), 200


@teacher_reports_bp.get("/teacher/classes/<int:class_id>/attendance")
@teacher_reports_bp.get("/teachers/me/classes/<int:class_id>/attendance")
@require_roles("teacher")
def teacher_class_attendance_route(class_id: int):
    return jsonify(get_teacher_class_attendance_report(class_id, request.args)), 200


@teacher_reports_bp.get("/teacher/reports/export")
@require_roles("teacher")
def teacher_export_route():
    teacher = get_authenticated_teacher()
    fmt = request.args.get("format", "xlsx")
    payload, mimetype, ext = export_teacher_report_bytes(teacher, request.args, fmt)
    return _file_response(payload, mimetype, f"teacher-attendance-report.{ext}")


# --- Admin Reports & Analytics ---
@admin_reports_bp.get("/dashboard")
@admin_reports_bp.get("/reports/overview")
@require_admin
def admin_overview_route():
    return jsonify(get_admin_overview_analytics(request.args)), 200


@admin_reports_bp.get("/reports")
@admin_reports_bp.get("/reports/attendance")
@require_admin
def admin_attendance_report_route():
    return jsonify(get_admin_attendance_report(request.args)), 200


@admin_reports_bp.get("/reports/subjects")
@require_admin
def admin_subject_report_route():
    return jsonify(get_admin_grouped_report("subjects", request.args)), 200


@admin_reports_bp.get("/reports/classes")
@require_admin
def admin_class_report_route():
    return jsonify(get_admin_grouped_report("classes", request.args)), 200


@admin_reports_bp.get("/reports/teachers")
@require_admin
def admin_teacher_report_route():
    return jsonify(get_admin_grouped_report("teachers", request.args)), 200


@admin_reports_bp.get("/reports/monthly")
@require_admin
def admin_monthly_report_route():
    return jsonify(get_admin_grouped_report("monthly", request.args)), 200


@admin_reports_bp.get("/reports/semesters")
@require_admin
def admin_semester_report_route():
    return jsonify(get_admin_grouped_report("semesters", request.args)), 200


@admin_reports_bp.get("/reports/students")
@require_admin
def admin_students_report_route():
    return jsonify(get_admin_students_report(request.args)), 200


@admin_reports_bp.get("/reports/export")
@require_admin
def admin_export_report_route():
    fmt = request.args.get("format", "xlsx")
    report_type = request.args.get("reportType", "attendance")
    payload, mimetype, ext = export_admin_report_bytes(report_type, request.args, fmt)
    return _file_response(payload, mimetype, f"admin-{report_type}-report.{ext}")


@admin_reports_bp.get("/students/export")
@require_admin
def admin_export_students_route():
    fmt = request.args.get("format", "xlsx")
    payload, mimetype, ext = export_admin_report_bytes("students", request.args, fmt)
    return _file_response(payload, mimetype, f"students-attendance-directory.{ext}")
