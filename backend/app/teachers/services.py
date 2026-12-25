"""Teacher CRUD, class/subject assignments, and strictly scoped teacher views."""

from collections.abc import Mapping
from datetime import date
from typing import Any
from sqlalchemy import func, or_

from app.academics.services import serialize_class
from app.errors import ApiError
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Subject
from app.models.attendance import AttendanceRecord, ClassSession
from app.models.enrollment import StudentEnrollment, TeacherAssignment
from app.models.profiles import Student, Teacher
from app.models.timetable import TimetableEntry
from app.models.user import User
from app.security.audit import record_audit_log
from app.security.authz import get_authenticated_teacher, require_teacher_class_access
from app.students.services import serialize_student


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


def serialize_teacher(
    teacher: Teacher,
    *,
    user_map: dict[int, User] | None = None,
    dept_map: dict[int, Department] | None = None,
) -> dict:
    user = user_map.get(teacher.user_id) if user_map is not None else teacher.user
    dept = (dept_map.get(teacher.department_id) if dept_map is not None else db.session.get(Department, teacher.department_id)) if teacher.department_id else None
    return {
        "id": teacher.id,
        "userId": user.id,
        "employeeCode": teacher.employee_id,
        "employeeId": teacher.employee_id,
        "name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "departmentId": teacher.department_id,
        "department": dept.name if dept else None,
        "designation": teacher.designation,
        "status": "Active" if user.is_active else "Inactive",
        "isActive": user.is_active,
    }


def serialize_assignment(
    asn: TeacherAssignment,
    *,
    teacher_map: dict[int, Teacher] | None = None,
    user_map: dict[int, User] | None = None,
    class_map: dict[int, AcademicClass] | None = None,
    subj_map: dict[int, Subject] | None = None,
    term_map: dict[int, AcademicTerm] | None = None,
) -> dict:
    teacher = teacher_map.get(asn.teacher_id) if teacher_map is not None else db.session.get(Teacher, asn.teacher_id)
    teacher_user = (user_map.get(teacher.user_id) if user_map is not None else teacher.user) if teacher else None
    cls = class_map.get(asn.class_id) if class_map is not None else db.session.get(AcademicClass, asn.class_id)
    subj = subj_map.get(asn.subject_id) if subj_map is not None else db.session.get(Subject, asn.subject_id)
    term = term_map.get(asn.term_id) if term_map is not None else db.session.get(AcademicTerm, asn.term_id)
    return {
        "id": asn.id,
        "teacherId": asn.teacher_id,
        "teacherName": teacher_user.full_name if teacher_user else None,
        "employeeCode": teacher.employee_id if teacher else None,
        "classId": asn.class_id,
        "className": cls.name if cls else None,
        "section": cls.section if cls else None,
        "subjectId": asn.subject_id,
        "subjectCode": subj.code if subj else None,
        "subjectName": subj.name if subj else None,
        "termId": asn.term_id,
        "semesterLabel": term.name if term else None,
        "assignedFrom": asn.assigned_from.isoformat() if asn.assigned_from else None,
        "assignedUntil": asn.assigned_until.isoformat() if asn.assigned_until else None,
        "status": "Active" if asn.is_active else "Inactive",
        "isActive": asn.is_active,
    }


def _resolve_department_id(payload: dict) -> int | None:
    dept_id = _parse_int(payload.get("departmentId"), "departmentId")
    if dept_id is not None:
        if not db.session.get(Department, dept_id):
            raise ApiError("Department not found.", status_code=404, code="NOT_FOUND")
        return dept_id

    dept_text = str(payload.get("department") or "").strip()
    if not dept_text:
        return None
    dept = Department.query.filter(
        or_(
            func.lower(Department.name) == dept_text.lower(),
            func.lower(Department.code) == dept_text.lower(),
        )
    ).first()
    if not dept:
        raise ApiError("Department not found.", status_code=404, code="NOT_FOUND")
    return dept.id


