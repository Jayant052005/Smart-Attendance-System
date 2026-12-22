"""Student registration, automatic academic classification, editing, deactivation, and transfer."""

from collections.abc import Mapping
from datetime import date
from typing import Any
from sqlalchemy import func, or_

from app.errors import ApiError
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Program
from app.models.enrollment import StudentEnrollment
from app.models.profiles import Student
from app.models.security import StudentQRIdentifier
from app.models.user import User
from app.qr.services import issue_student_qr
from app.security.audit import record_audit_log


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value).strip())
    except ValueError as exc:
        raise ApiError(
            "Invalid date format. Expected YYYY-MM-DD.",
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
            f"Invalid integer value for {field_name}.",
            status_code=422,
            code="VALIDATION_ERROR",
        ) from exc


def resolve_academic_class(payload: dict) -> AcademicClass:
    """
    Resolves an AcademicClass regardless of input order, using explicit classId
    or academic classification fields (department, program, semester/term, section).
    """
    class_id = payload.get("classId") or payload.get("targetClassId")
    if class_id is not None and str(class_id).strip().isdigit():
        cls = db.session.get(AcademicClass, int(class_id))
        if not cls or not cls.is_active:
            raise ApiError("Target class not found or inactive.", status_code=404, code="NOT_FOUND")
        return cls

    dept_id = _parse_int(payload.get("departmentId"), "departmentId")
    dept_code = str(payload.get("departmentCode") or payload.get("department") or "").strip()
    prog_id = _parse_int(payload.get("programId"), "programId")
    prog_code = str(payload.get("programCode") or payload.get("program") or "").strip()
    term_id = _parse_int(payload.get("termId"), "termId")
    semester = payload.get("semester") or payload.get("semesterNumber")
    academic_year = str(payload.get("academicYear") or payload.get("academicSession") or "").strip()
    raw_section = str(payload.get("section") or "A").strip()
    section = raw_section[8:].strip() if raw_section.lower().startswith("section ") else raw_section
    section = section or "A"

    dept = None
    if dept_id:
        dept = db.session.get(Department, dept_id)
    elif dept_code:
        dept = Department.query.filter(
            or_(
                func.lower(Department.code) == dept_code.lower(),
                func.lower(Department.name) == dept_code.lower(),
            )
        ).first()

    prog = None
    if prog_id:
        prog = db.session.get(Program, prog_id)
    elif prog_code:
        prog_q = Program.query.filter(
            or_(
                func.lower(Program.code) == prog_code.lower(),
                func.lower(Program.name) == prog_code.lower(),
            )
        )
        if dept:
            prog = prog_q.filter(
                or_(Program.id == dept.program_id, Program.department_id == dept.id)
            ).first()
            if not prog:
                prog = prog_q.filter(Program.department_id.is_(None)).first()
        else:
            prog = prog_q.first()

    term = None
    if term_id:
        term = db.session.get(AcademicTerm, term_id)
    elif semester is not None and str(semester).strip() != "":
        sem_raw = str(semester).strip()
        if sem_raw.isdigit():
            sem_num = int(sem_raw)
            term = AcademicTerm.query.filter(
                AcademicTerm.id == sem_num,
                AcademicTerm.is_active.is_(True),
            ).first()
            if not term:
                term_q = AcademicTerm.query.filter(AcademicTerm.semester_number == sem_num)
                if academic_year:
                    term_q = term_q.filter(AcademicTerm.academic_year == academic_year)
                term = term_q.filter(AcademicTerm.is_active.is_(True)).first()
        else:
            term_q = AcademicTerm.query.filter(func.lower(AcademicTerm.name) == sem_raw.lower())
            if academic_year:
                term_q = term_q.filter(AcademicTerm.academic_year == academic_year)
            term = term_q.filter(AcademicTerm.is_active.is_(True)).first()

    if not term or not prog:
        raise ApiError(
            "Unable to resolve academic classification (program and semester/term required).",
            status_code=422,
            code="CLASSIFICATION_ERROR",
        )

    cls_q = AcademicClass.query.filter(
        AcademicClass.program_id == prog.id,
        AcademicClass.term_id == term.id,
        func.lower(AcademicClass.section) == section.lower(),
        AcademicClass.is_active.is_(True),
    )
    if dept:
        cls_q = cls_q.filter(AcademicClass.department_id == dept.id)

    cls = cls_q.first()
    if not cls:
        target_dept_id = dept.id if dept else prog.department_id
        if target_dept_id is None:
            raise ApiError(
                "No active class matches the provided academic classification.",
                status_code=404,
                code="CLASS_NOT_FOUND",
            )
        base_code = (prog.code or prog.name[:6]).upper().replace(" ", "")
        sem_tag = str(term.semester_number or term.id)
        cls_name = f"{base_code}-{sem_tag}-{section.upper()}"
        cls = AcademicClass(
            department_id=target_dept_id,
            program_id=prog.id,
            term_id=term.id,
            name=cls_name,
            section=section.upper() if len(section) <= 2 else section,
            capacity=60,
            is_active=True,
        )
        db.session.add(cls)
        db.session.flush()
    return cls


