"""Academic structure management services (departments, programs, terms, classes, subjects)."""

from datetime import date
import re
from sqlalchemy import func, or_

from app.errors import ApiError
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Program, Subject
from app.models.enrollment import StudentEnrollment
from app.models.profiles import Student
from app.models.security import StudentQRIdentifier
from app.models.user import User
from app.security.audit import record_audit_log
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


def _parse_int(value, field_name: str) -> int | None:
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


def serialize_department(
    dept: Department,
    prog_map: dict[int, Program] | None = None,
    prog_by_dept: dict[int, Program] | None = None,
) -> dict:
    if prog_map is not None:
        prog = prog_map.get(dept.program_id) if dept.program_id else None
        if prog is None and prog_by_dept is not None:
            prog = prog_by_dept.get(dept.id)
    else:
        prog = db.session.get(Program, dept.program_id) if dept.program_id else None
        if prog is None:
            prog = Program.query.filter_by(department_id=dept.id).order_by(Program.id.asc()).first()
    return {
        "id": dept.id,
        "name": dept.name,
        "code": dept.code,
        "programId": prog.id if prog else None,
        "programName": prog.name if prog else None,
        "status": "Active" if dept.is_active else "Inactive",
        "isActive": dept.is_active,
    }


def serialize_program(prog: Program, dept_map: dict[int, Department] | None = None) -> dict:
    if dept_map is not None:
        dept = dept_map.get(prog.department_id) if prog.department_id else None
    else:
        dept = db.session.get(Department, prog.department_id) if prog.department_id else None
    return {
        "id": prog.id,
        "departmentId": prog.department_id,
        "departmentName": dept.name if dept else None,
        "name": prog.name,
        "code": prog.code,
        "status": "Active" if prog.is_active else "Inactive",
        "isActive": prog.is_active,
    }


def serialize_term(
    term: AcademicTerm,
    prog_map: dict[int, Program] | None = None,
    dept_map: dict[int, Department] | None = None,
) -> dict:
    if prog_map is not None:
        prog = prog_map.get(term.program_id) if term.program_id else None
    else:
        prog = db.session.get(Program, term.program_id) if term.program_id else None
    if dept_map is not None:
        dept = dept_map.get(term.department_id) if term.department_id else None
    else:
        dept = db.session.get(Department, term.department_id) if term.department_id else None
    return {
        "id": term.id,
        "programId": term.program_id,
        "programName": prog.name if prog else None,
        "departmentId": term.department_id,
        "departmentName": dept.name if dept else None,
        "code": f"SEM-{term.semester_number}" if term.semester_number else f"TERM-{term.id}",
        "name": term.name,
        "academicYear": term.academic_year,
        "semesterNumber": term.semester_number,
        "startsOn": term.starts_on.isoformat(),
        "endsOn": term.ends_on.isoformat(),
        "status": "Active" if term.is_active else "Inactive",
        "isActive": term.is_active,
    }


def serialize_class(
    cls: AcademicClass,
    student_count: int | None = None,
    dept_map: dict[int, Department] | None = None,
    prog_map: dict[int, Program] | None = None,
    term_map: dict[int, AcademicTerm] | None = None,
) -> dict:
    dept = (dept_map.get(cls.department_id) if dept_map is not None else db.session.get(Department, cls.department_id)) if cls.department_id else None
    prog = (prog_map.get(cls.program_id) if prog_map is not None else db.session.get(Program, cls.program_id)) if cls.program_id else None
    term = term_map.get(cls.term_id) if term_map is not None else db.session.get(AcademicTerm, cls.term_id)
    if student_count is None:
        student_count = (
            db.session.query(StudentEnrollment.id)
            .join(Student, Student.id == StudentEnrollment.student_id)
            .join(User, User.id == Student.user_id)
            .filter(
                StudentEnrollment.class_id == cls.id,
                StudentEnrollment.status == "active",
                User.__table__.c.is_active.is_(True),
            )
            .count()
        )
    return {
        "id": cls.id,
        "name": cls.name,
        "batch": cls.batch_label or cls.name,
        "batchLabel": cls.batch_label,
        "section": cls.section,
        "departmentId": cls.department_id,
        "department": dept.name if dept else None,
        "programId": cls.program_id,
        "programme": prog.name if prog else None,
        "termId": cls.term_id,
        "semesterLabel": term.name if term else None,
        "academicYear": term.academic_year if term else None,
        "capacity": cls.capacity,
        "studentCount": student_count,
        "status": "Active" if cls.is_active else "Inactive",
        "isActive": cls.is_active,
    }


