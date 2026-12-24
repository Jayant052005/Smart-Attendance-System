"""Attendance session generation, creation, lifecycle transitions, and history."""

from collections.abc import Mapping
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from flask import current_app
from sqlalchemy.exc import IntegrityError

from app.errors import ApiError
from app.extensions import db
from app.models.academic import AcademicClass, Subject
from app.models.attendance import ClassSession
from app.models.enrollment import TeacherAssignment
from app.models.profiles import Teacher
from app.models.security import AuditLog
from app.models.timetable import Holiday, TimetableEntry, TimetableException
from app.models.user import User
from app.security.audit import record_audit_log
from app.security.authz import get_authenticated_teacher

VALID_SESSION_STATUSES = {"scheduled", "active", "conducted", "cancelled", "not_conducted"}
TERMINAL_SESSION_STATUSES = {"conducted", "cancelled", "not_conducted"}
DEFAULT_WEEKEND_DAYS = frozenset({6, 7})  # Saturday=6, Sunday=7
MAX_GENERATION_DAYS = 90

_SESSION_STATE_ALIASES = {
    "scheduled": "scheduled",
    "active": "in-progress",
    "conducted": "submitted",
    "cancelled": "cancelled",
    "not_conducted": "not-conducted",
}


def _get_tz() -> ZoneInfo:
    tz_name = str(current_app.config.get("TIMEZONE") or "Asia/Kolkata")
    return ZoneInfo(tz_name)


def _today_ist() -> date:
    return datetime.now(_get_tz()).date()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_ist(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_get_tz())


def _ist_wall_to_utc(session_date: date, wall_time: time) -> datetime:
    return datetime.combine(session_date, wall_time, tzinfo=_get_tz()).astimezone(timezone.utc)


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
            field_errors={field_name: "Expected YYYY-MM-DD."},
        ) from exc


def _parse_time(value: Any, field_name: str) -> time | None:
    if value is None or value == "":
        return None
    if isinstance(value, time):
        return value
    raw = str(value).strip()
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


def _resolve_weekend_days(payload: Mapping[str, Any]) -> set[int]:
    if "weekendDays" in payload and payload["weekendDays"] is not None:
        raw_days = payload["weekendDays"]
        if not isinstance(raw_days, list):
            raise ApiError("weekendDays must be a list of integers (1-7).", status_code=422, code="VALIDATION_ERROR")
        parsed: set[int] = set()
        for item in raw_days:
            day_num = _parse_int(item, "weekendDays")
            if day_num is None or not (1 <= day_num <= 7):
                raise ApiError("weekendDays entries must be between 1 and 7.", status_code=422, code="VALIDATION_ERROR")
            parsed.add(day_num)
        return parsed

    policy = current_app.config.get("WEEKEND_POLICY") or {}
    days: set[int] = set()
    if policy.get("saturdayOff", True):
        days.add(6)
    if policy.get("sundayOff", True):
        days.add(7)
    if "saturdayOff" in payload and payload["saturdayOff"] is not None:
        if bool(payload["saturdayOff"]):
            days.add(6)
        else:
            days.discard(6)
    if "sundayOff" in payload and payload["sundayOff"] is not None:
        if bool(payload["sundayOff"]):
            days.add(7)
        else:
            days.discard(7)
    return days


def _has_active_assignment(entry: TimetableEntry) -> bool:
    return (
        TeacherAssignment.query.filter_by(
            teacher_id=entry.teacher_id,
            class_id=entry.class_id,
            subject_id=entry.subject_id,
            term_id=entry.term_id,
            is_active=True,
        ).first()
        is not None
    )


def _format_time_range(starts_ist: datetime | None, ends_ist: datetime | None) -> str:
    if not starts_ist or not ends_ist:
        return ""
    return f"{starts_ist.strftime('%I:%M %p')} - {ends_ist.strftime('%I:%M %p')}"


