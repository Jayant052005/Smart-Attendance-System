"""Student, Teacher, and Admin attendance reporting, portal summary, and export API routes."""

from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, Response, current_app, jsonify, request
from flask_login import current_user

from app.extensions import db
from app.models.academic import AcademicClass, Subject
from app.models.enrollment import StudentEnrollment
from app.models.profiles import Teacher
from app.models.timetable import TimetableEntry
from app.notifications.services import list_user_notifications
from app.pagination import filter_and_paginate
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
from app.security.audit import record_audit_log
from app.security.authz import get_authenticated_student, get_authenticated_teacher, require_admin, require_roles
from app.students.services import serialize_student

student_reports_bp = Blueprint("student_reports", __name__, url_prefix="/student")
teacher_reports_bp = Blueprint("teacher_reports", __name__)
admin_reports_bp = Blueprint("admin_reports", __name__, url_prefix="/admin")

_DAY_NAMES = {
    1: "Monday",
    2: "Tuesday",
    3: "Wednesday",
    4: "Thursday",
    5: "Friday",
    6: "Saturday",
    7: "Sunday",
}


def _file_response(data: bytes, mimetype: str, filename: str) -> Response:
    resp = Response(data, status=200, mimetype=mimetype)
    resp.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


def _build_student_timetable(student_id: int) -> tuple[list[dict], dict[str, list[dict]]]:
    enrollment = StudentEnrollment.query.filter_by(student_id=student_id, status="active").first()
    weekly: dict[str, list[dict]] = {name: [] for name in _DAY_NAMES.values()}
    if not enrollment:
        return [], weekly

    entries = (
        TimetableEntry.query.filter_by(
            class_id=enrollment.class_id,
            term_id=enrollment.term_id,
            is_active=True,
        )
        .order_by(TimetableEntry.day_of_week.asc(), TimetableEntry.starts_at.asc())
        .all()
    )
    items: list[dict] = []
    for entry in entries:
        cls = db.session.get(AcademicClass, entry.class_id)
        subj = db.session.get(Subject, entry.subject_id)
        teacher = db.session.get(Teacher, entry.teacher_id)
        day_name = _DAY_NAMES.get(entry.day_of_week, "")
        slot = {
            "id": entry.id,
            "dayOfWeek": entry.day_of_week,
            "day": day_name,
            "startsAt": entry.starts_at.strftime("%H:%M"),
            "endsAt": entry.ends_at.strftime("%H:%M"),
            "time": f"{entry.starts_at.strftime('%H:%M')} - {entry.ends_at.strftime('%H:%M')}",
            "room": entry.room,
            "classId": entry.class_id,
            "className": cls.name if cls else None,
            "subjectId": entry.subject_id,
            "subjectCode": subj.code if subj else None,
            "subject": subj.name if subj else None,
            "teacherName": teacher.user.full_name if teacher else None,
        }
        items.append(slot)
        if day_name:
            weekly[day_name].append(slot)
    return items, weekly


# --- Student Portal & Reports ---
@student_reports_bp.get("/dashboard")
@require_roles("student")
def student_dashboard_route():
    student = get_authenticated_student()
    enrollment = StudentEnrollment.query.filter_by(student_id=student.id, status="active").first()
    report = get_student_attendance_report(student, request.args)
    items, weekly = _build_student_timetable(student.id)
    tz = ZoneInfo(str(current_app.config.get("TIMEZONE") or "Asia/Kolkata"))
    today_name = _DAY_NAMES.get(datetime.now(tz).isoweekday(), "Monday")
    notifs = list_user_notifications(current_user.id)
    return jsonify(
        {
            "profile": serialize_student(student, enrollment),
            "summary": report["summary"],
            "todayTimetable": weekly.get(today_name, []),
            "recentActivity": notifs["items"][:10],
            "unreadNotifications": notifs["unreadCount"],
        }
    ), 200


@student_reports_bp.get("/timetable")
@require_roles("student")
def student_timetable_route():
    student = get_authenticated_student()
    items, weekly = _build_student_timetable(student.id)
    paged = filter_and_paginate(items, request.args, search_fields=("subjectCode", "subject", "teacherName", "room", "day"))
    paged["weeklyTimetable"] = weekly
    return jsonify(paged), 200


