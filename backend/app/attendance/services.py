"""Transactional QR attendance scanning and session attendance summary helpers."""

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

from flask import current_app
from sqlalchemy.exc import IntegrityError

from app.errors import ApiError
from app.extensions import db
from app.models.academic import AcademicClass
from app.models.attendance import AttendanceCorrection, AttendanceRecord, ClassSession
from app.models.enrollment import StudentEnrollment, TeacherAssignment
from app.models.profiles import Student, Teacher
from app.models.security import StudentQRIdentifier
from app.models.timetable import TimetableEntry
from app.models.user import User
from app.qr.services import hash_qr_credential
from app.security.audit import record_audit_log
from app.security.rate_limit import scan_failure_rate_limiter, scan_rate_limiter

VALID_ATTENDANCE_STATUSES = {"present", "absent"}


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

    rate_window = int(current_app.config.get("SCAN_RATE_LIMIT_WINDOW", 60))
    scan_rate_limiter.consume(
        f"scan:{actor_teacher.id}:{session_id}",
        max_attempts=int(current_app.config.get("SCAN_RATE_LIMIT_MAX", 120)),
        window_seconds=rate_window,
    )
    fail_key = f"scan-fail:{actor_teacher.id}:{session_id}"
    scan_failure_rate_limiter.check(
        fail_key,
        max_attempts=int(current_app.config.get("SCAN_FAILURE_RATE_LIMIT_MAX", 10)),
        window_seconds=rate_window,
    )

    raw_credential = str(payload.get("qrCredential") or payload.get("token") or "").strip()
    if not raw_credential:
        scan_failure_rate_limiter.record_failure(fail_key)
        raise ApiError(
            "qrCredential is required.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"qrCredential": "QR credential is required."},
        )

    credential_hash = hash_qr_credential(raw_credential)
    qr_row = StudentQRIdentifier.query.filter_by(identifier_hash=credential_hash).first()
    if not qr_row:
        scan_failure_rate_limiter.record_failure(fail_key)
        record_audit_log(
            actor_user_id=actor_user_id,
            action="attendance.qr_scan_rejected",
            entity_type="class_session",
            entity_id=session.id,
            reason="INVALID_QR_CREDENTIAL",
        )
        db.session.commit()
        raise ApiError(
            "Unrecognized QR credential.",
            status_code=404,
            code="INVALID_QR_CREDENTIAL",
        )

    if qr_row.revoked_at is not None:
        scan_failure_rate_limiter.record_failure(fail_key)
        record_audit_log(
            actor_user_id=actor_user_id,
            action="attendance.qr_scan_rejected",
            entity_type="class_session",
            entity_id=session.id,
            new_values={"studentId": qr_row.student_id},
            reason="QR_REVOKED",
        )
        db.session.commit()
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


def _normalize_attendance_status(raw_status: Any, field_name: str = "status") -> str:
    status = str(raw_status or "").strip().lower()
    if status not in VALID_ATTENDANCE_STATUSES:
        raise ApiError(
            "Invalid attendance status. Expected 'present' or 'absent'.",
            status_code=422,
            code="INVALID_ATTENDANCE_STATUS",
            field_errors={field_name: "Status must be 'present' or 'absent'."},
        )
    return status


def _parse_int(value: Any, field_name: str) -> int:
    if value is None or value == "":
        raise ApiError(
            f"{field_name} is required.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={field_name: f"{field_name} is required."},
        )
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ApiError(
            f"Invalid integer for {field_name}.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={field_name: f"Invalid integer for {field_name}."},
        ) from exc


def _serialize_correction(
    corr: AttendanceCorrection,
    record: AttendanceRecord | None = None,
    student: Student | None = None,
    editor: User | None = None,
) -> dict[str, Any]:
    rec = record or db.session.get(AttendanceRecord, corr.attendance_record_id)
    stu = student or (db.session.get(Student, rec.student_id) if rec else None)
    ed = editor or db.session.get(User, corr.corrected_by)
    return {
        "id": corr.id,
        "sessionId": rec.session_id if rec else None,
        "attendanceRecordId": corr.attendance_record_id,
        "studentId": stu.id if stu else None,
        "studentRoll": (stu.roll_number or stu.institutional_id) if stu else None,
        "studentName": stu.user.full_name if stu and stu.user else None,
        "oldStatus": corr.old_status,
        "newStatus": corr.new_status,
        "reason": corr.reason,
        "correctedBy": corr.corrected_by,
        "editor": ed.full_name if ed else "Teacher",
        "timestamp": _to_ist_iso(corr.corrected_at),
    }


def _fetch_session_corrections(session_id: int) -> list[dict[str, Any]]:
    rows = (
        db.session.query(AttendanceCorrection, AttendanceRecord, Student, User)
        .join(AttendanceRecord, AttendanceRecord.id == AttendanceCorrection.attendance_record_id)
        .join(Student, Student.id == AttendanceRecord.student_id)
        .join(User, User.id == AttendanceCorrection.corrected_by)
        .filter(AttendanceRecord.session_id == session_id)
        .order_by(AttendanceCorrection.corrected_at.desc(), AttendanceCorrection.id.desc())
        .all()
    )
    return [
        _serialize_correction(corr, rec, stu, editor)
        for corr, rec, stu, editor in rows
    ]