def serialize_subject(
    subj: Subject,
    prog_map: dict[int, Program] | None = None,
    term_map: dict[int, AcademicTerm] | None = None,
    dept_map: dict[int, Department] | None = None,
) -> dict:
    prog = (prog_map.get(subj.program_id) if prog_map is not None else db.session.get(Program, subj.program_id)) if subj.program_id else None
    term = term_map.get(subj.term_id) if term_map is not None else db.session.get(AcademicTerm, subj.term_id)
    dept = (dept_map.get(term.department_id) if dept_map is not None else db.session.get(Department, term.department_id)) if term and term.department_id else None
    if not prog and term and term.program_id:
        prog = prog_map.get(term.program_id) if prog_map is not None else db.session.get(Program, term.program_id)
    return {
        "id": subj.id,
        "code": subj.code,
        "name": subj.name,
        "programId": subj.program_id or (term.program_id if term else None),
        "programName": prog.name if prog else None,
        "departmentId": term.department_id if term else None,
        "departmentName": dept.name if dept else None,
        "termId": subj.term_id,
        "semester": subj.term_id,
        "semesterLabel": term.name if term else None,
        "credits": subj.credits,
        "status": "Active" if subj.is_active else "Inactive",
        "isActive": subj.is_active,
    }


# ---------------------------------------------------------------------------
# Departments
# ---------------------------------------------------------------------------

def list_departments() -> list[dict]:
    rows = Department.query.order_by(Department.name.asc()).all()
    progs = Program.query.order_by(Program.id.asc()).all()
    prog_map = {p.id: p for p in progs}
    prog_by_dept: dict[int, Program] = {}
    for p in progs:
        if p.department_id and p.department_id not in prog_by_dept:
            prog_by_dept[p.department_id] = p
    return [serialize_department(r, prog_map=prog_map, prog_by_dept=prog_by_dept) for r in rows]


def save_department(dept_id: int | None, payload: dict, actor_user_id: int) -> dict:
    name = str(payload.get("name") or "").strip()
    code = str(payload.get("code") or "").strip().upper() or None
    program_id = _parse_int(payload.get("programId"), "programId")
    if not name:
        raise ApiError("Department name is required.", status_code=422, code="VALIDATION_ERROR", field_errors={"name": "Department name is required."})

    prog = None
    if program_id is not None:
        prog = db.session.get(Program, program_id)
        if not prog:
            raise ApiError("Course / program not found.", status_code=404, code="NOT_FOUND")

    dup_filters = [func.lower(Department.name) == name.lower()]
    if code:
        dup_filters.append(func.lower(Department.code) == code.lower())
    dup_q = Department.query.filter(or_(*dup_filters))
    if dept_id is not None:
        dup_q = dup_q.filter(Department.id != dept_id)
    if dup_q.first():
        raise ApiError("Department name or code already exists.", status_code=409, code="DUPLICATE_DEPARTMENT")

    if "status" in payload:
        is_active = str(payload["status"]).strip().lower() == "active"
    else:
        is_active = bool(payload.get("isActive", True))

    if dept_id is not None:
        dept = db.session.get(Department, dept_id)
        if not dept:
            raise ApiError("Department not found.", status_code=404, code="NOT_FOUND")
        old_snap = serialize_department(dept)
        dept.name = name
        dept.code = code
        if program_id is not None:
            dept.program_id = program_id
        if "isActive" in payload or "status" in payload:
            dept.is_active = is_active
        action = "department.updated"
    else:
        old_snap = None
        dept = Department(
            name=name,
            code=code,
            program_id=program_id,
            is_active=is_active,
        )
        db.session.add(dept)
        db.session.flush()
        action = "department.created"

    if prog is not None and prog.department_id is None:
        prog.department_id = dept.id

    record_audit_log(
        actor_user_id=actor_user_id,
        action=action,
        entity_type="department",
        entity_id=dept.id,
        old_values=old_snap,
        new_values=serialize_department(dept),
    )
    db.session.commit()
    return serialize_department(dept)