def register_teacher(payload: dict, actor_user_id: int) -> dict:
    full_name = str(payload.get("name") or payload.get("fullName") or "").strip()
    email = str(payload.get("email") or "").strip().lower()
    employee_id = str(payload.get("employeeId") or payload.get("employeeCode") or "").strip()
    designation = str(payload.get("designation") or "").strip() or None
    phone = str(payload.get("phone") or "").strip() or None
    raw_password = str(payload.get("password") or "ChangeMe123!")

    field_errors = {}
    if not full_name:
        field_errors["name"] = "Full name is required."
    if not email:
        field_errors["email"] = "Email is required."
    if not employee_id:
        field_errors["employeeCode"] = "Employee code is required."
    if field_errors:
        raise ApiError("Validation failed.", status_code=422, code="VALIDATION_ERROR", field_errors=field_errors)

    if User.query.filter_by(email=email).first():
        raise ApiError("Email is already registered.", status_code=409, code="DUPLICATE_EMAIL")
    if Teacher.query.filter(func.lower(Teacher.employee_id) == employee_id.lower()).first():
        raise ApiError("Employee code already exists.", status_code=409, code="DUPLICATE_TEACHER_ID")

    dept_id = _resolve_department_id(payload)
    is_active = str(payload.get("status", "Active")).strip().lower() != "inactive"
    if "isActive" in payload:
        is_active = bool(payload["isActive"])

    user = User(
        email=email,
        role="teacher",
        full_name=full_name,
        phone=phone,
        is_active=is_active,
    )
    user.set_password(raw_password)
    db.session.add(user)
    db.session.flush()

    teacher = Teacher(
        user_id=user.id,
        employee_id=employee_id,
        department_id=dept_id,
        designation=designation,
    )
    db.session.add(teacher)
    db.session.flush()

    record_audit_log(
        actor_user_id=actor_user_id,
        action="teacher.registered",
        entity_type="teacher",
        entity_id=teacher.id,
        new_values={"employeeCode": employee_id, "departmentId": dept_id},
    )
    db.session.commit()
    return serialize_teacher(teacher)


def list_teachers(filters: Mapping[str, Any]) -> dict:
    q_text = str(filters.get("q") or "").strip().lower()
    dept_id = _parse_int(filters.get("departmentId"), "departmentId")
    status = str(filters.get("status") or "").strip().lower()
    page = max(1, _parse_int(filters.get("page"), "page") or 1)
    per_page = min(100, max(1, _parse_int(filters.get("perPage"), "perPage") or 20))

    query = db.session.query(Teacher).join(User, User.id == Teacher.user_id)
    if q_text:
        like_pat = f"%{q_text}%"
        query = query.filter(
            or_(
                func.lower(User.full_name).like(like_pat),
                func.lower(User.email).like(like_pat),
                func.lower(Teacher.employee_id).like(like_pat),
                func.lower(func.coalesce(Teacher.designation, "")).like(like_pat),
            )
        )
    if dept_id is not None:
        query = query.filter(Teacher.department_id == dept_id)
    if status == "active":
        query = query.filter(User.__table__.c.is_active.is_(True))
    elif status == "inactive":
        query = query.filter(User.__table__.c.is_active.is_(False))

    total = query.count()
    rows = query.order_by(Teacher.id.desc()).offset((page - 1) * per_page).limit(per_page).all()
    user_ids = [t.user_id for t in rows]
    dept_ids = [t.department_id for t in rows if t.department_id]
    user_map = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}
    dept_map = {d.id: d for d in Department.query.filter(Department.id.in_(dept_ids)).all()} if dept_ids else {}
    return {
        "items": [serialize_teacher(t, user_map=user_map, dept_map=dept_map) for t in rows],
        "total": total,
        "page": page,
        "perPage": per_page,
    }


def update_teacher(teacher_id: int, payload: dict, actor_user_id: int) -> dict:
    teacher = db.session.get(Teacher, teacher_id)
    if not teacher:
        raise ApiError("Teacher not found.", status_code=404, code="NOT_FOUND")
    user = teacher.user
    old_snap = serialize_teacher(teacher)

    if "email" in payload and payload["email"]:
        new_email = str(payload["email"]).strip().lower()
        if User.query.filter(User.email == new_email, User.id != user.id).first():
            raise ApiError("Email already in use.", status_code=409, code="DUPLICATE_EMAIL")
        user.email = new_email

    if "name" in payload or "fullName" in payload:
        new_name = str(payload.get("name") or payload.get("fullName") or "").strip()
        if not new_name:
            raise ApiError("Name cannot be empty.", status_code=422, code="VALIDATION_ERROR")
        user.full_name = new_name

    if "phone" in payload:
        user.phone = str(payload["phone"] or "").strip() or None

    new_emp = payload.get("employeeId") or payload.get("employeeCode")
    if new_emp:
        new_emp = str(new_emp).strip()
        if Teacher.query.filter(
            func.lower(Teacher.employee_id) == new_emp.lower(), Teacher.id != teacher.id
        ).first():
            raise ApiError("Employee code already in use.", status_code=409, code="DUPLICATE_TEACHER_ID")
        teacher.employee_id = new_emp

    if "designation" in payload:
        teacher.designation = str(payload["designation"] or "").strip() or None

    if "departmentId" in payload or "department" in payload:
        teacher.department_id = _resolve_department_id(payload)

    record_audit_log(
        actor_user_id=actor_user_id,
        action="teacher.updated",
        entity_type="teacher",
        entity_id=teacher.id,
        old_values=old_snap,
        new_values=serialize_teacher(teacher),
    )
    db.session.commit()
    return serialize_teacher(teacher)