def get_session_roster(session_id: int, actor_teacher: Teacher) -> dict[str, Any]:
    """Returns active students enrolled in the session's class along with current attendance status."""
    session, entry = _verify_teacher_session_access(
        session_id,
        actor_teacher,
        require_active_assignment=True,
    )
    cls = db.session.get(AcademicClass, entry.class_id)
    enrollments = (
        db.session.query(Student, StudentEnrollment)
        .join(StudentEnrollment, StudentEnrollment.student_id == Student.id)
        .join(User, User.id == Student.user_id)
        .filter(
            StudentEnrollment.class_id == entry.class_id,
            StudentEnrollment.term_id == entry.term_id,
            StudentEnrollment.status == "active",
            User.__table__.c.is_active.is_(True),
        )
        .order_by(Student.roll_number.asc(), User.full_name.asc())
        .all()
    )
    existing_records = {
        rec.student_id: rec
        for rec in AttendanceRecord.query.filter_by(session_id=session.id).all()
    }

    roster_items: list[dict[str, Any]] = []
    for stu, _enr in enrollments:
        rec = existing_records.get(stu.id)
        roster_items.append(
            {
                "id": stu.id,
                "studentId": stu.id,
                "rollNumber": stu.roll_number or stu.institutional_id,
                "institutionalId": stu.institutional_id,
                "name": stu.user.full_name,
                "batch": cls.section if cls and cls.section else (cls.name if cls else None),
                "status": rec.status if rec else "not-marked",
                "captureMethod": rec.capture_method if rec else None,
                "note": rec.note if rec else None,
                "recordedAt": _to_ist_iso(rec.recorded_at) if rec else None,
            }
        )

    return {
        "sessionId": session.id,
        "sessionStatus": session.status,
        "classId": entry.class_id,
        "className": cls.name if cls else None,
        "items": roster_items,
        "roster": roster_items,
        "corrections": _fetch_session_corrections(session.id),
    }


def submit_manual_attendance(
    session_id: int,
    payload: Mapping[str, Any],
    *,
    actor_user_id: int,
    actor_teacher: Teacher,
) -> dict[str, Any]:
    """
    Transactionally inserts manual attendance records for an active session.
    Validates status ('present' | 'absent'), active class membership, and prevents duplicates.
    """
    session, entry = _verify_teacher_session_access(
        session_id,
        actor_teacher,
        require_active_assignment=True,
    )
    if session.status != "active":
        raise ApiError(
            f"Session must be active before recording manual attendance (current status: {session.status}).",
            status_code=409,
            code="SESSION_NOT_ACTIVE",
        )

    raw_records = payload.get("records")
    if not isinstance(raw_records, list) or not raw_records:
        raise ApiError(
            "records must be a non-empty list of attendance entries.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"records": "Provide at least one student attendance entry."},
        )

    skip_recorded = bool(payload.get("skipRecorded", False))
    finalize = bool(payload.get("finalize", False))

    parsed_entries: list[tuple[int, str, str | None]] = []
    seen_student_ids: set[int] = set()
    for idx, item in enumerate(raw_records):
        if not isinstance(item, Mapping):
            raise ApiError(
                f"Entry at index {idx} must be an object.",
                status_code=422,
                code="VALIDATION_ERROR",
            )
        student_id = _parse_int(item.get("studentId"), "studentId")
        if student_id in seen_student_ids:
            raise ApiError(
                f"Duplicate studentId {student_id} in attendance submission payload.",
                status_code=409,
                code="ATTENDANCE_ALREADY_RECORDED",
            )
        seen_student_ids.add(student_id)
        status = _normalize_attendance_status(item.get("status"), "status")
        note = str(item.get("note") or "").strip() or None
        parsed_entries.append((student_id, status, note))

    # Pre-verify all student accounts and active class enrollments before writing.
    enrolled_ids = {
        enr.student_id
        for enr in db.session.query(StudentEnrollment)
        .join(Student, Student.id == StudentEnrollment.student_id)
        .join(User, User.id == Student.user_id)
        .filter(
            StudentEnrollment.class_id == entry.class_id,
            StudentEnrollment.term_id == entry.term_id,
            StudentEnrollment.status == "active",
            User.__table__.c.is_active.is_(True),
        )
        .all()
    }
    existing_map = {
        rec.student_id: rec
        for rec in AttendanceRecord.query.filter(
            AttendanceRecord.session_id == session.id,
            AttendanceRecord.student_id.in_(list(seen_student_ids)),
        ).all()
    }

    created_records: list[AttendanceRecord] = []
    skipped_count = 0
    for student_id, status, note in parsed_entries:
        if student_id not in enrolled_ids:
            raise ApiError(
                f"Student {student_id} is not an active member of this session's class.",
                status_code=403,
                code="STUDENT_NOT_IN_CLASS",
            )
        existing = existing_map.get(student_id)
        if existing is not None:
            if skip_recorded and existing.status == status:
                skipped_count += 1
                continue
            raise ApiError(
                f"Attendance already recorded for student {student_id} in this session.",
                status_code=409,
                code="ATTENDANCE_ALREADY_RECORDED",
            )

        rec = AttendanceRecord(
            session_id=session.id,
            student_id=student_id,
            status=status,
            capture_method="manual",
            note=note,
            recorded_by=actor_user_id,
        )
        db.session.add(rec)
        created_records.append(rec)

    try:
        db.session.flush()
    except IntegrityError as exc:
        db.session.rollback()
        raise ApiError(
            "Duplicate attendance record detected for this session.",
            status_code=409,
            code="ATTENDANCE_ALREADY_RECORDED",
        ) from exc

    for rec in created_records:
        record_audit_log(
            actor_user_id=actor_user_id,
            action="attendance.manual_recorded",
            entity_type="attendance_record",
            entity_id=rec.id,
            new_values={
                "sessionId": session.id,
                "studentId": rec.student_id,
                "status": rec.status,
                "captureMethod": "manual",
            },
        )

    if finalize:
        now = datetime.now(timezone.utc)
        if session.opened_at is None:
            session.opened_at = now
        session.status = "conducted"
        session.submitted_at = now
        record_audit_log(
            actor_user_id=actor_user_id,
            action="session.closed",
            entity_type="class_session",
            entity_id=session.id,
            old_values={"status": "active"},
            new_values={"status": "conducted"},
        )

    db.session.commit()

    session_state_map = {
        "scheduled": "scheduled",
        "active": "in-progress",
        "conducted": "submitted",
        "cancelled": "cancelled",
        "not_conducted": "not-conducted",
    }
    return {
        "sessionId": session.id,
        "status": session.status,
        "sessionState": session_state_map.get(session.status, session.status),
        "submittedAt": _to_ist_iso(session.submitted_at),
        "recordedCount": len(created_records),
        "skippedCount": skipped_count,
        "items": [
            {
                "id": rec.id,
                "sessionId": rec.session_id,
                "studentId": rec.student_id,
                "status": rec.status,
                "captureMethod": rec.capture_method,
                "note": rec.note,
                "recordedAt": _to_ist_iso(rec.recorded_at),
            }
            for rec in created_records
        ],
    }