def set_department_status(dept_id: int, is_active: bool, actor_user_id: int) -> dict:
    dept = db.session.get(Department, dept_id)
    if not dept:
        raise ApiError("Department not found.", status_code=404, code="NOT_FOUND")
    old_val = {"isActive": dept.is_active}
    dept.is_active = is_active
    record_audit_log(
        actor_user_id=actor_user_id,
        action="department.status_changed",
        entity_type="department",
        entity_id=dept.id,
        old_values=old_val,
        new_values={"isActive": is_active},
    )
    db.session.commit()
    return serialize_department(dept)


# ---------------------------------------------------------------------------
# Programs
# ---------------------------------------------------------------------------

def list_programs() -> list[dict]:
    rows = Program.query.order_by(Program.name.asc()).all()
    dept_map = {d.id: d for d in Department.query.all()}
    return [serialize_program(r, dept_map=dept_map) for r in rows]


def save_program(prog_id: int | None, payload: dict, actor_user_id: int) -> dict:
    name = str(payload.get("name") or "").strip()
    code = str(payload.get("code") or "").strip().upper()
    dept_id = _parse_int(payload.get("departmentId"), "departmentId")
    field_errors = {}
    if not name:
        field_errors["name"] = "Program name is required."
    if not code:
        field_errors["code"] = "Program code is required."
    if field_errors:
        raise ApiError("Validation failed.", status_code=422, code="VALIDATION_ERROR", field_errors=field_errors)

    if dept_id is not None and not db.session.get(Department, dept_id):
        raise ApiError("Department not found.", status_code=404, code="NOT_FOUND")

    dup_q = Program.query.filter(func.lower(Program.code) == code.lower())
    if prog_id is not None:
        dup_q = dup_q.filter(Program.id != prog_id)
    if dup_q.first():
        raise ApiError("Program code already exists.", status_code=409, code="DUPLICATE_PROGRAM")

    if "status" in payload:
        is_active = str(payload["status"]).strip().lower() == "active"
    else:
        is_active = bool(payload.get("isActive", True))

    if prog_id is not None:
        prog = db.session.get(Program, prog_id)
        if not prog:
            raise ApiError("Program not found.", status_code=404, code="NOT_FOUND")
        old_snap = serialize_program(prog)
        prog.name = name
        prog.code = code
        prog.department_id = dept_id
        if "isActive" in payload or "status" in payload:
            prog.is_active = is_active
        action = "program.updated"
    else:
        old_snap = None
        prog = Program(
            name=name,
            code=code,
            department_id=dept_id,
            is_active=is_active,
        )
        db.session.add(prog)
        db.session.flush()
        action = "program.created"

    record_audit_log(
        actor_user_id=actor_user_id,
        action=action,
        entity_type="program",
        entity_id=prog.id,
        old_values=old_snap,
        new_values=serialize_program(prog),
    )
    db.session.commit()
    return serialize_program(prog)


def set_program_status(prog_id: int, is_active: bool, actor_user_id: int) -> dict:
    prog = db.session.get(Program, prog_id)
    if not prog:
        raise ApiError("Program not found.", status_code=404, code="NOT_FOUND")
    old_val = {"isActive": prog.is_active}
    prog.is_active = is_active
    record_audit_log(
        actor_user_id=actor_user_id,
        action="program.status_changed",
        entity_type="program",
        entity_id=prog.id,
        old_values=old_val,
        new_values={"isActive": is_active},
    )
    db.session.commit()
    return serialize_program(prog)