def set_teacher_status(teacher_id: int, is_active: bool, actor_user_id: int) -> dict:
    teacher = db.session.get(Teacher, teacher_id)
    if not teacher:
        raise ApiError("Teacher not found.", status_code=404, code="NOT_FOUND")
    old_val = {"isActive": teacher.user.is_active}
    teacher.user.is_active = is_active
    record_audit_log(
        actor_user_id=actor_user_id,
        action="teacher.status_changed",
        entity_type="teacher",
        entity_id=teacher.id,
        old_values=old_val,
        new_values={"isActive": is_active},
    )
    db.session.commit()
    return serialize_teacher(teacher)


# ---------------------------------------------------------------------------
# Teacher Class & Subject Assignments
# ---------------------------------------------------------------------------

def create_teacher_assignment(
    payload: dict, actor_user_id: int, *, teacher_id_override: int | None = None
) -> dict:
    teacher_id = teacher_id_override or _parse_int(payload.get("teacherId"), "teacherId")
    class_id = _parse_int(payload.get("classId"), "classId")
    subject_id = _parse_int(payload.get("subjectId"), "subjectId")
    subject_code = str(payload.get("subjectCode") or "").strip()
    term_id = _parse_int(payload.get("termId"), "termId")
    assigned_from = _parse_date(payload.get("assignedFrom"), "assignedFrom")
    assigned_until = _parse_date(payload.get("assignedUntil"), "assignedUntil")

    field_errors = {}
    if teacher_id is None:
        field_errors["teacherId"] = "Teacher is required."
    if class_id is None:
        field_errors["classId"] = "Class is required."
    if subject_id is None and not subject_code:
        field_errors["subjectId"] = "Subject is required."
    if field_errors:
        raise ApiError("Validation failed.", status_code=422, code="VALIDATION_ERROR", field_errors=field_errors)

    if assigned_from and assigned_until and assigned_until < assigned_from:
        raise ApiError(
            "Assignment end date must be on or after start date.",
            status_code=422,
            code="VALIDATION_ERROR",
        )

    teacher = db.session.get(Teacher, teacher_id)
    if not teacher:
        raise ApiError("Teacher not found.", status_code=404, code="NOT_FOUND")
    if not teacher.user.is_active:
        raise ApiError("Cannot assign an inactive teacher.", status_code=422, code="INACTIVE_TEACHER")

    cls = db.session.get(AcademicClass, class_id)
    if not cls or not cls.is_active:
        raise ApiError("Class not found or inactive.", status_code=422, code="INVALID_CLASS")

    term_id = term_id or cls.term_id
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
        raise ApiError("Subject not found or inactive.", status_code=422, code="INVALID_SUBJECT")
    if subj.term_id != term_id or cls.term_id != term_id:
        raise ApiError(
            "Class, subject, and assignment term must match.",
            status_code=422,
            code="TERM_MISMATCH",
        )

    existing = TeacherAssignment.query.filter_by(
        teacher_id=teacher.id,
        class_id=cls.id,
        subject_id=subj.id,
        term_id=term_id,
    ).first()
    if existing:
        if existing.is_active:
            raise ApiError(
                "This teacher-class-subject assignment already exists.",
                status_code=409,
                code="DUPLICATE_ASSIGNMENT",
            )
        existing.is_active = True
        existing.assigned_from = assigned_from
        existing.assigned_until = assigned_until
        asn = existing
        action = "teacher.assignment_reactivated"
    else:
        asn = TeacherAssignment(
            teacher_id=teacher.id,
            class_id=cls.id,
            subject_id=subj.id,
            term_id=term_id,
            assigned_from=assigned_from,
            assigned_until=assigned_until,
            is_active=True,
        )
        db.session.add(asn)
        db.session.flush()
        action = "teacher.assigned"

    record_audit_log(
        actor_user_id=actor_user_id,
        action=action,
        entity_type="teacher_assignment",
        entity_id=asn.id,
        new_values=serialize_assignment(asn),
    )
    db.session.commit()
    return serialize_assignment(asn)