@student_reports_bp.get("/profile")
@require_roles("student")
def get_student_profile_route():
    student = get_authenticated_student()
    enrollment = StudentEnrollment.query.filter_by(student_id=student.id, status="active").first()
    return jsonify({"profile": serialize_student(student, enrollment)}), 200


@student_reports_bp.put("/profile")
@require_roles("student")
def update_student_profile_route():
    student = get_authenticated_student()
    enrollment = StudentEnrollment.query.filter_by(student_id=student.id, status="active").first()
    payload = request.get_json(silent=True) or {}
    old_snap = serialize_student(student, enrollment)
    if "phone" in payload:
        student.user.phone = str(payload.get("phone") or "").strip() or None
    record_audit_log(
        actor_user_id=current_user.id,
        action="student.profile_updated",
        entity_type="student",
        entity_id=student.id,
        old_values=old_snap,
        new_values=serialize_student(student, enrollment),
    )
    db.session.commit()
    return jsonify({"profile": serialize_student(student, enrollment)}), 200


@student_reports_bp.get("/attendance")
@student_reports_bp.get("/me/attendance")
@student_reports_bp.get("/reports")
@student_reports_bp.get("/me/attendance/summary")
@require_roles("student")
def student_reports_route():
    student = get_authenticated_student()
    data = get_student_attendance_report(student, request.args)
    paged = filter_and_paginate(
        data["items"],
        request.args,
        search_fields=("subjectCode", "subject", "className", "date"),
    )
    data.update(paged)
    data["records"] = paged["items"]
    return jsonify(data), 200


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
    from app.models.academic import AcademicClass, AcademicTerm, Department, Program, Subject
    from app.models.enrollment import TeacherAssignment

    teacher = get_authenticated_teacher()
    data = get_teacher_reports(teacher, request.args)
    paged = filter_and_paginate(
        data["items"],
        request.args,
        search_fields=("subjectCode", "subject", "className", "date"),
    )
    data.update(paged)
    data["records"] = paged["items"]
    progs = (
        db.session.query(Program)
        .join(AcademicClass, AcademicClass.program_id == Program.id)
        .join(TeacherAssignment, TeacherAssignment.class_id == AcademicClass.id)
        .filter(TeacherAssignment.teacher_id == teacher.id, TeacherAssignment.is_active.is_(True))
        .distinct()
        .order_by(Program.name.asc())
        .all()
    )
    depts = (
        db.session.query(Department)
        .join(AcademicClass, AcademicClass.department_id == Department.id)
        .join(TeacherAssignment, TeacherAssignment.class_id == AcademicClass.id)
        .filter(TeacherAssignment.teacher_id == teacher.id, TeacherAssignment.is_active.is_(True))
        .distinct()
        .order_by(Department.name.asc())
        .all()
    )
    terms = (
        db.session.query(AcademicTerm)
        .join(TeacherAssignment, TeacherAssignment.term_id == AcademicTerm.id)
        .filter(TeacherAssignment.teacher_id == teacher.id, TeacherAssignment.is_active.is_(True))
        .distinct()
        .order_by(AcademicTerm.semester_number.asc(), AcademicTerm.id.asc())
        .all()
    )
    subjs = (
        db.session.query(Subject)
        .join(TeacherAssignment, TeacherAssignment.subject_id == Subject.id)
        .filter(TeacherAssignment.teacher_id == teacher.id, TeacherAssignment.is_active.is_(True))
        .distinct()
        .order_by(Subject.code.asc())
        .all()
    )
    data["courses"] = [{"value": str(p.id), "label": p.name} for p in progs]
    data["departments"] = [{"value": str(d.id), "label": d.name, "programId": str(d.program_id) if d.program_id else ""} for d in depts]
    data["semesters"] = [
        {
            "value": str(t.id),
            "label": t.name,
            "programId": str(t.program_id) if t.program_id else "",
            "departmentId": str(t.department_id) if t.department_id else "",
        }
        for t in terms
    ]
    data["subjects"] = [
        {
            "value": s.code,
            "label": f"{s.code} — {s.name}",
            "programId": str(s.program_id) if s.program_id else "",
            "termId": str(s.term_id),
        }
        for s in subjs
    ]
    return jsonify(data), 200