def serialize_student(
    student: Student,
    enrollment: StudentEnrollment | None = None,
    *,
    user_map: dict[int, User] | None = None,
    class_map: dict[int, AcademicClass] | None = None,
    dept_map: dict[int, Department] | None = None,
    prog_map: dict[int, Program] | None = None,
    term_map: dict[int, AcademicTerm] | None = None,
    qr_map: dict[int, StudentQRIdentifier] | None = None,
) -> dict:
    user = user_map.get(student.user_id) if user_map is not None else student.user
    if enrollment is None and class_map is None:
        enrollment = StudentEnrollment.query.filter_by(
            student_id=student.id, status="active"
        ).first()

    cls = (
        (class_map.get(enrollment.class_id) if class_map is not None else db.session.get(AcademicClass, enrollment.class_id))
        if enrollment
        else None
    )
    dept = (dept_map.get(cls.department_id) if dept_map is not None else db.session.get(Department, cls.department_id)) if cls and cls.department_id else None
    prog = (prog_map.get(cls.program_id) if prog_map is not None else db.session.get(Program, cls.program_id)) if cls and cls.program_id else None
    term = (term_map.get(cls.term_id) if term_map is not None else db.session.get(AcademicTerm, cls.term_id)) if cls else None

    if qr_map is not None:
        latest_qr = qr_map.get(student.id)
    else:
        latest_qr = (
            StudentQRIdentifier.query.filter_by(student_id=student.id)
            .order_by(StudentQRIdentifier.id.desc())
            .first()
        )
    if not latest_qr:
        qr_status = "none"
    elif latest_qr.revoked_at is None:
        qr_status = "active"
    else:
        qr_status = "revoked"

    return {
        "id": student.id,
        "userId": user.id,
        "institutionalId": student.institutional_id,
        "rollNumber": student.roll_number,
        "admissionNumber": student.admission_number,
        "name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "status": "active" if user.is_active else "inactive",
        "isActive": user.is_active,
        "qrStatus": qr_status,
        "classId": cls.id if cls else None,
        "className": cls.name if cls else None,
        "section": (f"Section {cls.section}" if cls and len(cls.section) <= 2 and not cls.section.lower().startswith("section") else (cls.section if cls else None)),
        "department": dept.name if dept else None,
        "program": prog.name if prog else None,
        "semester": term.name if term else None,
        "termId": term.id if term else None,
        "academicYear": term.academic_year if term else None,
        "academicSession": term.academic_year if term else None,
        "admissionDate": student.admission_date.isoformat() if student.admission_date else None,
    }