def serialize_session(
    session: ClassSession,
    include_history: bool = False,
    *,
    entry_map: dict[int, TimetableEntry] | None = None,
    class_map: dict[int, AcademicClass] | None = None,
    subj_map: dict[int, Subject] | None = None,
    teacher_map: dict[int, Teacher] | None = None,
    user_map: dict[int, User] | None = None,
) -> dict[str, Any]:
    entry = entry_map.get(session.timetable_entry_id) if entry_map is not None else db.session.get(TimetableEntry, session.timetable_entry_id)
    cls = (class_map.get(entry.class_id) if class_map is not None else db.session.get(AcademicClass, entry.class_id)) if entry else None
    subj = (subj_map.get(entry.subject_id) if subj_map is not None else db.session.get(Subject, entry.subject_id)) if entry else None
    teacher = (teacher_map.get(entry.teacher_id) if teacher_map is not None else db.session.get(Teacher, entry.teacher_id)) if entry else None
    teacher_user = (user_map.get(teacher.user_id) if user_map is not None else teacher.user) if teacher else None

    starts_ist = _as_ist(session.starts_at)
    ends_ist = _as_ist(session.ends_at)
    opened_ist = _as_ist(session.opened_at)
    submitted_ist = _as_ist(session.submitted_at)
    created_ist = _as_ist(session.created_at)

    data: dict[str, Any] = {
        "id": session.id,
        "timetableEntryId": session.timetable_entry_id,
        "sessionDate": session.session_date.isoformat(),
        "date": session.session_date.isoformat(),
        "timezone": str(_get_tz()),
        "startsAt": starts_ist.isoformat() if starts_ist else None,
        "endsAt": ends_ist.isoformat() if ends_ist else None,
        "startTime": starts_ist.strftime("%H:%M") if starts_ist else None,
        "endTime": ends_ist.strftime("%H:%M") if ends_ist else None,
        "time": _format_time_range(starts_ist, ends_ist),
        "period": f"{starts_ist.strftime('%H:%M')}-{ends_ist.strftime('%H:%M')}" if starts_ist and ends_ist else "",
        "status": session.status,
        "sessionState": _SESSION_STATE_ALIASES.get(session.status, session.status),
        "notConductedReason": session.not_conducted_reason,
        "openedAt": opened_ist.isoformat() if opened_ist else None,
        "submittedAt": submitted_ist.isoformat() if submitted_ist else None,
        "createdAt": created_ist.isoformat() if created_ist else None,
        "classId": entry.class_id if entry else None,
        "className": cls.name if cls else None,
        "section": cls.section if cls else None,
        "subjectId": entry.subject_id if entry else None,
        "subjectCode": subj.code if subj else None,
        "subject": subj.name if subj else None,
        "subjectName": subj.name if subj else None,
        "teacherId": entry.teacher_id if entry else None,
        "teacherName": teacher_user.full_name if teacher_user else None,
        "termId": entry.term_id if entry else None,
        "room": entry.room if entry else None,
    }

    if include_history:
        logs = (
            AuditLog.query.filter_by(entity_type="class_session", entity_id=session.id)
            .order_by(AuditLog.occurred_at.asc(), AuditLog.id.asc())
            .all()
        )
        data["history"] = [
            {
                "id": log.id,
                "action": log.action,
                "actorUserId": log.actor_user_id,
                "oldValues": log.old_values,
                "newValues": log.new_values,
                "reason": log.reason,
                "createdAt": (_as_ist(log.occurred_at).isoformat() if log.occurred_at else None),
            }
            for log in logs
        ]

    return data


def _require_session_and_access(
    session_id: int,
    *,
    actor_teacher: Teacher | None = None,
    require_active_assignment: bool = False,
) -> tuple[ClassSession, TimetableEntry]:
    session = db.session.get(ClassSession, session_id)
    if not session:
        raise ApiError("Class session not found.", status_code=404, code="NOT_FOUND")
    entry = db.session.get(TimetableEntry, session.timetable_entry_id)
    if not entry:
        raise ApiError("Timetable entry for session not found.", status_code=404, code="NOT_FOUND")

    if actor_teacher is not None:
        if entry.teacher_id != actor_teacher.id:
            raise ApiError(
                "You do not have permission to access this session.",
                status_code=403,
                code="FORBIDDEN",
            )
        if require_active_assignment and not _has_active_assignment(entry):
            raise ApiError(
                "Your active assignment for this class/subject is required to manage this session.",
                status_code=403,
                code="FORBIDDEN",
            )
    elif require_active_assignment and not _has_active_assignment(entry):
        raise ApiError(
            "Teacher does not have an active assignment for this class and subject.",
            status_code=422,
            code="ASSIGNMENT_REQUIRED",
        )

    return session, entry


