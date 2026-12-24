"""Timetable, holiday, and schedule exception services with conflict validation."""

from collections.abc import Mapping
from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo
from sqlalchemy import func

from app.errors import ApiError
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Subject
from app.models.enrollment import TeacherAssignment
from app.models.profiles import Teacher
from app.models.timetable import Holiday, TimetableEntry, TimetableException
from app.models.user import User
from app.security.audit import record_audit_log

DAY_MAP = {
    "monday": 1,
    "mon": 1,
    "tuesday": 2,
    "tue": 2,
    "wednesday": 3,
    "wed": 3,
    "thursday": 4,
    "thu": 4,
    "friday": 5,
    "fri": 5,
    "saturday": 6,
    "sat": 6,
    "sunday": 7,
    "sun": 7,
}
DAY_NAMES = {1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday", 5: "Friday", 6: "Saturday", 7: "Sunday"}


def _parse_day(value: Any) -> int:
    if isinstance(value, int) and 1 <= value <= 7:
        return value
    raw = str(value or "").strip().lower()
    if raw.isdigit():
        num = int(raw)
        if 1 <= num <= 7:
            return num
    if raw in DAY_MAP:
        return DAY_MAP[raw]
    raise ApiError(
        "Invalid dayOfWeek. Expected 1-7 or Monday-Sunday.",
        status_code=422,
        code="VALIDATION_ERROR",
        field_errors={"dayOfWeek": "Select a valid day of week."},
    )


def _parse_time(value: str | None, field_name: str) -> time:
    raw = str(value or "").strip()
    if not raw:
        raise ApiError(
            f"{field_name} is required.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={field_name: f"{field_name} is required."},
        )
    try:
        parts = raw.split(":")
        return time(hour=int(parts[0]), minute=int(parts[1]))
    except (ValueError, IndexError) as exc:
        raise ApiError(
            f"Invalid time format for {field_name}. Expected HH:MM.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={field_name: "Expected HH:MM."},
        ) from exc


def _parse_date(value: str | None, field_name: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError as exc:
        raise ApiError(
            f"Invalid date for {field_name}. Expected YYYY-MM-DD.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={field_name: "Expected YYYY-MM-DD."},
        ) from exc


def _parse_int(value: Any, field_name: str) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ApiError(
            f"Invalid integer for {field_name}.",
            status_code=422,
            code="VALIDATION_ERROR",
        ) from exc


def _dates_overlap(a_start: date, a_end: date | None, b_start: date, b_end: date | None) -> bool:
    if a_end is not None and a_end < b_start:
        return False
    if b_end is not None and b_end < a_start:
        return False
    return True


def serialize_timetable_entry(
    entry: TimetableEntry,
    *,
    class_map: dict[int, AcademicClass] | None = None,
    subj_map: dict[int, Subject] | None = None,
    teacher_map: dict[int, Teacher] | None = None,
    user_map: dict[int, User] | None = None,
) -> dict:
    cls = class_map.get(entry.class_id) if class_map is not None else db.session.get(AcademicClass, entry.class_id)
    subj = subj_map.get(entry.subject_id) if subj_map is not None else db.session.get(Subject, entry.subject_id)
    teacher = teacher_map.get(entry.teacher_id) if teacher_map is not None else db.session.get(Teacher, entry.teacher_id)
    teacher_user = (user_map.get(teacher.user_id) if user_map is not None else teacher.user) if teacher else None
    return {
        "id": entry.id,
        "classId": entry.class_id,
        "className": cls.name if cls else None,
        "subjectId": entry.subject_id,
        "subjectCode": subj.code if subj else None,
        "subjectName": subj.name if subj else None,
        "teacherId": entry.teacher_id,
        "teacherName": teacher_user.full_name if teacher_user else None,
        "termId": entry.term_id,
        "dayOfWeek": entry.day_of_week,
        "day": DAY_NAMES.get(entry.day_of_week),
        "startTime": entry.starts_at.strftime("%H:%M"),
        "endTime": entry.ends_at.strftime("%H:%M"),
        "room": entry.room,
        "effectiveFrom": entry.effective_from.isoformat(),
        "effectiveUntil": entry.effective_until.isoformat() if entry.effective_until else None,
        "isActive": entry.is_active,
    }


def serialize_holiday(holiday: Holiday) -> dict:
    return {
        "id": holiday.id,
        "date": holiday.holiday_date.isoformat(),
        "holidayDate": holiday.holiday_date.isoformat(),
        "name": holiday.name,
        "title": holiday.name,
        "description": holiday.description,
    }


def serialize_exception(exc_row: TimetableException) -> dict:
    return {
        "id": exc_row.id,
        "timetableEntryId": exc_row.timetable_entry_id,
        "exceptionDate": exc_row.exception_date.isoformat(),
        "exceptionType": exc_row.exception_type,
        "replacementDate": exc_row.replacement_date.isoformat() if exc_row.replacement_date else None,
        "replacementStartsAt": (
            exc_row.replacement_starts_at.strftime("%H:%M") if exc_row.replacement_starts_at else None
        ),
        "replacementEndsAt": (
            exc_row.replacement_ends_at.strftime("%H:%M") if exc_row.replacement_ends_at else None
        ),
        "reason": exc_row.reason,
    }


def _check_timetable_conflicts(
    *,
    exclude_id: int | None,
    day_of_week: int,
    starts_at: time,
    ends_at: time,
    effective_from: date,
    effective_until: date | None,
    class_id: int,
    teacher_id: int,
    room: str | None,
):
    candidates = TimetableEntry.query.filter(
        TimetableEntry.day_of_week == day_of_week,
        TimetableEntry.is_active.is_(True),
        TimetableEntry.starts_at < ends_at,
        TimetableEntry.ends_at > starts_at,
    )
    if exclude_id is not None:
        candidates = candidates.filter(TimetableEntry.id != exclude_id)

    for other in candidates.all():
        if not _dates_overlap(effective_from, effective_until, other.effective_from, other.effective_until):
            continue
        if other.class_id == class_id:
            raise ApiError(
                "Class already has an overlapping timetable period on this day.",
                status_code=409,
                code="TIMETABLE_CLASS_CONFLICT",
            )
        if other.teacher_id == teacher_id:
            raise ApiError(
                "Teacher already has an overlapping timetable period on this day.",
                status_code=409,
                code="TIMETABLE_TEACHER_CONFLICT",
            )
        if room and other.room and room.strip().lower() == other.room.strip().lower():
            raise ApiError(
                f"Room {room} is already booked during this time slot.",
                status_code=409,
                code="TIMETABLE_ROOM_CONFLICT",
            )


def list_timetable_entries(filters: Mapping[str, Any]) -> list[dict]:
    class_id = _parse_int(filters.get("classId"), "classId")
    teacher_id = _parse_int(filters.get("teacherId"), "teacherId")
    day = filters.get("dayOfWeek") or filters.get("day")

    query = TimetableEntry.query.filter(TimetableEntry.is_active.is_(True))
    if class_id is not None:
        query = query.filter(TimetableEntry.class_id == class_id)
    if teacher_id is not None:
        query = query.filter(TimetableEntry.teacher_id == teacher_id)
    if day:
        query = query.filter(TimetableEntry.day_of_week == _parse_day(day))

    rows = query.order_by(TimetableEntry.day_of_week.asc(), TimetableEntry.starts_at.asc()).all()
    if not rows:
        return []
    c_ids = {r.class_id for r in rows}
    s_ids = {r.subject_id for r in rows}
    t_ids = {r.teacher_id for r in rows}
    class_map = {c.id: c for c in AcademicClass.query.filter(AcademicClass.id.in_(c_ids)).all()}
    subj_map = {s.id: s for s in Subject.query.filter(Subject.id.in_(s_ids)).all()}
    teacher_map = {t.id: t for t in Teacher.query.filter(Teacher.id.in_(t_ids)).all()}
    u_ids = {t.user_id for t in teacher_map.values()}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(u_ids)).all()} if u_ids else {}
    return [
        serialize_timetable_entry(
            r,
            class_map=class_map,
            subj_map=subj_map,
            teacher_map=teacher_map,
            user_map=user_map,
        )
        for r in rows
    ]