# ---------------------------------------------------------------------------
# Academic Terms / Semesters
# ---------------------------------------------------------------------------

def list_terms() -> list[dict]:
    rows = AcademicTerm.query.order_by(AcademicTerm.academic_year.desc(), AcademicTerm.semester_number.asc()).all()
    prog_map = {p.id: p for p in Program.query.all()}
    dept_map = {d.id: d for d in Department.query.all()}
    return [serialize_term(r, prog_map=prog_map, dept_map=dept_map) for r in rows]


def _default_term_dates(academic_year: str) -> tuple[date, date]:
    match = re.match(r"^\s*(\d{4})", academic_year)
    start_year = int(match.group(1)) if match else date.today().year
    return date(start_year, 7, 1), date(start_year + 1, 6, 30)


def save_term(term_id: int | None, payload: dict, actor_user_id: int) -> dict:
    program_id = _parse_int(payload.get("programId"), "programId")
    department_id = _parse_int(payload.get("departmentId"), "departmentId")
    academic_year = str(payload.get("academicYear") or "").strip()
    sem_num = _parse_int(payload.get("semesterNumber"), "semesterNumber")
    if sem_num is None and payload.get("code"):
        m = re.search(r"(\d+)", str(payload["code"]))
        if m:
            sem_num = int(m.group(1))
    name = str(payload.get("name") or (f"Semester {sem_num}" if sem_num else "")).strip()

    field_errors = {}
    if not name:
        field_errors["name"] = "Semester/term name is required."
    if not academic_year:
        field_errors["academicYear"] = "Academic year is required."
    if field_errors:
        raise ApiError("Validation failed.", status_code=422, code="VALIDATION_ERROR", field_errors=field_errors)

    if program_id is not None and not db.session.get(Program, program_id):
        raise ApiError("Course / program not found.", status_code=404, code="NOT_FOUND")
    if department_id is not None and not db.session.get(Department, department_id):
        raise ApiError("Department not found.", status_code=404, code="NOT_FOUND")

    starts_on = _parse_date(payload.get("startsOn"), "startsOn")
    ends_on = _parse_date(payload.get("endsOn"), "endsOn")
    if not starts_on or not ends_on:
        def_start, def_end = _default_term_dates(academic_year)
        starts_on = starts_on or def_start
        ends_on = ends_on or def_end

    if ends_on < starts_on:
        raise ApiError(
            "Term end date must be on or after start date.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"endsOn": "End date must be on or after start date."},
        )

    dup_q = AcademicTerm.query.filter(
        func.lower(AcademicTerm.name) == name.lower(),
        func.lower(AcademicTerm.academic_year) == academic_year.lower(),
        AcademicTerm.program_id == program_id if program_id is not None else AcademicTerm.program_id.is_(None),
        AcademicTerm.department_id == department_id if department_id is not None else AcademicTerm.department_id.is_(None),
    )
    if term_id is not None:
        dup_q = dup_q.filter(AcademicTerm.id != term_id)
    if dup_q.first():
        raise ApiError("Academic term already exists for this academic year.", status_code=409, code="DUPLICATE_TERM")

    if "status" in payload:
        is_active = str(payload["status"]).strip().lower() == "active"
    else:
        is_active = bool(payload.get("isActive", True))

    if term_id is not None:
        term = db.session.get(AcademicTerm, term_id)
        if not term:
            raise ApiError("Academic term not found.", status_code=404, code="NOT_FOUND")
        old_snap = serialize_term(term)
        term.program_id = program_id
        term.department_id = department_id
        term.name = name
        term.academic_year = academic_year
        term.semester_number = sem_num
        term.starts_on = starts_on
        term.ends_on = ends_on
        term.is_active = is_active
        action = "term.updated"
    else:
        old_snap = None
        term = AcademicTerm(
            program_id=program_id,
            department_id=department_id,
            name=name,
            academic_year=academic_year,
            semester_number=sem_num,
            starts_on=starts_on,
            ends_on=ends_on,
            is_active=is_active,
        )
        db.session.add(term)
        db.session.flush()
        action = "term.created"

    record_audit_log(
        actor_user_id=actor_user_id,
        action=action,
        entity_type="academic_term",
        entity_id=term.id,
        old_values=old_snap,
        new_values=serialize_term(term),
    )
    db.session.commit()
    return serialize_term(term)