@teacher_reports_bp.get("/teacher/classes/<int:class_id>/attendance")
@teacher_reports_bp.get("/teachers/me/classes/<int:class_id>/attendance")
@require_roles("teacher")
def teacher_class_attendance_route(class_id: int):
    data = get_teacher_class_attendance_report(class_id, request.args)
    paged = filter_and_paginate(
        data["items"],
        request.args,
        search_fields=("subjectCode", "subject", "date"),
    )
    data.update(paged)
    data["records"] = paged["items"]
    return jsonify(data), 200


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
    from app.models.security import AuditLog

    data = get_admin_overview_analytics(request.args)
    breakdown = data.get("classBreakdown") or []
    data["overviewBreakdown"] = {
        "present": sum(int(r.get("present") or 0) for r in breakdown),
        "absent": sum(int(r.get("absent") or 0) for r in breakdown),
        "notMarked": sum(int(r.get("notMarked") or 0) for r in breakdown),
    }
    logs = AuditLog.query.order_by(AuditLog.id.desc()).limit(10).all()
    data["recentActivity"] = [
        {
            "title": log.action.replace(".", " ").title(),
            "timestamp": log.occurred_at.strftime("%Y-%m-%d %H:%M") if log.occurred_at else "",
            "status": "cancelled" if "holiday" in log.action or "deactivat" in log.action else "present",
            "badgeLabel": log.entity_type.replace("_", " ").title(),
        }
        for log in logs
    ]
    data["user"] = {"name": current_user.full_name, "title": "Super Admin"}
    return jsonify(data), 200


@admin_reports_bp.get("/reports")
@admin_reports_bp.get("/reports/attendance")
@require_admin
def admin_attendance_report_route():
    data = get_admin_attendance_report(request.args)
    paged = filter_and_paginate(
        data["items"],
        request.args,
        search_fields=("className", "subjectCode", "subject", "teacherName", "date"),
    )
    data.update(paged)
    data["records"] = paged["items"]
    return jsonify(data), 200


@admin_reports_bp.get("/reports/subjects")
@require_admin
def admin_subject_report_route():
    data = get_admin_grouped_report("subjects", request.args)
    data.update(filter_and_paginate(data["items"], request.args, search_fields=("subjectCode", "subject")))
    return jsonify(data), 200


@admin_reports_bp.get("/reports/classes")
@require_admin
def admin_class_report_route():
    data = get_admin_grouped_report("classes", request.args)
    data.update(filter_and_paginate(data["items"], request.args, search_fields=("className", "section")))
    return jsonify(data), 200


@admin_reports_bp.get("/reports/teachers")
@require_admin
def admin_teacher_report_route():
    data = get_admin_grouped_report("teachers", request.args)
    data.update(filter_and_paginate(data["items"], request.args, search_fields=("employeeCode", "teacherName")))
    return jsonify(data), 200


@admin_reports_bp.get("/reports/monthly")
@require_admin
def admin_monthly_report_route():
    data = get_admin_grouped_report("monthly", request.args)
    data.update(filter_and_paginate(data["items"], request.args, search_fields=("month",)))
    return jsonify(data), 200


@admin_reports_bp.get("/reports/semesters")
@require_admin
def admin_semester_report_route():
    data = get_admin_grouped_report("semesters", request.args)
    data.update(filter_and_paginate(data["items"], request.args, search_fields=("semester", "academicYear")))
    return jsonify(data), 200


@admin_reports_bp.get("/reports/students")
@require_admin
def admin_students_report_route():
    data = get_admin_students_report(request.args)
    data.update(filter_and_paginate(data["items"], request.args, search_fields=("rollNumber", "institutionalId", "name", "className")))
    return jsonify(data), 200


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