def save_timetable_entry(entry_id: int | None, payload: dict, actor_user_id: int) -> dict:
    class_id = _parse_int(payload.get("classId"), "classId")
    teacher_id = _parse_int(payload.get("teacherId"), "teacherId")
    subject_id = _parse_int(payload.get("subjectId"), "subjectId")
    subject_code = str(payload.get("subjectCode") or "").strip()

    if class_id is None or teacher_id is None or (subject_id is None and not subject_code):
        raise ApiError(
            "classId, teacherId, and subjectId (or subjectCode) are required.",
            status_code=422,
            code="VALIDATION_ERROR",
        )

    cls = db.session.get(AcademicClass, class_id)
    if not cls or not cls.is_active:
        raise ApiError("Class not found or inactive.", status_code=404, code="NOT_FOUND")
    teacher = db.session.get(Teacher, teacher_id)
    if not teacher or not teacher.user.is_active:
        raise ApiError("Teacher not found or inactive.", status_code=404, code="NOT_FOUND")

    term_id = _parse_int(payload.get("termId"), "termId") or cls.term_id
    term = db.session.get(AcademicTerm, term_id)
    if not term or not term.is_active:
        raise ApiError("Academic term not found or inactive.", status_code=422, code="INVALID_TERM")

    if subject_id is not None:
        subj = db.session.get(Subject, subject_id)
    else:
        subj = Subject.query.filter(
            Subject.term_id == term_id,
            func.lower(Subject.code) == subject_code.lower(),
        ).first()
    if not subj or not subj.is_active:
        raise ApiError("Subject not found or inactive.", status_code=404, code="NOT_FOUND")

    # Enforce active teacher assignment before scheduling timetable slot
    assignment = TeacherAssignment.query.filter_by(
        teacher_id=teacher.id,
        class_id=cls.id,
        subject_id=subj.id,
        term_id=term_id,
        is_active=True,
    ).first()
    if not assignment:
        raise ApiError(
            "Teacher must have an active class and subject assignment before scheduling.",
            status_code=422,
            code="ASSIGNMENT_REQUIRED",
        )

    day_of_week = _parse_day(payload.get("dayOfWeek") if payload.get("dayOfWeek") is not None else payload.get("day"))
    starts_at = _parse_time(payload.get("startsAt") or payload.get("startTime"), "startTime")
    ends_at = _parse_time(payload.get("endsAt") or payload.get("endTime"), "endTime")
    if ends_at <= starts_at:
        raise ApiError(
            "End time must be after start time.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"endTime": "End time must be after start time."},
        )

    effective_from = _parse_date(payload.get("effectiveFrom"), "effectiveFrom") or term.starts_on
    effective_until = _parse_date(payload.get("effectiveUntil"), "effectiveUntil")
    if effective_until and effective_until < effective_from:
        raise ApiError(
            "Effective until date must be on or after effective from date.",
            status_code=422,
            code="VALIDATION_ERROR",
        )

    room = str(payload.get("room") or "").strip() or None
    _check_timetable_conflicts(
        exclude_id=entry_id,
        day_of_week=day_of_week,
        starts_at=starts_at,
        ends_at=ends_at,
        effective_from=effective_from,
        effective_until=effective_until,
        class_id=cls.id,
        teacher_id=teacher.id,
        room=room,
    )

    if entry_id is not None:
        entry = db.session.get(TimetableEntry, entry_id)
        if not entry:
            raise ApiError("Timetable entry not found.", status_code=404, code="NOT_FOUND")
        old_snap = serialize_timetable_entry(entry)
        entry.class_id = cls.id
        entry.subject_id = subj.id
        entry.teacher_id = teacher.id
        entry.term_id = term_id
        entry.day_of_week = day_of_week
        entry.starts_at = starts_at
        entry.ends_at = ends_at
        entry.room = room
        entry.effective_from = effective_from
        entry.effective_until = effective_until
        action = "timetable.updated"
    else:
        old_snap = None
        entry = TimetableEntry(
            class_id=cls.id,
            subject_id=subj.id,
            teacher_id=teacher.id,
            term_id=term_id,
            day_of_week=day_of_week,
            starts_at=starts_at,
            ends_at=ends_at,
            room=room,
            effective_from=effective_from,
            effective_until=effective_until,
            is_active=True,
        )
        db.session.add(entry)
        db.session.flush()
        action = "timetable.created"

    record_audit_log(
        actor_user_id=actor_user_id,
        action=action,
        entity_type="timetable_entry",
        entity_id=entry.id,
        old_values=old_snap,
        new_values=serialize_timetable_entry(entry),
    )
    db.session.commit()

    today_ist = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    if (
        entry.is_active
        and entry.day_of_week == today_ist.isoweekday()
        and entry.effective_from <= today_ist
        and (entry.effective_until is None or today_ist <= entry.effective_until)
    ):
        from app.sessions.services import generate_sessions

        generate_sessions(
            {
                "startDate": today_ist.isoformat(),
                "endDate": today_ist.isoformat(),
                "classId": entry.class_id,
            },
            actor_user_id=actor_user_id,
        )

    return serialize_timetable_entry(entry)