def generate_sessions(payload: Mapping[str, Any], actor_user_id: int) -> dict[str, Any]:
    """Generate class sessions from timetable using Asia/Kolkata timezone, weekends, holidays, and exceptions."""
    target_date = _parse_date(payload.get("date"), "date")
    start_date = _parse_date(payload.get("startDate"), "startDate") or target_date or _today_ist()
    end_date = _parse_date(payload.get("endDate"), "endDate") or target_date or start_date

    if end_date < start_date:
        raise ApiError(
            "endDate must be on or after startDate.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"endDate": "endDate must be on or after startDate."},
        )
    if (end_date - start_date).days + 1 > MAX_GENERATION_DAYS:
        raise ApiError(
            f"Generation range cannot exceed {MAX_GENERATION_DAYS} days.",
            status_code=422,
            code="VALIDATION_ERROR",
        )

    class_id = _parse_int(payload.get("classId"), "classId")
    teacher_id = _parse_int(payload.get("teacherId"), "teacherId")
    weekend_days = _resolve_weekend_days(payload)

    holiday_rows = Holiday.query.filter(
        Holiday.holiday_date >= start_date,
        Holiday.holiday_date <= end_date,
    ).all()
    holiday_map = {h.holiday_date: h for h in holiday_rows}

    entries_q = TimetableEntry.query.filter(
        TimetableEntry.is_active.is_(True),
        TimetableEntry.effective_from <= end_date,
        (TimetableEntry.effective_until.is_(None)) | (TimetableEntry.effective_until >= start_date),
    )
    if class_id is not None:
        entries_q = entries_q.filter(TimetableEntry.class_id == class_id)
    if teacher_id is not None:
        entries_q = entries_q.filter(TimetableEntry.teacher_id == teacher_id)
    entries = entries_q.order_by(TimetableEntry.day_of_week.asc(), TimetableEntry.starts_at.asc()).all()
    entries_by_id = {e.id: e for e in entries}

    # Load existing sessions in range to prevent duplicates without relying solely on IntegrityError.
    existing_rows = ClassSession.query.filter(
        ClassSession.session_date >= start_date,
        ClassSession.session_date <= end_date,
    ).all()
    existing_keys = {(row.timetable_entry_id, row.session_date) for row in existing_rows}

    # Preload exceptions whose exception_date or replacement_date touches the target window.
    exc_rows = TimetableException.query.filter(
        ((TimetableException.exception_date >= start_date) & (TimetableException.exception_date <= end_date))
        | ((TimetableException.replacement_date >= start_date) & (TimetableException.replacement_date <= end_date))
    ).all()
    exc_by_entry_date: dict[tuple[int, date], TimetableException] = {}
    rescheduled_to_date: dict[date, list[TimetableException]] = {}
    extra_classes_by_date: dict[date, list[TimetableException]] = {}
    for exc in exc_rows:
        exc_by_entry_date[(exc.timetable_entry_id, exc.exception_date)] = exc
        if exc.exception_type == "rescheduled" and exc.replacement_date:
            rescheduled_to_date.setdefault(exc.replacement_date, []).append(exc)
        elif exc.exception_type == "extra_class":
            extra_classes_by_date.setdefault(exc.exception_date, []).append(exc)

    # Precompute active teacher assignments for candidate entries.
    valid_assignment_entry_ids: set[int] = set()
    for e in entries:
        teacher = db.session.get(Teacher, e.teacher_id)
        if teacher and teacher.user and teacher.user.is_active and _has_active_assignment(e):
            valid_assignment_entry_ids.add(e.id)

    created_sessions: list[ClassSession] = []
    skipped_existing = 0
    skipped_holidays: list[dict[str, str]] = []
    skipped_weekends: list[str] = []
    skipped_unassigned = 0
    skipped_rescheduled = 0

    current_day = start_date
    while current_day <= end_date:
        if current_day in holiday_map:
            skipped_holidays.append({"date": current_day.isoformat(), "name": holiday_map[current_day].name})
            current_day += timedelta(days=1)
            continue

        is_weekend = current_day.isoweekday() in weekend_days
        if is_weekend:
            skipped_weekends.append(current_day.isoformat())

        candidates: list[tuple[TimetableEntry, time, time, str, str | None]] = []

        if not is_weekend:
            dow = current_day.isoweekday()
            for entry in entries:
                if entry.day_of_week != dow:
                    continue
                if entry.effective_from > current_day:
                    continue
                if entry.effective_until is not None and entry.effective_until < current_day:
                    continue

                exc = exc_by_entry_date.get((entry.id, current_day))
                if exc:
                    if exc.exception_type == "cancelled":
                        candidates.append(
                            (
                                entry,
                                entry.starts_at,
                                entry.ends_at,
                                "cancelled",
                                exc.reason or "Cancelled via timetable exception",
                            )
                        )
                        continue
                    if exc.exception_type == "rescheduled":
                        if exc.replacement_date == current_day and exc.replacement_starts_at and exc.replacement_ends_at:
                            # Same-day time change handled in rescheduled_to_date below.
                            continue
                        skipped_rescheduled += 1
                        continue

                candidates.append((entry, entry.starts_at, entry.ends_at, "scheduled", None))

        # Apply incoming rescheduled slots and extra_class exceptions on current_day (even on weekends).
        for exc in rescheduled_to_date.get(current_day, []):
            entry = entries_by_id.get(exc.timetable_entry_id)
            if not entry or not exc.replacement_starts_at or not exc.replacement_ends_at:
                continue
            candidates.append(
                (entry, exc.replacement_starts_at, exc.replacement_ends_at, "scheduled", None)
            )

        for exc in extra_classes_by_date.get(current_day, []):
            entry = entries_by_id.get(exc.timetable_entry_id)
            if not entry:
                continue
            slot_start = exc.replacement_starts_at or entry.starts_at
            slot_end = exc.replacement_ends_at or entry.ends_at
            candidates.append((entry, slot_start, slot_end, "scheduled", None))

        for entry, slot_start, slot_end, initial_status, cancel_reason in candidates:
            key = (entry.id, current_day)
            if key in existing_keys:
                skipped_existing += 1
                continue
            if entry.id not in valid_assignment_entry_ids:
                skipped_unassigned += 1
                continue

            session = ClassSession(
                timetable_entry_id=entry.id,
                session_date=current_day,
                starts_at=_ist_wall_to_utc(current_day, slot_start),
                ends_at=_ist_wall_to_utc(current_day, slot_end),
                status=initial_status,
                not_conducted_reason=cancel_reason,
            )
            db.session.add(session)
            db.session.flush()
            existing_keys.add(key)
            created_sessions.append(session)
            record_audit_log(
                actor_user_id=actor_user_id,
                action="session.generated",
                entity_type="class_session",
                entity_id=session.id,
                new_values={
                    "timetableEntryId": entry.id,
                    "sessionDate": current_day.isoformat(),
                    "status": initial_status,
                },
                reason=cancel_reason,
            )

        current_day += timedelta(days=1)

    db.session.commit()
    return {
        "timezone": str(_get_tz()),
        "startDate": start_date.isoformat(),
        "endDate": end_date.isoformat(),
        "createdCount": len(created_sessions),
        "skippedExisting": skipped_existing,
        "skippedHolidays": skipped_holidays,
        "skippedWeekends": skipped_weekends,
        "skippedUnassigned": skipped_unassigned,
        "skippedRescheduled": skipped_rescheduled,
        "items": [serialize_session(s) for s in created_sessions],
    }


