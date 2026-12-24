"""Attendance reporting aggregations, analytics, denominator policy, and Excel/PDF/CSV exports."""

from collections.abc import Mapping
import csv
from datetime import date, datetime, timedelta, timezone
from io import BytesIO, StringIO
from typing import Any
from zoneinfo import ZoneInfo

from flask import current_app
from openpyxl import Workbook
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func

from app.errors import ApiError
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Subject
from app.models.attendance import AttendanceRecord, ClassSession
from app.models.enrollment import StudentEnrollment, TeacherAssignment
from app.models.profiles import Student, Teacher
from app.models.timetable import TimetableEntry
from app.models.user import User
from app.security.authz import require_teacher_class_access

ATTENDANCE_POLICY = {
    "denominator": "conducted_sessions",
    "excludedStatuses": ["scheduled", "active", "cancelled", "not_conducted"],
    "unmarkedPolicy": "counted_in_conducted_denominator_not_present",
}


def _get_tz() -> ZoneInfo:
    return ZoneInfo(str(current_app.config.get("TIMEZONE") or "Asia/Kolkata"))


def _to_ist_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_get_tz()).isoformat()


def _pct(present: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round((present / denominator) * 100, 2)


def _parse_int(value: Any, field_name: str) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ApiError(f"Invalid integer for {field_name}.", status_code=422, code="VALIDATION_ERROR") from exc


def _parse_date(value: Any, field_name: str) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError as exc:
        raise ApiError(
            f"Invalid date for {field_name}. Expected YYYY-MM-DD.",
            status_code=422,
            code="VALIDATION_ERROR",
        ) from exc


def _parse_month(value: Any) -> tuple[date, date] | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        parts = raw.split("-")
        if len(parts) != 2:
            raise ValueError
        year = int(parts[0])
        month = int(parts[1])
        start = date(year, month, 1)
        if month == 12:
            end = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            end = date(year, month + 1, 1) - timedelta(days=1)
        return start, end
    except ValueError as exc:
        raise ApiError(
            "Invalid month format. Expected YYYY-MM.",
            status_code=422,
            code="VALIDATION_ERROR",
        ) from exc


def _parse_report_filters(filters: Mapping[str, Any]) -> dict[str, Any]:
    date_from = _parse_date(filters.get("dateFrom") or filters.get("startDate") or filters.get("date"), "dateFrom")
    date_to = _parse_date(filters.get("dateTo") or filters.get("endDate") or filters.get("date"), "dateTo")
    month_str = str(filters.get("month") or "").strip() or None
    month_bounds = _parse_month(month_str) if month_str else None
    if month_bounds:
        m_start, m_end = month_bounds
        date_from = max(date_from, m_start) if date_from else m_start
        date_to = min(date_to, m_end) if date_to else m_end
    if date_from and date_to and date_to < date_from:
        raise ApiError("dateTo must be on or after dateFrom.", status_code=422, code="VALIDATION_ERROR")

    return {
        "date_from": date_from,
        "date_to": date_to,
        "month": month_str,
        "term_id": _parse_int(filters.get("termId") or filters.get("semester"), "termId"),
        "program_id": _parse_int(filters.get("programId") or filters.get("courseId"), "programId"),
        "department_id": _parse_int(filters.get("departmentId"), "departmentId"),
        "class_id": _parse_int(filters.get("classId") or filters.get("studentClassId"), "classId"),
        "section": str(filters.get("section") or "").strip() or None,
        "teacher_id": _parse_int(filters.get("teacherId"), "teacherId"),
        "student_id": _parse_int(filters.get("studentId"), "studentId"),
        "subject_id": _parse_int(filters.get("subjectId"), "subjectId"),
        "subject_code": str(filters.get("subject") or filters.get("subjectCode") or "").strip().lower() or None,
    }


def _enrollment_covered_on(enr: StudentEnrollment, on_date: date) -> bool:
    if enr.enrolled_on and on_date < enr.enrolled_on:
        return False
    if enr.ended_on is not None and on_date > enr.ended_on:
        return False
    return True


def _student_session_rows(student: Student, parsed: dict[str, Any]) -> list[dict[str, Any]]:
    enrollments = StudentEnrollment.query.filter_by(student_id=student.id).all()
    if not enrollments:
        return []

    records = AttendanceRecord.query.filter_by(student_id=student.id).all()
    record_by_session = {r.session_id: r for r in records}

    class_ids = {e.class_id for e in enrollments}
    sess_query = (
        db.session.query(ClassSession, TimetableEntry, AcademicClass, Subject, AcademicTerm)
        .join(TimetableEntry, TimetableEntry.id == ClassSession.timetable_entry_id)
        .join(AcademicClass, AcademicClass.id == TimetableEntry.class_id)
        .join(Subject, Subject.id == TimetableEntry.subject_id)
        .join(AcademicTerm, AcademicTerm.id == TimetableEntry.term_id)
        .filter(TimetableEntry.class_id.in_(list(class_ids)))
    )
    if parsed["date_from"]:
        sess_query = sess_query.filter(ClassSession.session_date >= parsed["date_from"])
    if parsed["date_to"]:
        sess_query = sess_query.filter(ClassSession.session_date <= parsed["date_to"])
    if parsed["term_id"] is not None:
        sess_query = sess_query.filter(TimetableEntry.term_id == parsed["term_id"])
    if parsed["subject_id"] is not None:
        sess_query = sess_query.filter(TimetableEntry.subject_id == parsed["subject_id"])
    if parsed["subject_code"]:
        sess_query = sess_query.filter(func.lower(Subject.code) == parsed["subject_code"])

    rows = sess_query.order_by(ClassSession.session_date.desc(), ClassSession.starts_at.asc()).all()

    out: list[dict[str, Any]] = []
    for session, entry, cls, subj, term in rows:
        rec = record_by_session.get(session.id)
        covered = any(
            enr.class_id == entry.class_id
            and enr.term_id == entry.term_id
            and _enrollment_covered_on(enr, session.session_date)
            for enr in enrollments
        )
        # Preserve historical attendance record even if enrollment date windows shifted, otherwise require coverage.
        if not rec and not covered:
            continue

        if session.status in {"cancelled", "not_conducted"}:
            attendance_state = session.status
        elif session.status == "conducted":
            attendance_state = rec.status if rec else "unmarked"
        elif rec:
            attendance_state = rec.status
        else:
            continue

        out.append(
            {
                "sessionId": session.id,
                "date": session.session_date.isoformat(),
                "month": session.session_date.strftime("%Y-%m"),
                "termId": term.id,
                "semester": term.name,
                "academicYear": term.academic_year,
                "classId": cls.id,
                "className": cls.name,
                "subjectId": subj.id,
                "subjectCode": subj.code,
                "subject": subj.name,
                "sessionStatus": session.status,
                "attendanceStatus": attendance_state,
                "captureMethod": rec.capture_method if rec else None,
                "note": rec.note if rec else session.not_conducted_reason,
                "recordedAt": _to_ist_iso(rec.recorded_at) if rec else None,
            }
        )
    return out


def _aggregate_student_groups(rows: list[dict[str, Any]], key_fields: tuple[str, ...]) -> list[dict[str, Any]]:
    buckets: dict[tuple[Any, ...], dict[str, Any]] = {}
    for row in rows:
        key = tuple(row[k] for k in key_fields)
        if key not in buckets:
            bucket = {k: row[k] for k in key_fields}
            bucket.update({"conducted": 0, "present": 0, "absent": 0, "unmarked": 0, "cancelled": 0})
            buckets[key] = bucket
        b = buckets[key]
        if row["sessionStatus"] == "conducted":
            b["conducted"] += 1
            if row["attendanceStatus"] == "present":
                b["present"] += 1
            elif row["attendanceStatus"] == "absent":
                b["absent"] += 1
            else:
                b["unmarked"] += 1
        elif row["sessionStatus"] in {"cancelled", "not_conducted"}:
            b["cancelled"] += 1

    result = []
    for b in buckets.values():
        b["percentage"] = _pct(b["present"], b["conducted"])
        result.append(b)
    return result


def get_student_attendance_report(student: Student, filters: Mapping[str, Any]) -> dict[str, Any]:
    """Returns student daily records and subject/monthly/semester attendance summaries."""
    parsed = _parse_report_filters(filters)
    rows = _student_session_rows(student, parsed)

    conducted = sum(1 for r in rows if r["sessionStatus"] == "conducted")
    present = sum(1 for r in rows if r["sessionStatus"] == "conducted" and r["attendanceStatus"] == "present")
    absent = sum(1 for r in rows if r["sessionStatus"] == "conducted" and r["attendanceStatus"] == "absent")
    unmarked = sum(1 for r in rows if r["sessionStatus"] == "conducted" and r["attendanceStatus"] == "unmarked")
    cancelled = sum(1 for r in rows if r["sessionStatus"] in {"cancelled", "not_conducted"})

    subject_summaries = _aggregate_student_groups(rows, ("subjectId", "subjectCode", "subject"))
    monthly_summaries = sorted(
        _aggregate_student_groups(rows, ("month",)),
        key=lambda x: x["month"],
        reverse=True,
    )
    semester_summaries = _aggregate_student_groups(rows, ("termId", "semester", "academicYear"))

    return {
        "studentId": student.id,
        "rollNumber": student.roll_number or student.institutional_id,
        "studentName": student.user.full_name,
        "policy": ATTENDANCE_POLICY,
        "summary": {
            "conducted": conducted,
            "present": present,
            "absent": absent,
            "unmarked": unmarked,
            "cancelled": cancelled,
            "percentage": _pct(present, conducted),
        },
        "records": rows,
        "items": rows,
        "subjectSummaries": subject_summaries,
        "monthlySummaries": monthly_summaries,
        "semesterSummaries": semester_summaries,
    }


def _query_session_metrics(
    parsed: dict[str, Any],
    *,
    allowed_class_ids: set[int] | None = None,
    restrict_teacher_id: int | None = None,
) -> list[dict[str, Any]]:
    query = (
        db.session.query(ClassSession, TimetableEntry, AcademicClass, Subject, Teacher, AcademicTerm)
        .join(TimetableEntry, TimetableEntry.id == ClassSession.timetable_entry_id)
        .join(AcademicClass, AcademicClass.id == TimetableEntry.class_id)
        .join(Subject, Subject.id == TimetableEntry.subject_id)
        .join(Teacher, Teacher.id == TimetableEntry.teacher_id)
        .join(AcademicTerm, AcademicTerm.id == TimetableEntry.term_id)
    )
    if restrict_teacher_id is not None:
        query = query.filter(TimetableEntry.teacher_id == restrict_teacher_id)
    if allowed_class_ids is not None:
        if not allowed_class_ids:
            return []
        query = query.filter(TimetableEntry.class_id.in_(list(allowed_class_ids)))

    if parsed["class_id"] is not None:
        query = query.filter(TimetableEntry.class_id == parsed["class_id"])
    if parsed["program_id"] is not None:
        query = query.filter(AcademicClass.program_id == parsed["program_id"])
    if parsed["department_id"] is not None:
        query = query.filter(AcademicClass.department_id == parsed["department_id"])
    if parsed["section"]:
        query = query.filter(func.lower(AcademicClass.section) == parsed["section"].lower())
    if parsed["teacher_id"] is not None:
        query = query.filter(TimetableEntry.teacher_id == parsed["teacher_id"])
    if parsed["term_id"] is not None:
        query = query.filter(TimetableEntry.term_id == parsed["term_id"])
    if parsed["subject_id"] is not None:
        query = query.filter(TimetableEntry.subject_id == parsed["subject_id"])
    if parsed["subject_code"]:
        query = query.filter(func.lower(Subject.code) == parsed["subject_code"])
    if parsed["date_from"] is not None:
        query = query.filter(ClassSession.session_date >= parsed["date_from"])
    if parsed["date_to"] is not None:
        query = query.filter(ClassSession.session_date <= parsed["date_to"])

    sessions = query.order_by(ClassSession.session_date.desc(), ClassSession.starts_at.asc()).all()
    if not sessions:
        return []

    session_ids = [s.id for s, *_ in sessions]
    all_records = AttendanceRecord.query.filter(AttendanceRecord.session_id.in_(session_ids)).all()
    records_by_session: dict[int, list[AttendanceRecord]] = {}
    for rec in all_records:
        records_by_session.setdefault(rec.session_id, []).append(rec)

    class_term_pairs = {(entry.class_id, entry.term_id) for _, entry, *_ in sessions}
    enrolled_by_class_term: dict[tuple[int, int], list[StudentEnrollment]] = {}
    for cid, tid in class_term_pairs:
        enrolled_by_class_term[(cid, tid)] = (
            StudentEnrollment.query.join(Student, Student.id == StudentEnrollment.student_id)
            .join(User, User.id == Student.user_id)
            .filter(
                StudentEnrollment.class_id == cid,
                StudentEnrollment.term_id == tid,
                User.__table__.c.is_active.is_(True),
            )
            .all()
        )

    items: list[dict[str, Any]] = []
    for session, entry, cls, subj, teacher, term in sessions:
        recs = records_by_session.get(session.id, [])
        if parsed["student_id"] is not None:
            recs = [r for r in recs if r.student_id == parsed["student_id"]]

        enr_list = enrolled_by_class_term.get((cls.id, term.id), [])
        covered_students = {
            e.student_id for e in enr_list if _enrollment_covered_on(e, session.session_date)
        }
        # Union with recorded students to preserve transfer history
        expected_total = len(covered_students | {r.student_id for r in recs})
        if parsed["student_id"] is not None:
            expected_total = 1 if (parsed["student_id"] in covered_students or recs) else 0
            if expected_total == 0:
                continue

        present = sum(1 for r in recs if r.status == "present")
        absent = sum(1 for r in recs if r.status == "absent")
        is_conducted = session.status == "conducted"
        total_for_den = expected_total if is_conducted else 0
        unmarked = max(0, expected_total - len(recs)) if is_conducted else 0

        state_label_map = {
            "conducted": "Conducted",
            "not_conducted": "Not Conducted",
            "cancelled": "Cancelled",
            "active": "Active",
            "scheduled": "Scheduled",
        }
        items.append(
            {
                "sessionId": session.id,
                "date": session.session_date.isoformat(),
                "month": session.session_date.strftime("%Y-%m"),
                "termId": term.id,
                "semester": term.name,
                "academicYear": term.academic_year,
                "classId": cls.id,
                "className": cls.name,
                "section": cls.section,
                "subjectId": subj.id,
                "subjectCode": subj.code,
                "subject": subj.name,
                "teacherId": teacher.id,
                "employeeCode": teacher.employee_id,
                "teacherName": teacher.user.full_name,
                "status": session.status,
                "sessionState": state_label_map.get(session.status, session.status),
                "total": expected_total,
                "present": present,
                "absent": absent,
                "unmarked": unmarked,
                "percentage": _pct(present, total_for_den) if is_conducted else None,
            }
        )
    return items


def _aggregate_session_metrics(rows: list[dict[str, Any]], group_keys: tuple[str, ...]) -> list[dict[str, Any]]:
    buckets: dict[tuple[Any, ...], dict[str, Any]] = {}
    for row in rows:
        key = tuple(row[k] for k in group_keys)
        if key not in buckets:
            b = {k: row[k] for k in group_keys}
            b.update(
                {
                    "sessions": 0,
                    "conducted": 0,
                    "cancelled": 0,
                    "notConducted": 0,
                    "expectedMarks": 0,
                    "present": 0,
                    "absent": 0,
                    "unmarked": 0,
                }
            )
            buckets[key] = b
        b = buckets[key]
        b["sessions"] += 1
        if row["status"] == "conducted":
            b["conducted"] += 1
            b["expectedMarks"] += row["total"]
            b["present"] += row["present"]
            b["absent"] += row["absent"]
            b["unmarked"] += row["unmarked"]
        elif row["status"] == "cancelled":
            b["cancelled"] += 1
        elif row["status"] == "not_conducted":
            b["notConducted"] += 1

    out = []
    for b in buckets.values():
        b["percentage"] = _pct(b["present"], b["expectedMarks"])
        out.append(b)
    return out


def get_teacher_reports(actor_teacher: Teacher, filters: Mapping[str, Any]) -> dict[str, Any]:
    parsed = _parse_report_filters(filters)
    assigned_class_ids = {
        a.class_id
        for a in TeacherAssignment.query.filter_by(teacher_id=actor_teacher.id, is_active=True).all()
    }
    if parsed["class_id"] is not None and parsed["class_id"] not in assigned_class_ids:
        raise ApiError("You are not assigned to view reports for this class.", status_code=403, code="FORBIDDEN")

    rows = _query_session_metrics(parsed, allowed_class_ids=assigned_class_ids, restrict_teacher_id=actor_teacher.id)
    conducted_rows = [r for r in rows if r["status"] == "conducted"]
    expected_marks = sum(r["total"] for r in conducted_rows)
    present_marks = sum(r["present"] for r in conducted_rows)
    absent_marks = sum(r["absent"] for r in conducted_rows)
    unmarked_marks = sum(r["unmarked"] for r in conducted_rows)

    return {
        "policy": ATTENDANCE_POLICY,
        "summary": {
            "conductedSessions": len(conducted_rows),
            "notConductedSessions": sum(1 for r in rows if r["status"] == "not_conducted"),
            "cancelledSessions": sum(1 for r in rows if r["status"] == "cancelled"),
            "present": present_marks,
            "absent": absent_marks,
            "unmarked": unmarked_marks,
            "expectedMarks": expected_marks,
            "percentage": _pct(present_marks, expected_marks),
        },
        "records": rows,
        "items": rows,
        "subjectSummaries": _aggregate_session_metrics(rows, ("subjectId", "subjectCode", "subject")),
        "classSummaries": _aggregate_session_metrics(rows, ("classId", "className", "section")),
        "monthlySummaries": sorted(
            _aggregate_session_metrics(rows, ("month",)),
            key=lambda x: x["month"],
            reverse=True,
        ),
    }


def get_teacher_class_attendance_report(class_id: int, filters: Mapping[str, Any]) -> dict[str, Any]:
    teacher = require_teacher_class_access(class_id)
    merged = dict(filters)
    merged["classId"] = class_id
    report = get_teacher_reports(teacher, merged)
    cls = db.session.get(AcademicClass, class_id)
    report["classInfo"] = {
        "id": cls.id if cls else class_id,
        "name": cls.name if cls else None,
        "section": cls.section if cls else None,
    }
    return report


def get_admin_attendance_report(filters: Mapping[str, Any]) -> dict[str, Any]:
    parsed = _parse_report_filters(filters)
    rows = _query_session_metrics(parsed)
    conducted_rows = [r for r in rows if r["status"] == "conducted"]
    expected_marks = sum(r["total"] for r in conducted_rows)
    present_marks = sum(r["present"] for r in conducted_rows)
    absent_marks = sum(r["absent"] for r in conducted_rows)
    unmarked_marks = sum(r["unmarked"] for r in conducted_rows)

    return {
        "policy": ATTENDANCE_POLICY,
        "summary": {
            "totalSessions": len(rows),
            "conductedSessions": len(conducted_rows),
            "notConductedSessions": sum(1 for r in rows if r["status"] == "not_conducted"),
            "cancelledSessions": sum(1 for r in rows if r["status"] == "cancelled"),
            "expectedMarks": expected_marks,
            "present": present_marks,
            "absent": absent_marks,
            "unmarked": unmarked_marks,
            "percentage": _pct(present_marks, expected_marks),
        },
        "records": rows,
        "items": rows,
    }


def get_admin_grouped_report(group_by: str, filters: Mapping[str, Any]) -> dict[str, Any]:
    parsed = _parse_report_filters(filters)
    rows = _query_session_metrics(parsed)

    key_map = {
        "subjects": ("subjectId", "subjectCode", "subject"),
        "classes": ("classId", "className", "section"),
        "teachers": ("teacherId", "employeeCode", "teacherName"),
        "monthly": ("month",),
        "semesters": ("termId", "semester", "academicYear"),
    }
    if group_by not in key_map:
        raise ApiError("Unsupported report grouping.", status_code=422, code="VALIDATION_ERROR")

    items = _aggregate_session_metrics(rows, key_map[group_by])
    if group_by == "monthly":
        items.sort(key=lambda x: x["month"], reverse=True)
    return {
        "groupBy": group_by,
        "policy": ATTENDANCE_POLICY,
        "items": items,
    }


def get_admin_students_report(filters: Mapping[str, Any]) -> dict[str, Any]:
    parsed = _parse_report_filters(filters)
    stu_query = db.session.query(Student).join(User, User.id == Student.user_id)
    if parsed["student_id"] is not None:
        stu_query = stu_query.filter(Student.id == parsed["student_id"])
    students = stu_query.order_by(Student.roll_number.asc(), User.full_name.asc()).all()

    items: list[dict[str, Any]] = []
    for stu in students:
        active_enr = StudentEnrollment.query.filter_by(student_id=stu.id, status="active").first()
        if parsed["class_id"] is not None and (not active_enr or active_enr.class_id != parsed["class_id"]):
            continue
        cls = db.session.get(AcademicClass, active_enr.class_id) if active_enr else None
        stu_rep = get_student_attendance_report(stu, filters)
        s_sum = stu_rep["summary"]
        items.append(
            {
                "studentId": stu.id,
                "rollNumber": stu.roll_number or stu.institutional_id,
                "institutionalId": stu.institutional_id,
                "name": stu.user.full_name,
                "isActive": stu.user.is_active,
                "classId": cls.id if cls else None,
                "className": cls.name if cls else None,
                "conducted": s_sum["conducted"],
                "present": s_sum["present"],
                "absent": s_sum["absent"],
                "unmarked": s_sum["unmarked"],
                "cancelled": s_sum["cancelled"],
                "percentage": s_sum["percentage"],
            }
        )

    return {
        "policy": ATTENDANCE_POLICY,
        "items": items,
    }


def get_admin_overview_analytics(filters: Mapping[str, Any]) -> dict[str, Any]:
    parsed = _parse_report_filters(filters)
    rows = _query_session_metrics(parsed)
    conducted_rows = [r for r in rows if r["status"] == "conducted"]
    expected_marks = sum(r["total"] for r in conducted_rows)
    present_marks = sum(r["present"] for r in conducted_rows)

    total_students = Student.query.count()
    active_students = Student.query.join(User, User.id == Student.user_id).filter(User.__table__.c.is_active.is_(True)).count()
    total_teachers = Teacher.query.count()
    active_classes = AcademicClass.query.filter_by(is_active=True).count()
    total_departments = Department.query.filter_by(is_active=True).count()

    # Daily trend ordered chronologically
    trend_buckets: dict[str, dict[str, int]] = {}
    for r in conducted_rows:
        d = r["date"]
        if d not in trend_buckets:
            trend_buckets[d] = {"expected": 0, "present": 0}
        trend_buckets[d]["expected"] += r["total"]
        trend_buckets[d]["present"] += r["present"]

    trend = [
        {
            "date": d,
            "present": vals["present"],
            "expected": vals["expected"],
            "percentage": _pct(vals["present"], vals["expected"]),
        }
        for d, vals in sorted(trend_buckets.items())
    ]

    return {
        "policy": ATTENDANCE_POLICY,
        "summary": {
            "totalStudents": total_students,
            "activeStudents": active_students,
            "totalTeachers": total_teachers,
            "activeClasses": active_classes,
            "totalDepartments": total_departments,
            "conductedSessions": len(conducted_rows),
            "notConductedSessions": sum(1 for r in rows if r["status"] == "not_conducted"),
            "cancelledSessions": sum(1 for r in rows if r["status"] == "cancelled"),
            "overallAttendancePct": _pct(present_marks, expected_marks),
        },
        "classBreakdown": _aggregate_session_metrics(rows, ("classId", "className", "section")),
        "subjectBreakdown": _aggregate_session_metrics(rows, ("subjectId", "subjectCode", "subject")),
        "trend": trend,
    }


def _build_export_payload(
    title: str,
    headers: list[str],
    rows: list[list[Any]],
    fmt: str,
) -> tuple[bytes, str, str]:
    normalized_fmt = fmt.strip().lower()
    if normalized_fmt in {"xlsx", "excel"}:
        wb = Workbook()
        ws = wb.active
        assert ws is not None
        ws.title = "Report"
        ws.append([title])
        ws["A1"].font = Font(bold=True, size=13)
        ws.append(headers)
        for cell in ws[2]:
            cell.font = Font(bold=True)
        for row in rows:
            ws.append(row)
        buf = BytesIO()
        wb.save(buf)
        return (
            buf.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "xlsx",
        )

    if normalized_fmt == "pdf":
        buf = BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4), title=title)
        styles = getSampleStyleSheet()
        story = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
        table_data = [headers] + [["" if v is None else str(v) for v in r] for r in rows]
        tbl = Table(table_data, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
                ]
            )
        )
        story.append(tbl)
        doc.build(story)
        return buf.getvalue(), "application/pdf", "pdf"

    if normalized_fmt == "csv":
        s_buf = StringIO()
        writer = csv.writer(s_buf)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(["" if v is None else v for v in row])
        return s_buf.getvalue().encode("utf-8"), "text/csv; charset=utf-8", "csv"

    raise ApiError(
        "Unsupported export format. Expected 'xlsx', 'pdf', or 'csv'.",
        status_code=422,
        code="VALIDATION_ERROR",
    )