def generate_terms(payload: dict, actor_user_id: int) -> list[dict]:
    count = _parse_int(payload.get("semesterCount"), "semesterCount")
    if count is None or count < 1 or count > 12:
        raise ApiError("Number of semesters must be between 1 and 12.", status_code=422, code="VALIDATION_ERROR")

    program_id = _parse_int(payload.get("programId"), "programId")
    department_id = _parse_int(payload.get("departmentId"), "departmentId")
    academic_year = str(payload.get("academicYear") or "").strip()
    if not academic_year:
        raise ApiError("Academic year is required.", status_code=422, code="VALIDATION_ERROR", field_errors={"academicYear": "Academic year is required."})

    if program_id is not None and not db.session.get(Program, program_id):
        raise ApiError("Course / program not found.", status_code=404, code="NOT_FOUND")
    if department_id is not None and not db.session.get(Department, department_id):
        raise ApiError("Department not found.", status_code=404, code="NOT_FOUND")

    starts_on, ends_on = _default_term_dates(academic_year)
    is_active = str(payload.get("status", "Active")).strip().lower() == "active"
    created = []
    for num in range(1, count + 1):
        name = f"Semester {num}"
        exists = AcademicTerm.query.filter(
            func.lower(AcademicTerm.name) == name.lower(),
            func.lower(AcademicTerm.academic_year) == academic_year.lower(),
            AcademicTerm.program_id == program_id if program_id is not None else AcademicTerm.program_id.is_(None),
            AcademicTerm.department_id == department_id if department_id is not None else AcademicTerm.department_id.is_(None),
        ).first()
        if exists:
            continue
        term = AcademicTerm(
            program_id=program_id,
            department_id=department_id,
            name=name,
            academic_year=academic_year,
            semester_number=num,
            starts_on=starts_on,
            ends_on=ends_on,
            is_active=is_active,
        )
        db.session.add(term)
        db.session.flush()
        created.append(serialize_term(term))

    if not created:
        raise ApiError("All requested semesters already exist for this course, department, and year.", status_code=409, code="DUPLICATE_TERM")

    record_audit_log(
        actor_user_id=actor_user_id,
        action="term.bulk_created",
        entity_type="academic_term",
        new_values={"programId": program_id, "departmentId": department_id, "count": len(created), "academicYear": academic_year},
    )
    db.session.commit()
    return created


def set_term_status(term_id: int, is_active: bool, actor_user_id: int) -> dict:
    term = db.session.get(AcademicTerm, term_id)
    if not term:
        raise ApiError("Academic term not found.", status_code=404, code="NOT_FOUND")
    old_val = {"isActive": term.is_active}
    term.is_active = is_active
    record_audit_log(
        actor_user_id=actor_user_id,
        action="term.status_changed",
        entity_type="academic_term",
        entity_id=term.id,
        old_values=old_val,
        new_values={"isActive": is_active},
    )
    db.session.commit()
    return serialize_term(term)


# ---------------------------------------------------------------------------
# Classes & Batches
# ---------------------------------------------------------------------------