def deactivate_timetable_entry(entry_id: int, actor_user_id: int) -> dict:
    entry = db.session.get(TimetableEntry, entry_id)
    if not entry:
        raise ApiError("Timetable entry not found.", status_code=404, code="NOT_FOUND")
    old_snap = serialize_timetable_entry(entry)
    entry.is_active = False
    record_audit_log(
        actor_user_id=actor_user_id,
        action="timetable.deactivated",
        entity_type="timetable_entry",
        entity_id=entry.id,
        old_values=old_snap,
        new_values={"isActive": False},
    )
    db.session.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Holidays & Schedule Exceptions
# ---------------------------------------------------------------------------

def list_holidays() -> list[dict]:
    rows = Holiday.query.order_by(Holiday.holiday_date.asc()).all()
    return [serialize_holiday(r) for r in rows]


def save_holiday(holiday_id: int | None, payload: dict, actor_user_id: int) -> dict:
    holiday_date = _parse_date(payload.get("holidayDate") or payload.get("date"), "holidayDate")
    name = str(payload.get("name") or payload.get("title") or "").strip()
    description = str(payload.get("description") or payload.get("note") or "").strip() or None
    field_errors = {}
    if not holiday_date:
        field_errors["holidayDate"] = "Holiday date is required."
    if not name:
        field_errors["name"] = "Holiday name is required."
    if field_errors:
        raise ApiError("Validation failed.", status_code=422, code="VALIDATION_ERROR", field_errors=field_errors)

    dup_q = Holiday.query.filter(Holiday.holiday_date == holiday_date)
    if holiday_id is not None:
        dup_q = dup_q.filter(Holiday.id != holiday_id)
    if dup_q.first():
        raise ApiError("A holiday is already configured for this date.", status_code=409, code="DUPLICATE_HOLIDAY")

    if holiday_id is not None:
        holiday = db.session.get(Holiday, holiday_id)
        if not holiday:
            raise ApiError("Holiday not found.", status_code=404, code="NOT_FOUND")
        old_snap = serialize_holiday(holiday)
        holiday.holiday_date = holiday_date
        holiday.name = name
        holiday.description = description
        action = "holiday.updated"
    else:
        old_snap = None
        holiday = Holiday(
            holiday_date=holiday_date,
            name=name,
            description=description,
            created_by=actor_user_id,
        )
        db.session.add(holiday)
        db.session.flush()
        action = "holiday.created"

    record_audit_log(
        actor_user_id=actor_user_id,
        action=action,
        entity_type="holiday",
        entity_id=holiday.id,
        old_values=old_snap,
        new_values=serialize_holiday(holiday),
    )
    db.session.commit()
    return serialize_holiday(holiday)