def export_student_report_bytes(student: Student, filters: Mapping[str, Any], fmt: str) -> tuple[bytes, str, str]:
    report = get_student_attendance_report(student, filters)
    headers = ["Subject Code", "Subject", "Conducted", "Present", "Absent", "Unmarked", "Cancelled", "Percentage"]
    rows = [
        [
            s["subjectCode"],
            s["subject"],
            s["conducted"],
            s["present"],
            s["absent"],
            s["unmarked"],
            s["cancelled"],
            f"{s['percentage']}%" if s["percentage"] is not None else "Excluded",
        ]
        for s in report["subjectSummaries"]
    ]
    return _build_export_payload(
        f"Student Attendance Report - {report['studentName']} ({report['rollNumber']})",
        headers,
        rows,
        fmt,
    )


def export_teacher_report_bytes(actor_teacher: Teacher, filters: Mapping[str, Any], fmt: str) -> tuple[bytes, str, str]:
    report = get_teacher_reports(actor_teacher, filters)
    headers = ["Date", "Subject Code", "Subject", "Class", "State", "Total", "Present", "Absent", "Unmarked", "Percentage"]
    rows = [
        [
            r["date"],
            r["subjectCode"],
            r["subject"],
            r["className"],
            r["sessionState"],
            r["total"],
            r["present"],
            r["absent"],
            r["unmarked"],
            f"{r['percentage']}%" if r["percentage"] is not None else "Excluded",
        ]
        for r in report["records"]
    ]
    return _build_export_payload("Teacher Attendance Report", headers, rows, fmt)