def list_classes() -> list[dict]:
    rows = AcademicClass.query.order_by(AcademicClass.name.asc()).all()
    dept_map = {d.id: d for d in Department.query.all()}
    prog_map = {p.id: p for p in Program.query.all()}
    term_map = {t.id: t for t in AcademicTerm.query.all()}
    counts = dict(
        db.session.query(StudentEnrollment.class_id, func.count(StudentEnrollment.id))
        .join(Student, Student.id == StudentEnrollment.student_id)
        .join(User, User.id == Student.user_id)
        .filter(StudentEnrollment.status == "active", User.__table__.c.is_active.is_(True))
        .group_by(StudentEnrollment.class_id)
        .all()
    )
    return [
        serialize_class(c, student_count=counts.get(c.id, 0), dept_map=dept_map, prog_map=prog_map, term_map=term_map)
        for c in rows
    ]


def save_class(class_id: int | None, payload: dict, actor_user_id: int) -> dict:
    name = str(payload.get("name") or payload.get("batch") or "").strip()
    batch_label = str(payload.get("batch") or payload.get("batchLabel") or name).strip() or None
    section = str(payload.get("section") or "A").strip()
    term_id = _parse_int(payload.get("termId") or payload.get("semesterId"), "termId")
    dept_id = _parse_int(payload.get("departmentId"), "departmentId")
    prog_id = _parse_int(payload.get("programId"), "programId")
    capacity = _parse_int(payload.get("capacity"), "capacity")

    field_errors = {}
    if not name:
        field_errors["name"] = "Class/batch name is required."
    if term_id is None:
        field_errors["termId"] = "Academic term/semester is required."
    if capacity is not None and (capacity < 1 or capacity > 500):
        field_errors["capacity"] = "Capacity must be between 1 and 500."
    if field_errors:
        raise ApiError("Validation failed.", status_code=422, code="VALIDATION_ERROR", field_errors=field_errors)

    if not db.session.get(AcademicTerm, term_id):
        raise ApiError("Academic term not found.", status_code=404, code="NOT_FOUND")
    if dept_id is not None and not db.session.get(Department, dept_id):
        raise ApiError("Department not found.", status_code=404, code="NOT_FOUND")
    if prog_id is not None:
        prog = db.session.get(Program, prog_id)
        if not prog:
            raise ApiError("Program not found.", status_code=404, code="NOT_FOUND")
        if dept_id is None:
            dept_id = prog.department_id

    dup_q = AcademicClass.query.filter(
        AcademicClass.term_id == term_id,
        func.lower(AcademicClass.name) == name.lower(),
        func.lower(func.coalesce(AcademicClass.section, "")) == section.lower(),
    )
    if class_id is not None:
        dup_q = dup_q.filter(AcademicClass.id != class_id)
    if dup_q.first():
        raise ApiError(
            "Class with this name and section already exists in the selected term.",
            status_code=409,
            code="DUPLICATE_CLASS",
        )

    if class_id is not None:
        cls = db.session.get(AcademicClass, class_id)
        if not cls:
            raise ApiError("Class not found.", status_code=404, code="NOT_FOUND")
        old_snap = serialize_class(cls)
        cls.name = name
        cls.batch_label = batch_label
        cls.section = section
        cls.term_id = term_id
        cls.department_id = dept_id
        cls.program_id = prog_id
        cls.capacity = capacity
        if "isActive" in payload:
            cls.is_active = bool(payload["isActive"])
        action = "class.updated"
    else:
        old_snap = None
        cls = AcademicClass(
            name=name,
            batch_label=batch_label,
            section=section,
            term_id=term_id,
            department_id=dept_id,
            program_id=prog_id,
            capacity=capacity,
            is_active=bool(payload.get("isActive", True)),
        )
        db.session.add(cls)
        db.session.flush()
        action = "class.created"

    record_audit_log(
        actor_user_id=actor_user_id,
        action=action,
        entity_type="academic_class",
        entity_id=cls.id,
        old_values=old_snap,
        new_values=serialize_class(cls),
    )
    db.session.commit()
    return serialize_class(cls)