def correct_attendance(
    session_id: int,
    payload: Mapping[str, Any],
    *,
    actor_user_id: int,
    actor_teacher: Teacher,
) -> dict[str, Any]:
    """
    Updates an existing attendance record with a mandatory reason and records
    an immutable row in `attendance_corrections` and `audit_logs`.
    """
    session, entry = _verify_teacher_session_access(
        session_id,
        actor_teacher,
        require_active_assignment=True,
    )
    if session.status in {"scheduled", "cancelled", "not_conducted"}:
        raise ApiError(
            f"Cannot record attendance corrections when session status is {session.status}.",
            status_code=409,
            code="INVALID_SESSION_STATE",
        )

    student_id = _parse_int(payload.get("studentId"), "studentId")
    new_status = _normalize_attendance_status(payload.get("status"), "status")
    reason = str(payload.get("reason") or "").strip()
    if not reason:
        raise ApiError(
            "Correction reason is required.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"reason": "Correction reason is required."},
        )

    student = db.session.get(Student, student_id)
    if not student or not student.user or not student.user.is_active:
        raise ApiError("Student account is inactive or not found.", status_code=404, code="NOT_FOUND")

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

    record = AttendanceRecord.query.filter_by(
        session_id=session.id,
        student_id=student.id,
    ).first()
    if not record:
        raise ApiError(
            "No attendance record exists for this student in this session to correct.",
            status_code=404,
            code="ATTENDANCE_RECORD_NOT_FOUND",
        )

    if record.status == new_status:
        raise ApiError(
            f"Student attendance is already marked '{new_status}'.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"status": f"Status is already '{new_status}'."},
        )

    old_status = record.status
    record.status = new_status
    correction = AttendanceCorrection(
        attendance_record_id=record.id,
        old_status=old_status,
        new_status=new_status,
        reason=reason,
        corrected_by=actor_user_id,
    )
    db.session.add(correction)
    db.session.flush()

    record_audit_log(
        actor_user_id=actor_user_id,
        action="attendance.corrected",
        entity_type="attendance_correction",
        entity_id=correction.id,
        old_values={"sessionId": session.id, "studentId": student.id, "status": old_status},
        new_values={"sessionId": session.id, "studentId": student.id, "status": new_status},
        reason=reason,
    )
    db.session.commit()

    editor = db.session.get(User, actor_user_id)
    return {
        "correction": _serialize_correction(correction, record, student, editor),
    }


def list_session_corrections(session_id: int, actor_teacher: Teacher) -> list[dict[str, Any]]:
    _verify_teacher_session_access(
        session_id,
        actor_teacher,
        require_active_assignment=False,
    )
    return _fetch_session_corrections(session_id)