def register_student(payload: dict, actor_user_id: int) -> dict:
    full_name = str(payload.get("name") or payload.get("fullName") or "").strip()
    email = str(payload.get("email") or "").strip().lower()
    roll_number = str(payload.get("rollNumber") or "").strip()
    institutional_id = str(payload.get("institutionalId") or roll_number).strip()
    admission_number = str(payload.get("admissionNumber") or "").strip() or None
    phone = str(payload.get("phone") or "").strip() or None
    raw_password = str(payload.get("password") or "ChangeMe123!")

    field_errors = {}
    if not full_name:
        field_errors["name"] = "Full name is required."
    if not email:
        field_errors["email"] = "Email is required."
    if not institutional_id:
        field_errors["rollNumber"] = "Student ID or roll number is required."
    if field_errors:
        raise ApiError(
            "Validation failed.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors=field_errors,
        )

    if User.query.filter_by(email=email).first():
        raise ApiError("Email is already registered.", status_code=409, code="DUPLICATE_EMAIL")
    if Student.query.filter(
        or_(
            Student.institutional_id == institutional_id,
            Student.roll_number == (roll_number or institutional_id),
        )
    ).first():
        raise ApiError(
            "Student ID or roll number already exists.",
            status_code=409,
            code="DUPLICATE_STUDENT_ID",
        )

    if admission_number and Student.query.filter_by(admission_number=admission_number).first():
        raise ApiError(
            "Admission number already exists.",
            status_code=409,
            code="DUPLICATE_ADMISSION_NUMBER",
        )

    cls = resolve_academic_class(payload)
    admission_dt = _parse_date(payload.get("admissionDate"))
    dob = _parse_date(payload.get("dateOfBirth"))

    user = User(
        email=email,
        role="student",
        full_name=full_name,
        phone=phone,
        is_active=True,
    )
    user.set_password(raw_password)
    db.session.add(user)
    db.session.flush()

    student = Student(
        user_id=user.id,
        institutional_id=institutional_id,
        roll_number=roll_number or institutional_id,
        admission_number=admission_number,
        date_of_birth=dob,
        gender=payload.get("gender"),
        admission_date=admission_dt or date.today(),
    )
    db.session.add(student)
    db.session.flush()

    enrollment = StudentEnrollment(
        student_id=student.id,
        class_id=cls.id,
        term_id=cls.term_id,
        status="active",
    )
    db.session.add(enrollment)
    issue_student_qr(student.id, actor_user_id=actor_user_id, commit=False)
    record_audit_log(
        actor_user_id=actor_user_id,
        action="student.registered",
        entity_type="student",
        entity_id=student.id,
        new_values={"institutionalId": institutional_id, "classId": cls.id},
    )
    db.session.commit()
    return serialize_student(student, enrollment)