def set_class_status(class_id: int, is_active: bool, actor_user_id: int) -> dict:
    cls = db.session.get(AcademicClass, class_id)
    if not cls:
        raise ApiError("Class not found.", status_code=404, code="NOT_FOUND")
    old_val = {"isActive": cls.is_active}
    cls.is_active = is_active
    record_audit_log(
        actor_user_id=actor_user_id,
        action="class.status_changed",
        entity_type="academic_class",
        entity_id=cls.id,
        old_values=old_val,
        new_values={"isActive": is_active},
    )
    db.session.commit()
    return serialize_class(cls)


def get_class_students_for_admin(class_id: int) -> dict:
    cls = db.session.get(AcademicClass, class_id)
    if not cls:
        raise ApiError("Class not found.", status_code=404, code="NOT_FOUND")
    rows = (
        db.session.query(Student, StudentEnrollment)
        .join(StudentEnrollment, StudentEnrollment.student_id == Student.id)
        .join(User, User.id == Student.user_id)
        .filter(StudentEnrollment.class_id == class_id, StudentEnrollment.status == "active")
        .order_by(Student.roll_number.asc())
        .all()
    )
    class_map = {cls.id: cls}
    dept_map = {cls.department_id: db.session.get(Department, cls.department_id)} if cls.department_id else {}
    prog_map = {cls.program_id: db.session.get(Program, cls.program_id)} if cls.program_id else {}
    term_map = {cls.term_id: db.session.get(AcademicTerm, cls.term_id)} if cls.term_id else {}
    stu_ids = [stu.id for stu, _ in rows]
    user_ids = [stu.user_id for stu, _ in rows]
    user_map = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}
    qr_map: dict[int, StudentQRIdentifier] = {}
    if stu_ids:
        for qr in (
            StudentQRIdentifier.query.filter(StudentQRIdentifier.student_id.in_(stu_ids))
            .order_by(StudentQRIdentifier.id.desc())
            .all()
        ):
            if qr.student_id not in qr_map:
                qr_map[qr.student_id] = qr

    return {
        "classInfo": serialize_class(
            cls,
            student_count=len(rows),
            dept_map=dept_map,
            prog_map=prog_map,
            term_map=term_map,
        ),
        "items": [
            serialize_student(
                stu,
                enr,
                user_map=user_map,
                class_map=class_map,
                dept_map=dept_map,
                prog_map=prog_map,
                term_map=term_map,
                qr_map=qr_map,
            )
            for stu, enr in rows
        ],
    }


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------

def list_subjects() -> list[dict]:
    rows = Subject.query.order_by(Subject.code.asc()).all()
    prog_map = {p.id: p for p in Program.query.all()}
    term_map = {t.id: t for t in AcademicTerm.query.all()}
    dept_map = {d.id: d for d in Department.query.all()}
    return [serialize_subject(r, prog_map=prog_map, term_map=term_map, dept_map=dept_map) for r in rows]


def get_academic_catalog() -> dict:
    """Fetches all academic catalog entities in bulk to avoid N+1 remote DB round-trips."""
    dept_rows = Department.query.order_by(Department.name.asc()).all()
    prog_rows = Program.query.order_by(Program.name.asc()).all()
    term_rows = AcademicTerm.query.order_by(AcademicTerm.academic_year.desc(), AcademicTerm.semester_number.asc()).all()
    subj_rows = Subject.query.order_by(Subject.code.asc()).all()
    class_rows = AcademicClass.query.order_by(AcademicClass.name.asc()).all()
    counts = dict(
        db.session.query(StudentEnrollment.class_id, func.count(StudentEnrollment.id))
        .join(Student, Student.id == StudentEnrollment.student_id)
        .join(User, User.id == Student.user_id)
        .filter(StudentEnrollment.status == "active", User.__table__.c.is_active.is_(True))
        .group_by(StudentEnrollment.class_id)
        .all()
    )

    dept_map = {d.id: d for d in dept_rows}
    prog_map = {p.id: p for p in prog_rows}
    term_map = {t.id: t for t in term_rows}
    prog_by_dept: dict[int, Program] = {}
    for p in sorted(prog_rows, key=lambda x: x.id):
        if p.department_id and p.department_id not in prog_by_dept:
            prog_by_dept[p.department_id] = p

    return {
        "departments": [serialize_department(d, prog_map=prog_map, prog_by_dept=prog_by_dept) for d in dept_rows],
        "programs": [serialize_program(p, dept_map=dept_map) for p in prog_rows],
        "subjects": [serialize_subject(s, prog_map=prog_map, term_map=term_map, dept_map=dept_map) for s in subj_rows],
        "semesters": [serialize_term(t, prog_map=prog_map, dept_map=dept_map) for t in term_rows],
        "classes": [
            serialize_class(c, student_count=counts.get(c.id, 0), dept_map=dept_map, prog_map=prog_map, term_map=term_map)
            for c in class_rows
        ],
    }