def create_session(
    payload: Mapping[str, Any],
    actor_user_id: int,
    *,
    actor_teacher: Teacher | None = None,
) -> dict[str, Any]:
    """Create a single class session from an active timetable entry, preventing duplicates."""
    entry_id = _parse_int(payload.get("timetableEntryId"), "timetableEntryId")
    if entry_id is None:
        raise ApiError(
            "timetableEntryId is required.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"timetableEntryId": "timetableEntryId is required."},
        )

    entry = db.session.get(TimetableEntry, entry_id)
    if not entry or not entry.is_active:
        raise ApiError("Active timetable entry not found.", status_code=404, code="NOT_FOUND")

    if actor_teacher is not None:
        if entry.teacher_id != actor_teacher.id:
            raise ApiError(
                "You can only create sessions for your own assigned timetable entries.",
                status_code=403,
                code="FORBIDDEN",
            )
        if not _has_active_assignment(entry):
            raise ApiError(
                "Active teacher assignment is required before creating a session.",
                status_code=403,
                code="FORBIDDEN",
            )
    else:
        teacher = db.session.get(Teacher, entry.teacher_id)
        if not teacher or not teacher.user or not teacher.user.is_active or not _has_active_assignment(entry):
            raise ApiError(
                "Teacher must be active and assigned to this class and subject.",
                status_code=422,
                code="ASSIGNMENT_REQUIRED",
            )

    session_date = _parse_date(payload.get("sessionDate") or payload.get("date"), "sessionDate") or _today_ist()

    # Check holiday and exception rules for session_date.
    holiday = Holiday.query.filter_by(holiday_date=session_date).first()
    if holiday:
        raise ApiError(
            f"Cannot create session on holiday ({holiday.name}).",
            status_code=422,
            code="HOLIDAY_CONFLICT",
        )

    exc = TimetableException.query.filter_by(timetable_entry_id=entry.id, exception_date=session_date).first()
    rescheduled_here = TimetableException.query.filter_by(
        timetable_entry_id=entry.id, exception_type="rescheduled", replacement_date=session_date
    ).first()
    has_override_exception = bool(
        (exc and exc.exception_type == "extra_class") or rescheduled_here
    )

    if exc and exc.exception_type == "cancelled":
        raise ApiError(
            "This timetable slot is cancelled for the selected date.",
            status_code=422,
            code="CANCELLED_BY_EXCEPTION",
        )

    weekend_days = _resolve_weekend_days(payload)
    allow_weekend = bool(payload.get("allowWeekend", False))
    if session_date.isoweekday() in weekend_days and not has_override_exception and not allow_weekend:
        raise ApiError(
            "Cannot create a regular session on a weekend without an extra_class/rescheduled exception.",
            status_code=422,
            code="WEEKEND_BLOCKED",
        )

    if not has_override_exception:
        if entry.effective_from > session_date or (entry.effective_until and entry.effective_until < session_date):
            raise ApiError(
                "Selected date is outside the timetable entry effective date range.",
                status_code=422,
                code="VALIDATION_ERROR",
            )
        if session_date.isoweekday() != entry.day_of_week and not allow_weekend:
            raise ApiError(
                "Selected date does not match the timetable entry day of week.",
                status_code=422,
                code="VALIDATION_ERROR",
            )

    if ClassSession.query.filter_by(timetable_entry_id=entry.id, session_date=session_date).first():
        raise ApiError(
            "A session already exists for this timetable entry on the selected date.",
            status_code=409,
            code="DUPLICATE_SESSION",
        )

    default_start = (
        rescheduled_here.replacement_starts_at
        if rescheduled_here and rescheduled_here.replacement_starts_at
        else (exc.replacement_starts_at if exc and exc.replacement_starts_at else entry.starts_at)
    )
    default_end = (
        rescheduled_here.replacement_ends_at
        if rescheduled_here and rescheduled_here.replacement_ends_at
        else (exc.replacement_ends_at if exc and exc.replacement_ends_at else entry.ends_at)
    )
    slot_start = _parse_time(payload.get("startsAt") or payload.get("startTime"), "startTime") or default_start
    slot_end = _parse_time(payload.get("endsAt") or payload.get("endTime"), "endTime") or default_end
    if slot_end <= slot_start:
        raise ApiError("End time must be after start time.", status_code=422, code="VALIDATION_ERROR")

    activate_now = bool(payload.get("activate", False))
    initial_status = "active" if activate_now else "scheduled"
    opened_at = _utcnow() if activate_now else None

    session = ClassSession(
        timetable_entry_id=entry.id,
        session_date=session_date,
        starts_at=_ist_wall_to_utc(session_date, slot_start),
        ends_at=_ist_wall_to_utc(session_date, slot_end),
        status=initial_status,
        opened_at=opened_at,
    )
    db.session.add(session)
    try:
        db.session.flush()
    except IntegrityError as exc_err:
        db.session.rollback()
        raise ApiError(
            "A session already exists for this timetable entry on the selected date.",
            status_code=409,
            code="DUPLICATE_SESSION",
        ) from exc_err

    record_audit_log(
        actor_user_id=actor_user_id,
        action="session.created",
        entity_type="class_session",
        entity_id=session.id,
        new_values=serialize_session(session),
    )
    db.session.commit()
    return serialize_session(session)