def list_students(filters: Mapping[str, Any]) -> dict:
    q_text = str(filters.get("q") or "").strip().lower()
    class_id = _parse_int(filters.get("classId"), "classId")
    dept_id = _parse_int(filters.get("departmentId"), "departmentId")
    prog_id = _parse_int(filters.get("programId"), "programId")
    term_id = _parse_int(filters.get("termId"), "termId")
    section = str(filters.get("section") or "").strip()
    status = str(filters.get("status") or "").strip().lower()
    page = max(1, _parse_int(filters.get("page"), "page") or 1)
    per_page = min(500, max(1, _parse_int(filters.get("perPage"), "perPage") or 20))

    query = (
        db.session.query(Student, StudentEnrollment)
        .join(User, User.id == Student.user_id)
        .outerjoin(
            StudentEnrollment,
            (StudentEnrollment.student_id == Student.id)
            & (StudentEnrollment.status == "active"),
        )
        .outerjoin(AcademicClass, AcademicClass.id == StudentEnrollment.class_id)
    )

    if q_text:
        like_pat = f"%{q_text}%"
        query = query.filter(
            or_(
                func.lower(User.full_name).like(like_pat),
                func.lower(User.email).like(like_pat),
                func.lower(Student.institutional_id).like(like_pat),
                func.lower(func.coalesce(Student.roll_number, "")).like(like_pat),
            )
        )
    if class_id is not None:
        query = query.filter(StudentEnrollment.class_id == class_id)
    if dept_id is not None:
        query = query.filter(AcademicClass.department_id == dept_id)
    if prog_id is not None:
        query = query.filter(AcademicClass.program_id == prog_id)
    if term_id is not None:
        query = query.filter(AcademicClass.term_id == term_id)
    if section:
        query = query.filter(func.lower(AcademicClass.section) == section.lower())
    if status == "active":
        query = query.filter(User.__table__.c.is_active.is_(True))
    elif status == "inactive":
        query = query.filter(User.__table__.c.is_active.is_(False))

    total = query.count()
    rows = (
        query.order_by(Student.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    # Authoritative active class counts
    counts_rows = (
        db.session.query(
            AcademicClass.id, AcademicClass.name, AcademicClass.section, func.count(StudentEnrollment.id)
        )
        .join(StudentEnrollment, StudentEnrollment.class_id == AcademicClass.id)
        .join(Student, Student.id == StudentEnrollment.student_id)
        .join(User, User.id == Student.user_id)
        .filter(StudentEnrollment.status == "active", User.__table__.c.is_active.is_(True))
        .group_by(AcademicClass.id, AcademicClass.name, AcademicClass.section)
        .all()
    )

    all_classes = AcademicClass.query.order_by(AcademicClass.name.asc()).all()
    dept_map = {d.id: d for d in Department.query.all()}
    prog_map = {p.id: p for p in Program.query.all()}
    term_map = {t.id: t for t in AcademicTerm.query.all()}

    serialized_classes = []
    section_names: list[str] = []
    for cls_row in all_classes:
        dept = dept_map.get(cls_row.department_id)
        prog = prog_map.get(cls_row.program_id)
        term = term_map.get(cls_row.term_id)
        sec_label = (
            f"Section {cls_row.section}"
            if cls_row.section and len(cls_row.section) <= 2 and not cls_row.section.lower().startswith("section")
            else cls_row.section
        )
        if sec_label and sec_label not in section_names:
            section_names.append(sec_label)
        serialized_classes.append(
            {
                "id": cls_row.id,
                "batch": cls_row.name,
                "name": cls_row.name,
                "className": f"{prog.name if prog else cls_row.name} • {term.name if term else ''} • {sec_label or ''}".strip(" •"),
                "department": dept.name if dept else None,
                "departmentId": cls_row.department_id,
                "programme": prog.name if prog else None,
                "program": prog.name if prog else None,
                "programId": cls_row.program_id,
                "semester": term.id if term else cls_row.term_id,
                "semesterLabel": term.name if term else None,
                "termId": cls_row.term_id,
                "section": sec_label,
                "academicSession": term.academic_year if term else None,
                "status": "Active" if cls_row.is_active else "Inactive",
            }
        )

    for fallback_sec in ("Section A", "Section B", "Section C"):
        if fallback_sec not in section_names:
            section_names.append(fallback_sec)

    active_dept_rows = Department.query.filter_by(is_active=True).order_by(Department.name.asc()).all()
    active_prog_rows = Program.query.filter_by(is_active=True).order_by(Program.name.asc()).all()
    prog_by_id = {p.id: p for p in active_prog_rows}
    dept_by_id = {d.id: d for d in active_dept_rows}

    active_depts = [d.name for d in active_dept_rows]
    active_progs = [p.name for p in active_prog_rows]
    dept_catalog = []
    for d in active_dept_rows:
        linked_prog = prog_by_id.get(d.program_id) if d.program_id else None
        if linked_prog is None:
            linked_prog = next((p for p in active_prog_rows if p.department_id == d.id), None)
        dept_catalog.append(
            {
                "id": d.id,
                "name": d.name,
                "code": d.code,
                "programId": linked_prog.id if linked_prog else None,
                "programName": linked_prog.name if linked_prog else None,
            }
        )
    prog_catalog = [{"id": p.id, "name": p.name, "code": p.code} for p in active_prog_rows]
    active_terms = [
        {
            "id": t.id,
            "name": t.name,
            "programId": t.program_id,
            "programName": prog_by_id[t.program_id].name if t.program_id in prog_by_id else None,
            "departmentId": t.department_id,
            "departmentName": dept_by_id[t.department_id].name if t.department_id in dept_by_id else None,
            "academicYear": t.academic_year,
            "semesterNumber": t.semester_number,
            "status": "Active" if t.is_active else "Inactive",
        }
        for t in AcademicTerm.query.order_by(AcademicTerm.semester_number.asc(), AcademicTerm.id.asc()).all()
    ]
    academic_sessions = sorted(
        {t["academicYear"] for t in active_terms if t.get("academicYear")} | {"2026-27", "2025-26"},
        reverse=True,
    )

    class_map = {c.id: c for c in all_classes}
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
        "total": total,
        "page": page,
        "perPage": per_page,
        "classCounts": [
            {"classId": cid, "className": cname, "section": sec, "count": cnt}
            for cid, cname, sec, cnt in counts_rows
        ],
        "classes": serialized_classes,
        "semesters": active_terms,
        "departments": active_depts,
        "departmentCatalog": dept_catalog,
        "programmes": active_progs,
        "programCatalog": prog_catalog,
        "sections": section_names,
        "academicSessions": academic_sessions,
    }


def update_student(student_id: int, payload: dict, actor_user_id: int) -> dict:
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")

    user = student.user
    old_snapshot = {"name": user.full_name, "email": user.email, "rollNumber": student.roll_number}

    if "email" in payload and payload["email"]:
        new_email = str(payload["email"]).strip().lower()
        existing = User.query.filter(User.email == new_email, User.id != user.id).first()
        if existing:
            raise ApiError("Email already in use.", status_code=409, code="DUPLICATE_EMAIL")
        user.email = new_email

    if "name" in payload or "fullName" in payload:
        new_name = str(payload.get("name") or payload.get("fullName") or "").strip()
        if not new_name:
            raise ApiError("Name cannot be empty.", status_code=422, code="VALIDATION_ERROR")
        user.full_name = new_name

    if "phone" in payload:
        user.phone = str(payload["phone"] or "").strip() or None

    if "rollNumber" in payload and payload["rollNumber"]:
        new_roll = str(payload["rollNumber"]).strip()
        dup = Student.query.filter(
            Student.roll_number == new_roll, Student.id != student.id
        ).first()
        if dup:
            raise ApiError("Roll number already in use.", status_code=409, code="DUPLICATE_STUDENT_ID")
        student.roll_number = new_roll

    if "admissionDate" in payload and payload["admissionDate"]:
        student.admission_date = _parse_date(payload.get("admissionDate")) or student.admission_date

    if "isActive" in payload:
        user.is_active = bool(payload["isActive"])
    elif "status" in payload and payload["status"]:
        user.is_active = str(payload["status"]).strip().lower() == "active"

    if any(k in payload for k in ("classId", "targetClassId", "program", "programId", "semester", "termId")):
        target_cls = resolve_academic_class(payload)
        current_enr = StudentEnrollment.query.filter_by(student_id=student.id, status="active").first()
        if not current_enr or current_enr.class_id != target_cls.id:
            if current_enr:
                current_enr.status = "completed"
                current_enr.ended_on = date.today()
            db.session.add(
                StudentEnrollment(
                    student_id=student.id,
                    class_id=target_cls.id,
                    term_id=target_cls.term_id,
                    enrolled_on=date.today(),
                    status="active",
                )
            )

    record_audit_log(
        actor_user_id=actor_user_id,
        action="student.updated",
        entity_type="student",
        entity_id=student.id,
        old_values=old_snapshot,
        new_values={"name": user.full_name, "email": user.email, "rollNumber": student.roll_number},
    )
    db.session.commit()
    return serialize_student(student)


def set_student_status(student_id: int, is_active: bool, actor_user_id: int) -> dict:
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")

    old_state = student.user.is_active
    student.user.is_active = is_active
    record_audit_log(
        actor_user_id=actor_user_id,
        action="student.status_changed",
        entity_type="student",
        entity_id=student.id,
        old_values={"isActive": old_state},
        new_values={"isActive": is_active},
    )
    db.session.commit()
    return serialize_student(student)


def transfer_student(student_id: int, payload: dict, actor_user_id: int) -> dict:
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")

    target_cls = resolve_academic_class(payload)
    reason = str(payload.get("reason") or "Administrative class transfer").strip()

    current_enr = StudentEnrollment.query.filter_by(
        student_id=student.id, status="active"
    ).first()

    if current_enr and current_enr.class_id == target_cls.id:
        raise ApiError(
            "Student is already enrolled in the target class.",
            status_code=409,
            code="SAME_CLASS",
        )

    old_class_id = current_enr.class_id if current_enr else None
    if current_enr:
        current_enr.status = "completed"
        current_enr.ended_on = date.today()

    new_enr = StudentEnrollment(
        student_id=student.id,
        class_id=target_cls.id,
        term_id=target_cls.term_id,
        enrolled_on=date.today(),
        status="active",
    )
    db.session.add(new_enr)
    record_audit_log(
        actor_user_id=actor_user_id,
        action="student.transferred",
        entity_type="student",
        entity_id=student.id,
        old_values={"classId": old_class_id},
        new_values={"classId": target_cls.id},
        reason=reason,
    )
    db.session.commit()
    return serialize_student(student, new_enr)