def export_admin_report_bytes(report_type: str, filters: Mapping[str, Any], fmt: str) -> tuple[bytes, str, str]:
    kind = (report_type or "attendance").strip().lower()
    if kind in {"subjects", "classes", "teachers", "monthly", "semesters"}:
        grouped = get_admin_grouped_report(kind, filters)
        items = grouped["items"]
        if kind == "subjects":
            headers = ["Subject Code", "Subject", "Sessions", "Conducted", "Present", "Absent", "Unmarked", "Percentage"]
            rows = [[i["subjectCode"], i["subject"], i["sessions"], i["conducted"], i["present"], i["absent"], i["unmarked"], i["percentage"]] for i in items]
        elif kind == "classes":
            headers = ["Class", "Section", "Sessions", "Conducted", "Present", "Absent", "Unmarked", "Percentage"]
            rows = [[i["className"], i["section"], i["sessions"], i["conducted"], i["present"], i["absent"], i["unmarked"], i["percentage"]] for i in items]
        elif kind == "teachers":
            headers = ["Employee Code", "Teacher Name", "Sessions", "Conducted", "Present", "Absent", "Unmarked", "Percentage"]
            rows = [[i["employeeCode"], i["teacherName"], i["sessions"], i["conducted"], i["present"], i["absent"], i["unmarked"], i["percentage"]] for i in items]
        elif kind == "monthly":
            headers = ["Month", "Sessions", "Conducted", "Cancelled", "Not Conducted", "Present", "Absent", "Unmarked", "Percentage"]
            rows = [[i["month"], i["sessions"], i["conducted"], i["cancelled"], i["notConducted"], i["present"], i["absent"], i["unmarked"], i["percentage"]] for i in items]
        else:
            headers = ["Semester", "Academic Year", "Sessions", "Conducted", "Present", "Absent", "Unmarked", "Percentage"]
            rows = [[i["semester"], i["academicYear"], i["sessions"], i["conducted"], i["present"], i["absent"], i["unmarked"], i["percentage"]] for i in items]
        return _build_export_payload(f"Admin {kind.title()} Attendance Report", headers, rows, fmt)

    if kind == "students":
        data = get_admin_students_report(filters)
        headers = ["Roll No", "Institutional ID", "Name", "Class", "Conducted", "Present", "Absent", "Unmarked", "Percentage"]
        rows = [
            [i["rollNumber"], i["institutionalId"], i["name"], i["className"], i["conducted"], i["present"], i["absent"], i["unmarked"], i["percentage"]]
            for i in data["items"]
        ]
        return _build_export_payload("Admin Student Attendance Directory", headers, rows, fmt)

    data = get_admin_attendance_report(filters)
    headers = ["Date", "Class", "Subject Code", "Subject", "Teacher", "State", "Total", "Present", "Absent", "Unmarked", "Percentage"]
    rows = [
        [
            r["date"],
            r["className"],
            r["subjectCode"],
            r["subject"],
            r["teacherName"],
            r["sessionState"],
            r["total"],
            r["present"],
            r["absent"],
            r["unmarked"],
            f"{r['percentage']}%" if r["percentage"] is not None else "Excluded",
        ]
        for r in data["records"]
    ]
    return _build_export_payload("Institution Attendance Report", headers, rows, fmt)