def save_subject(subject_id: int | None, payload: dict, actor_user_id: int) -> dict:
    code = str(payload.get("code") or "").strip().upper()
    name = str(payload.get("name") or "").strip()
    term_id = _parse_int(payload.get("termId") or payload.get("semesterId") or payload.get("semester"), "termId")
    prog_id = _parse_int(payload.get("programId"), "programId")
    credits = _parse_int(payload.get("credits"), "credits")

    field_errors = {}
    if not code:
        field_errors["code"] = "Subject code is required."
    if not name:
        field_errors["name"] = "Subject name is required."
    if term_id is None:
        field_errors["termId"] = "Academic term/semester is required."
    if credits is not None and (credits < 1 or credits > 15):
        field_errors["credits"] = "Credits must be between 1 and 15."
    if field_errors:
        raise ApiError("Validation failed.", status_code=422, code="VALIDATION_ERROR", field_errors=field_errors)

    if not db.session.get(AcademicTerm, term_id):
        raise ApiError("Academic term not found.", status_code=404, code="NOT_FOUND")
    if prog_id is not None and not db.session.get(Program, prog_id):
        raise ApiError("Program not found.", status_code=404, code="NOT_FOUND")

    dup_q = Subject.query.filter(
        Subject.term_id == term_id,
        func.lower(Subject.code) == code.lower(),
    )
    if subject_id is not None:
        dup_q = dup_q.filter(Subject.id != subject_id)
    if dup_q.first():
        raise ApiError("Subject code already exists in this term.", status_code=409, code="DUPLICATE_SUBJECT")

    if subject_id is not None:
        subj = db.session.get(Subject, subject_id)
        if not subj:
            raise ApiError("Subject not found.", status_code=404, code="NOT_FOUND")
        old_snap = serialize_subject(subj)
        subj.code = code
        subj.name = name
        subj.term_id = term_id
        subj.program_id = prog_id
        subj.credits = credits
        if "isActive" in payload:
            subj.is_active = bool(payload["isActive"])
        action = "subject.updated"
    else:
        old_snap = None
        subj = Subject(
            code=code,
            name=name,
            term_id=term_id,
            program_id=prog_id,
            credits=credits,
            is_active=bool(payload.get("isActive", True)),
        )
        db.session.add(subj)
        db.session.flush()
        action = "subject.created"

    record_audit_log(
        actor_user_id=actor_user_id,
        action=action,
        entity_type="subject",
        entity_id=subj.id,
        old_values=old_snap,
        new_values=serialize_subject(subj),
    )
    db.session.commit()
    return serialize_subject(subj)


def set_subject_status(subject_id: int, is_active: bool, actor_user_id: int) -> dict:
    subj = db.session.get(Subject, subject_id)
    if not subj:
        raise ApiError("Subject not found.", status_code=404, code="NOT_FOUND")
    old_val = {"isActive": subj.is_active}
    subj.is_active = is_active
    record_audit_log(
        actor_user_id=actor_user_id,
        action="subject.status_changed",
        entity_type="subject",
        entity_id=subj.id,
        old_values=old_val,
        new_values={"isActive": is_active},
    )
    db.session.commit()
    return serialize_subject(subj)