def list_sessions(filters: Mapping[str, Any], *, actor_teacher: Teacher | None = None) -> list[dict[str, Any]]:
    query = db.session.query(ClassSession).join(
        TimetableEntry, TimetableEntry.id == ClassSession.timetable_entry_id
    )

    if actor_teacher is not None:
        query = query.filter(TimetableEntry.teacher_id == actor_teacher.id)
    else:
        teacher_id = _parse_int(filters.get("teacherId"), "teacherId")
        if teacher_id is not None:
            query = query.filter(TimetableEntry.teacher_id == teacher_id)

    class_id = _parse_int(filters.get("classId"), "classId")
    if class_id is not None:
        query = query.filter(TimetableEntry.class_id == class_id)

    subject_id = _parse_int(filters.get("subjectId"), "subjectId")
    if subject_id is not None:
        query = query.filter(TimetableEntry.subject_id == subject_id)

    entry_id = _parse_int(filters.get("timetableEntryId"), "timetableEntryId")
    if entry_id is not None:
        query = query.filter(ClassSession.timetable_entry_id == entry_id)

    target_date = _parse_date(filters.get("date"), "date")
    if target_date is not None:
        query = query.filter(ClassSession.session_date == target_date)
    else:
        start_date = _parse_date(filters.get("startDate") or filters.get("dateFrom"), "startDate")
        end_date = _parse_date(filters.get("endDate") or filters.get("dateTo"), "endDate")
        if start_date is not None:
            query = query.filter(ClassSession.session_date >= start_date)
        if end_date is not None:
            query = query.filter(ClassSession.session_date <= end_date)

    status = str(filters.get("status") or "").strip().lower()
    if status:
        if status not in VALID_SESSION_STATUSES:
            raise ApiError("Invalid status filter.", status_code=422, code="VALIDATION_ERROR")
        query = query.filter(ClassSession.status == status)

    rows = query.order_by(ClassSession.session_date.desc(), ClassSession.starts_at.asc()).all()
    include_history = str(filters.get("includeHistory") or "").strip().lower() in {"1", "true", "yes"}
    if not rows:
        return []
    e_ids = {s.timetable_entry_id for s in rows}
    entry_map = {e.id: e for e in TimetableEntry.query.filter(TimetableEntry.id.in_(e_ids)).all()}
    c_ids = {e.class_id for e in entry_map.values()}
    s_ids = {e.subject_id for e in entry_map.values()}
    t_ids = {e.teacher_id for e in entry_map.values()}
    class_map = {c.id: c for c in AcademicClass.query.filter(AcademicClass.id.in_(c_ids)).all()} if c_ids else {}
    subj_map = {s.id: s for s in Subject.query.filter(Subject.id.in_(s_ids)).all()} if s_ids else {}
    teacher_map = {t.id: t for t in Teacher.query.filter(Teacher.id.in_(t_ids)).all()} if t_ids else {}
    u_ids = {t.user_id for t in teacher_map.values()}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(u_ids)).all()} if u_ids else {}
    return [
        serialize_session(
            s,
            include_history=include_history,
            entry_map=entry_map,
            class_map=class_map,
            subj_map=subj_map,
            teacher_map=teacher_map,
            user_map=user_map,
        )
        for s in rows
    ]