def delete_holiday(holiday_id: int, actor_user_id: int) -> dict:
    holiday = db.session.get(Holiday, holiday_id)
    if not holiday:
        raise ApiError("Holiday not found.", status_code=404, code="NOT_FOUND")
    old_snap = serialize_holiday(holiday)
    db.session.delete(holiday)
    record_audit_log(
        actor_user_id=actor_user_id,
        action="holiday.deleted",
        entity_type="holiday",
        entity_id=holiday_id,
        old_values=old_snap,
    )
    db.session.commit()
    return {"ok": True}


def list_timetable_exceptions(timetable_entry_id: int | None = None) -> list[dict]:
    query = TimetableException.query
    if timetable_entry_id is not None:
        query = query.filter(TimetableException.timetable_entry_id == timetable_entry_id)
    rows = query.order_by(TimetableException.exception_date.desc()).all()
    return [serialize_exception(r) for r in rows]


def create_timetable_exception(payload: dict, actor_user_id: int) -> dict:
    entry_id = _parse_int(payload.get("timetableEntryId"), "timetableEntryId")
    exception_date = _parse_date(payload.get("exceptionDate") or payload.get("date"), "exceptionDate")
    exception_type = str(payload.get("exceptionType") or "").strip().lower()
    reason = str(payload.get("reason") or "").strip() or None

    if entry_id is None or not exception_date or exception_type not in {"cancelled", "rescheduled", "extra_class"}:
        raise ApiError(
            "Valid timetableEntryId, exceptionDate, and exceptionType (cancelled, rescheduled, extra_class) are required.",
            status_code=422,
            code="VALIDATION_ERROR",
        )

    entry = db.session.get(TimetableEntry, entry_id)
    if not entry:
        raise ApiError("Timetable entry not found.", status_code=404, code="NOT_FOUND")

    if TimetableException.query.filter_by(
        timetable_entry_id=entry_id, exception_date=exception_date
    ).first():
        raise ApiError(
            "An exception already exists for this timetable entry on this date.",
            status_code=409,
            code="DUPLICATE_EXCEPTION",
        )

    rep_date = _parse_date(payload.get("replacementDate"), "replacementDate")
    rep_start = None
    rep_end = None
    if exception_type == "rescheduled":
        rep_start = _parse_time(payload.get("replacementStartsAt"), "replacementStartsAt")
        rep_end = _parse_time(payload.get("replacementEndsAt"), "replacementEndsAt")
        if not rep_date or rep_end <= rep_start:
            raise ApiError(
                "Rescheduled exception requires replacementDate and replacementEndsAt > replacementStartsAt.",
                status_code=422,
                code="VALIDATION_ERROR",
            )
        rep_dow = rep_date.isoweekday()
        _check_timetable_conflicts(
            exclude_id=entry.id if rep_date == exception_date else None,
            day_of_week=rep_dow,
            starts_at=rep_start,
            ends_at=rep_end,
            effective_from=rep_date,
            effective_until=rep_date,
            class_id=entry.class_id,
            teacher_id=entry.teacher_id,
            room=entry.room,
        )
    elif exception_type == "extra_class" and (
        payload.get("replacementStartsAt") or payload.get("replacementEndsAt")
    ):
        rep_start = _parse_time(payload.get("replacementStartsAt"), "replacementStartsAt")
        rep_end = _parse_time(payload.get("replacementEndsAt"), "replacementEndsAt")
        if rep_end <= rep_start:
            raise ApiError(
                "Extra class replacementEndsAt must be after replacementStartsAt.",
                status_code=422,
                code="VALIDATION_ERROR",
            )

    exc_row = TimetableException(
        timetable_entry_id=entry.id,
        exception_date=exception_date,
        exception_type=exception_type,
        replacement_date=rep_date,
        replacement_starts_at=rep_start,
        replacement_ends_at=rep_end,
        reason=reason,
        created_by=actor_user_id,
    )
    db.session.add(exc_row)
    db.session.flush()
    record_audit_log(
        actor_user_id=actor_user_id,
        action="timetable_exception.created",
        entity_type="timetable_exception",
        entity_id=exc_row.id,
        new_values=serialize_exception(exc_row),
        reason=reason,
    )
    db.session.commit()
    return serialize_exception(exc_row)


def delete_timetable_exception(exception_id: int, actor_user_id: int) -> dict:
    exc_row = db.session.get(TimetableException, exception_id)
    if not exc_row:
        raise ApiError("Timetable exception not found.", status_code=404, code="NOT_FOUND")
    old_snap = serialize_exception(exc_row)
    db.session.delete(exc_row)
    record_audit_log(
        actor_user_id=actor_user_id,
        action="timetable_exception.deleted",
        entity_type="timetable_exception",
        entity_id=exception_id,
        old_values=old_snap,
    )
    db.session.commit()
    return {"ok": True}