def list_assignments(filters: Mapping[str, Any]) -> list[dict]:
    teacher_id = _parse_int(filters.get("teacherId"), "teacherId")
    class_id = _parse_int(filters.get("classId"), "classId")
    subject_id = _parse_int(filters.get("subjectId"), "subjectId")
    term_id = _parse_int(filters.get("termId"), "termId")
    active_only = str(filters.get("activeOnly", "true")).strip().lower() != "false"

    query = TeacherAssignment.query
    if active_only:
        query = query.filter(TeacherAssignment.is_active.is_(True))
    if teacher_id is not None:
        query = query.filter(TeacherAssignment.teacher_id == teacher_id)
    if class_id is not None:
        query = query.filter(TeacherAssignment.class_id == class_id)
    if subject_id is not None:
        query = query.filter(TeacherAssignment.subject_id == subject_id)
    if term_id is not None:
        query = query.filter(TeacherAssignment.term_id == term_id)

    rows = query.order_by(TeacherAssignment.id.desc()).all()
    if not rows:
        return []
    t_ids = {r.teacher_id for r in rows}
    c_ids = {r.class_id for r in rows}
    s_ids = {r.subject_id for r in rows}
    term_ids = {r.term_id for r in rows}
    teacher_map = {t.id: t for t in Teacher.query.filter(Teacher.id.in_(t_ids)).all()}
    u_ids = {t.user_id for t in teacher_map.values()}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(u_ids)).all()} if u_ids else {}
    class_map = {c.id: c for c in AcademicClass.query.filter(AcademicClass.id.in_(c_ids)).all()}
    subj_map = {s.id: s for s in Subject.query.filter(Subject.id.in_(s_ids)).all()}
    term_map = {t.id: t for t in AcademicTerm.query.filter(AcademicTerm.id.in_(term_ids)).all()}
    return [
        serialize_assignment(
            r,
            teacher_map=teacher_map,
            user_map=user_map,
            class_map=class_map,
            subj_map=subj_map,
            term_map=term_map,
        )
        for r in rows
    ]


def deactivate_assignment(assignment_id: int, actor_user_id: int) -> dict:
    asn = db.session.get(TeacherAssignment, assignment_id)
    if not asn:
        raise ApiError("Teacher assignment not found.", status_code=404, code="NOT_FOUND")
    if not asn.is_active:
        return serialize_assignment(asn)

    old_val = serialize_assignment(asn)
    asn.is_active = False
    record_audit_log(
        actor_user_id=actor_user_id,
        action="teacher.assignment_removed",
        entity_type="teacher_assignment",
        entity_id=asn.id,
        old_values=old_val,
        new_values={"isActive": False},
    )
    db.session.commit()
    return serialize_assignment(asn)


# ---------------------------------------------------------------------------
# Teacher-Scoped Assigned Views
# ---------------------------------------------------------------------------

def get_my_assignments() -> list[dict]:
    teacher = get_authenticated_teacher()
    rows = (
        TeacherAssignment.query.filter_by(teacher_id=teacher.id, is_active=True)
        .order_by(TeacherAssignment.id.desc())
        .all()
    )
    return [serialize_assignment(r) for r in rows]