def get_session_detail(session_id: int, *, actor_teacher: Teacher | None = None) -> dict[str, Any]:
    session, _ = _require_session_and_access(session_id, actor_teacher=actor_teacher, require_active_assignment=False)
    return serialize_session(session, include_history=True)


def activate_session(
    session_id: int,
    actor_user_id: int,
    *,
    actor_teacher: Teacher | None = None,
) -> dict[str, Any]:
    session, _ = _require_session_and_access(session_id, actor_teacher=actor_teacher, require_active_assignment=True)
    if session.status != "scheduled":
        raise ApiError(
            f"Only scheduled sessions can be activated (current status: {session.status}).",
            status_code=409,
            code="INVALID_SESSION_STATE",
        )
    old_snap = serialize_session(session)
    session.status = "active"
    if session.opened_at is None:
        session.opened_at = _utcnow()
    record_audit_log(
        actor_user_id=actor_user_id,
        action="session.activated",
        entity_type="class_session",
        entity_id=session.id,
        old_values=old_snap,
        new_values=serialize_session(session),
    )
    db.session.commit()
    return serialize_session(session, include_history=True)


def close_session(
    session_id: int,
    actor_user_id: int,
    *,
    actor_teacher: Teacher | None = None,
) -> dict[str, Any]:
    session, _ = _require_session_and_access(session_id, actor_teacher=actor_teacher, require_active_assignment=True)
    if session.status not in {"scheduled", "active"}:
        raise ApiError(
            f"Only scheduled or active sessions can be closed as conducted (current status: {session.status}).",
            status_code=409,
            code="INVALID_SESSION_STATE",
        )
    old_snap = serialize_session(session)
    now = _utcnow()
    if session.opened_at is None:
        session.opened_at = now
    session.status = "conducted"
    session.submitted_at = now
    record_audit_log(
        actor_user_id=actor_user_id,
        action="session.closed",
        entity_type="class_session",
        entity_id=session.id,
        old_values=old_snap,
        new_values=serialize_session(session),
    )
    db.session.commit()
    return serialize_session(session, include_history=True)


