"""Transactional QR attendance scanning and session attendance summary helpers."""

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from flask import current_app
from sqlalchemy.exc import IntegrityError

from app.errors import ApiError
from app.extensions import db
from app.models.attendance import AttendanceRecord, ClassSession
from app.models.enrollment import StudentEnrollment, TeacherAssignment
from app.models.profiles import Student, Teacher
from app.models.security import StudentQRIdentifier
from app.models.timetable import TimetableEntry
from app.qr.services import hash_qr_credential
from app.security.audit import record_audit_log


def _to_ist_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    tz = ZoneInfo(str(current_app.config.get("TIMEZONE") or "Asia/Kolkata"))
    return dt.astimezone(tz).isoformat()


def _verify_teacher_session_access(
    session_id: int,
    actor_teacher: Teacher,
    *,
    require_active_assignment: bool = True,
) -> tuple[ClassSession, TimetableEntry]:
    session = db.session.get(ClassSession, session_id)
    if not session:
        raise ApiError("Class session not found.", status_code=404, code="NOT_FOUND")
    entry = db.session.get(TimetableEntry, session.timetable_entry_id)
    if not entry:
        raise ApiError("Timetable entry for session not found.", status_code=404, code="NOT_FOUND")

    if entry.teacher_id != actor_teacher.id:
        raise ApiError(
            "You are not assigned to this class session.",
            status_code=403,
            code="FORBIDDEN",
        )

    if require_active_assignment:
        assignment = TeacherAssignment.query.filter_by(
            teacher_id=actor_teacher.id,
            class_id=entry.class_id,
            subject_id=entry.subject_id,
            term_id=entry.term_id,
            is_active=True,
        ).first()
        if not assignment:
            raise ApiError(
                "Active teacher assignment is required for this session.",
                status_code=403,
                code="FORBIDDEN",
            )

    return session, entry


def record_qr_scan(
    session_id: int,
    payload: Mapping[str, Any],
    *,
    actor_user_id: int,
    actor_teacher: Teacher,
) -> dict[str, Any]:
    """
    Resolves a student's opaque QR credential and marks them present transactionally.
    Ignores any client-supplied studentId, teacherId, or classId.
    """
    session, entry = _verify_teacher_session_access(
        session_id,
        actor_teacher,
        require_active_assignment=True,
    )

    if session.status != "active":
        raise ApiError(
            f"Session must be active before scanning QR attendance (current status: {session.status}).",
            status_code=409,
            code="SESSION_NOT_ACTIVE",
        )

    raw_credential = str(payload.get("qrCredential") or payload.get("token") or "").strip()
    if not raw_credential:
        raise ApiError(
            "qrCredential is required.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"qrCredential": "QR credential is required."},
        )

    credential_hash = hash_qr_credential(raw_credential)
    qr_row = StudentQRIdentifier.query.filter_by(identifier_hash=credential_hash).first()
    if not qr_row:
        raise ApiError(
            "Unrecognized QR credential.",
            status_code=404,
            code="INVALID_QR_CREDENTIAL",
        )

    if qr_row.revoked_at is not None:
        raise ApiError(
            "This QR credential has been revoked.",
            status_code=403,
            code="QR_REVOKED",
        )

    student = db.session.get(Student, qr_row.student_id)
    if not student or not student.user or not student.user.is_active:
        raise ApiError(
            "Student account is inactive or unavailable.",
            status_code=403,
            code="STUDENT_INACTIVE",
        )

    enrollment = StudentEnrollment.query.filter_by(
        student_id=student.id,
        class_id=entry.class_id,
        term_id=entry.term_id,
        status="active",
    ).first()
    if not enrollment:
        raise ApiError(
            "Student is not actively enrolled in this session's class.",
            status_code=403,
            code="STUDENT_NOT_IN_CLASS",
        )

    existing = AttendanceRecord.query.filter_by(
        session_id=session.id,
        student_id=student.id,
    ).first()
    if existing:
        raise ApiError(
            "Attendance already recorded for this session.",
            status_code=409,
            code="ATTENDANCE_ALREADY_RECORDED",
        )

    record = AttendanceRecord(
        session_id=session.id,
        student_id=student.id,
        status="present",
        capture_method="qr",
        recorded_by=actor_user_id,
    )
    db.session.add(record)
    try:
        db.session.flush()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            "Attendance already recorded for this session.",
            status_code=409,
            code="ATTENDANCE_ALREADY_RECORDED",
        ) from exc

    record_audit_log(
        actor_user_id=actor_user_id,
        action="attendance.qr_scanned",
        entity_type="attendance_record",
        entity_id=record.id,
        new_values={
            "sessionId": session.id,
            "studentId": student.id,
            "classId": entry.class_id,
            "status": "present",
            "captureMethod": "qr",
        },
    )
    db.session.commit()

    display_roll = student.roll_number or student.institutional_id
    return {
        "status": "success",
        "matched": True,
        "duplicate": False,
        "attendanceStatus": "PRESENT",
        "studentId": student.id,
        "rollNumber": display_roll,
        "studentName": student.user.full_name,
        "student": {
            "id": student.id,
            "name": student.user.full_name,
            "rollNumber": student.roll_number,
            "institutionalId": student.institutional_id,
        },
        "recordedAt": _to_ist_iso(record.recorded_at),
    }


def get_session_attendance_summary(session_id: int, actor_teacher: Teacher) -> dict[str, Any]:
    session, entry = _verify_teacher_session_access(
        session_id,
        actor_teacher,
        require_active_assignment=False,
    )
    total_enrolled = StudentEnrollment.query.filter_by(
        class_id=entry.class_id,
        term_id=entry.term_id,
        status="active",
    ).count()
    records = AttendanceRecord.query.filter_by(session_id=session.id).all()
    present_count = sum(1 for r in records if r.status == "present")
    absent_count = sum(1 for r in records if r.status == "absent")
    qr_count = sum(1 for r in records if r.capture_method == "qr")
    manual_count = sum(1 for r in records if r.capture_method == "manual")
    return {
        "sessionId": session.id,
        "status": session.status,
        "totalEnrolled": total_enrolled,
        "markedCount": len(records),
        "presentCount": present_count,
        "absentCount": absent_count,
        "unmarkedCount": max(0, total_enrolled - len(records)),
        "qrCount": qr_count,
        "manualCount": manual_count,
    }