def _get_class_attendance_stats(class_id: int, subject_id: int | None = None) -> dict[str, Any]:
    """Computes conducted session count, class average %, and per-student stats/history."""
    query = (
        db.session.query(AttendanceRecord, ClassSession, Subject)
        .join(ClassSession, ClassSession.id == AttendanceRecord.session_id)
        .join(TimetableEntry, TimetableEntry.id == ClassSession.timetable_entry_id)
        .join(Subject, Subject.id == TimetableEntry.subject_id)
        .filter(
            TimetableEntry.class_id == class_id,
            ClassSession.status.notin_(("not_conducted", "cancelled")),
        )
    )
    if subject_id is not None:
        query = query.filter(TimetableEntry.subject_id == subject_id)

    rows = query.order_by(ClassSession.session_date.desc(), ClassSession.starts_at.desc()).all()

    per_student: dict[int, dict[str, Any]] = {}
    session_ids: set[int] = set()
    total_present = 0
    total_marked = 0

    for rec, sess, subj in rows:
        session_ids.add(sess.id)
        entry = per_student.setdefault(
            rec.student_id,
            {
                "attended": 0,
                "absent": 0,
                "total": 0,
                "latestStatus": None,
                "history": [],
            },
        )
        status_norm = str(rec.status or "").lower()
        if entry["latestStatus"] is None:
            entry["latestStatus"] = status_norm or "not-marked"
        if status_norm in ("present", "late"):
            entry["attended"] += 1
            entry["total"] += 1
            total_present += 1
            total_marked += 1
        elif status_norm == "absent":
            entry["absent"] += 1
            entry["total"] += 1
            total_marked += 1

        entry["history"].append(
            {
                "date": sess.session_date.isoformat(),
                "subjectCode": subj.code,
                "subject": subj.name,
                "sessionState": sess.status,
                "status": status_norm or "not-marked",
            }
        )

    for info in per_student.values():
        tot = info["total"]
        info["overallPercentage"] = round((info["attended"] / tot) * 100, 1) if tot > 0 else 0.0

    conducted_sessions = len(session_ids)
    avg_attendance = round((total_present / total_marked) * 100, 1) if total_marked > 0 else 0.0
    return {
        "conductedSessions": conducted_sessions,
        "avgAttendance": avg_attendance,
        "perStudent": per_student,
    }


def get_my_assigned_classes() -> list[dict]:
    teacher = get_authenticated_teacher()
    assignments = (
        TeacherAssignment.query.filter_by(teacher_id=teacher.id, is_active=True)
        .order_by(TeacherAssignment.id.asc())
        .all()
    )
    if not assignments:
        return []

    c_ids = {a.class_id for a in assignments}
    s_ids = {a.subject_id for a in assignments}
    class_map = {c.id: c for c in AcademicClass.query.filter(AcademicClass.id.in_(c_ids)).all()}
    subj_map = {s.id: s for s in Subject.query.filter(Subject.id.in_(s_ids)).all()}

    by_class: dict[int, dict] = {}
    for asn in assignments:
        cls = class_map.get(asn.class_id)
        if not cls or not cls.is_active:
            continue
        subj = subj_map.get(asn.subject_id)
        if cls.id not in by_class:
            serialized = serialize_class(cls)
            stats = _get_class_attendance_stats(cls.id)
            serialized["totalStudents"] = serialized["studentCount"]
            serialized["conductedSessions"] = stats["conductedSessions"]
            serialized["avgAttendance"] = stats["avgAttendance"]
            serialized["subjects"] = []
            by_class[cls.id] = serialized
        if subj and subj.is_active:
            by_class[cls.id]["subjects"].append(
                {"id": subj.id, "code": subj.code, "name": subj.name}
            )
    return list(by_class.values())


def get_assigned_class_students(
    class_id: int,
    search_q: str | None = None,
    subject_id: int | None = None,
) -> dict:
    require_teacher_class_access(class_id)
    cls = db.session.get(AcademicClass, class_id)
    if not cls or not cls.is_active:
        raise ApiError("Class not found or inactive.", status_code=404, code="NOT_FOUND")

    query = (
        db.session.query(Student, StudentEnrollment)
        .join(StudentEnrollment, StudentEnrollment.student_id == Student.id)
        .join(User, User.id == Student.user_id)
        .filter(
            StudentEnrollment.class_id == class_id,
            StudentEnrollment.status == "active",
            User.__table__.c.is_active.is_(True),
        )
    )
    q_text = str(search_q or "").strip().lower()
    if q_text:
        like_pat = f"%{q_text}%"
        query = query.filter(
            or_(
                func.lower(User.full_name).like(like_pat),
                func.lower(Student.institutional_id).like(like_pat),
                func.lower(func.coalesce(Student.roll_number, "")).like(like_pat),
            )
        )

    rows = query.order_by(Student.roll_number.asc()).all()
    stats = _get_class_attendance_stats(class_id, subject_id=subject_id)
    per_student = stats["perStudent"]
    items = []
    for stu, enr in rows:
        item = serialize_student(stu, enr)
        st_stats = per_student.get(stu.id)
        item["attendedClasses"] = st_stats["attended"] if st_stats else 0
        item["absentClasses"] = st_stats["absent"] if st_stats else 0
        item["conductedClasses"] = st_stats["total"] if st_stats else 0
        item["overallPercentage"] = st_stats["overallPercentage"] if st_stats else 0.0
        item["status"] = (st_stats["latestStatus"] if st_stats else None) or "not-marked"
        items.append(item)

    class_info = serialize_class(cls, student_count=len(rows))
    class_info["conductedSessions"] = stats["conductedSessions"]
    class_info["avgAttendance"] = stats["avgAttendance"]
    return {
        "classInfo": class_info,
        "items": items,
    }