def cancel_session(
    session_id: int,
    payload: Mapping[str, Any],
    actor_user_id: int,
    *,
    actor_teacher: Teacher | None = None,
) -> dict[str, Any]:
    session, _ = _require_session_and_access(
        session_id,
        actor_teacher=actor_teacher,
        require_active_assignment=(actor_teacher is not None),
    )
    if session.status in TERMINAL_SESSION_STATUSES:
        raise ApiError(
            f"Cannot cancel a session that is already {session.status}.",
            status_code=409,
            code="INVALID_SESSION_STATE",
        )
    reason = str(payload.get("reason") or "").strip() or None
    old_snap = serialize_session(session)
    session.status = "cancelled"
    if reason:
        session.not_conducted_reason = reason
    session.submitted_at = _utcnow()
    record_audit_log(
        actor_user_id=actor_user_id,
        action="session.cancelled",
        entity_type="class_session",
        entity_id=session.id,
        old_values=old_snap,
        new_values=serialize_session(session),
        reason=reason,
    )
    db.session.commit()
    return serialize_session(session, include_history=True)


def mark_session_not_conducted(
    session_id: int,
    payload: Mapping[str, Any],
    actor_user_id: int,
    *,
    actor_teacher: Teacher | None = None,
) -> dict[str, Any]:
    session, _ = _require_session_and_access(
        session_id,
        actor_teacher=actor_teacher,
        require_active_assignment=(actor_teacher is not None),
    )
    if session.status in TERMINAL_SESSION_STATUSES:
        raise ApiError(
            f"Cannot mark session not conducted when status is already {session.status}.",
            status_code=409,
            code="INVALID_SESSION_STATE",
        )
    reason = str(payload.get("reason") or "").strip()
    if not reason:
        raise ApiError(
            "Reason is required when marking a session as not conducted.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"reason": "Reason is required."},
        )
    old_snap = serialize_session(session)
    session.status = "not_conducted"
    session.not_conducted_reason = reason
    session.submitted_at = _utcnow()
    record_audit_log(
        actor_user_id=actor_user_id,
        action="session.not_conducted",
        entity_type="class_session",
        entity_id=session.id,
        old_values=old_snap,
        new_values=serialize_session(session),
        reason=reason,
    )
    db.session.commit()
    return serialize_session(session, include_history=True)


def get_teacher_sessions_payload(filters: Mapping[str, Any]) -> dict[str, Any]:
    from app.attendance.services import get_session_roster

    teacher = get_authenticated_teacher()
    today = _today_ist()
    target_date = _parse_date(filters.get("date"), "date") or today
    if not any(filters.get(k) for k in ("startDate", "dateFrom", "endDate", "dateTo")):
        try:
            generate_sessions(
                {"date": target_date.isoformat(), "teacherId": teacher.id},
                actor_user_id=teacher.user_id,
            )
        except ApiError:
            pass
    items = list_sessions(filters, actor_teacher=teacher)
    today_iso = today.isoformat()
    items.sort(
        key=lambda s: (
            0 if s.get("date") == today_iso else (1 if (s.get("date") or "") > today_iso else 2),
            s.get("date") or "",
            s.get("period") or "",
        )
    )
    rosters: dict[str, list[dict[str, Any]]] = {}
    corrections: list[dict[str, Any]] = []
    for sess in items:
        sid = sess["id"]
        try:
            roster_data = get_session_roster(sid, actor_teacher=teacher)
            rosters[str(sid)] = roster_data["items"]
            corrections.extend(roster_data["corrections"])
        except ApiError:
            rosters[str(sid)] = []
    today_holiday = Holiday.query.filter_by(holiday_date=today).first()
    return {
        "profile": {
            "id": teacher.id,
            "name": teacher.user.full_name,
            "email": teacher.user.email,
            "employeeCode": teacher.employee_id,
        },
        "items": items,
        "assignedSessions": items,
        "rosters": rosters,
        "corrections": corrections,
        "holidayToday": (
            {"date": today.isoformat(), "name": today_holiday.name}
            if today_holiday
            else None
        ),
    }