def get_assigned_class_student_detail(
    class_id: int,
    student_id: int,
    subject_id: int | None = None,
) -> dict:
    require_teacher_class_access(class_id)
    cls = db.session.get(AcademicClass, class_id)
    if not cls or not cls.is_active:
        raise ApiError("Class not found or inactive.", status_code=404, code="NOT_FOUND")

    enrollment = StudentEnrollment.query.filter_by(
        student_id=student_id, class_id=class_id, status="active"
    ).first()
    if not enrollment:
        raise ApiError(
            "Student is not actively enrolled in this assigned class.",
            status_code=404,
            code="NOT_FOUND",
        )
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")

    class_info = serialize_class(cls)
    stats = _get_class_attendance_stats(class_id, subject_id=subject_id)
    st_stats = stats["perStudent"].get(student.id)
    st_payload = serialize_student(student, enrollment)
    st_payload["programme"] = st_payload.get("program") or class_info.get("programme")
    st_payload["semesterLabel"] = st_payload.get("semester") or class_info.get("semesterLabel")
    st_payload["attendedClasses"] = st_stats["attended"] if st_stats else 0
    st_payload["absentClasses"] = st_stats["absent"] if st_stats else 0
    st_payload["conductedClasses"] = st_stats["total"] if st_stats else 0
    st_payload["overallPercentage"] = st_stats["overallPercentage"] if st_stats else 0.0
    st_payload["status"] = (st_stats["latestStatus"] if st_stats else None) or "not-marked"

    return {
        "classInfo": class_info,
        "student": st_payload,
        "attendanceHistory": st_stats["history"] if st_stats else [],
    }


def get_my_timetable() -> list[dict]:
    teacher = get_authenticated_teacher()
    rows = (
        db.session.query(TimetableEntry)
        .join(
            TeacherAssignment,
            (TeacherAssignment.teacher_id == TimetableEntry.teacher_id)
            & (TeacherAssignment.class_id == TimetableEntry.class_id)
            & (TeacherAssignment.subject_id == TimetableEntry.subject_id)
            & (TeacherAssignment.term_id == TimetableEntry.term_id)
            & (TeacherAssignment.is_active.is_(True)),
        )
        .filter(TimetableEntry.teacher_id == teacher.id, TimetableEntry.is_active.is_(True))
        .order_by(TimetableEntry.day_of_week.asc(), TimetableEntry.starts_at.asc())
        .all()
    )
    if not rows:
        return []
    c_ids = {e.class_id for e in rows}
    s_ids = {e.subject_id for e in rows}
    class_map = {c.id: c for c in AcademicClass.query.filter(AcademicClass.id.in_(c_ids)).all()}
    subj_map = {s.id: s for s in Subject.query.filter(Subject.id.in_(s_ids)).all()}
    items = []
    for entry in rows:
        cls = class_map.get(entry.class_id)
        subj = subj_map.get(entry.subject_id)
        items.append(
            {
                "id": entry.id,
                "dayOfWeek": entry.day_of_week,
                "startsAt": entry.starts_at.strftime("%H:%M"),
                "endsAt": entry.ends_at.strftime("%H:%M"),
                "room": entry.room,
                "classId": entry.class_id,
                "className": cls.name if cls else None,
                "section": cls.section if cls else None,
                "subjectId": entry.subject_id,
                "subjectCode": subj.code if subj else None,
                "subjectName": subj.name if subj else None,
            }
        )
    return items
