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
    if class_id is not None:
        cls = db.session.get(AcademicClass, int(class_id))
        if not cls or not cls.is_active:
            raise ApiError("Target class not found or inactive.", status_code=404, code="NOT_FOUND")
        return cls

    dept_id = payload.get("departmentId")
    dept_code = (payload.get("departmentCode") or payload.get("department") or "").strip()
    prog_id = payload.get("programId")
    prog_code = (payload.get("programCode") or payload.get("program") or "").strip()
    term_id = payload.get("termId")
    semester = payload.get("semester") or payload.get("semesterNumber")
    academic_year = (payload.get("academicYear") or "").strip()
    section = (payload.get("section") or "A").strip()

    dept = None
    if dept_id:
        dept = db.session.get(Department, int(dept_id))
    elif dept_code:
        dept = Department.query.filter(
            or_(
                func.lower(Department.code) == dept_code.lower(),
                func.lower(Department.name) == dept_code.lower(),
            )
        ).first()

    prog = None
    if prog_id:
        prog = db.session.get(Program, int(prog_id))
    elif prog_code:
        prog_q = Program.query.filter(
            or_(
                func.lower(Program.code) == prog_code.lower(),
                func.lower(Program.name) == prog_code.lower(),
            )
        )
        if dept:
            prog_q = prog_q.filter(Program.department_id == dept.id)
        prog = prog_q.first()

    term = None
    if term_id:
        term = db.session.get(AcademicTerm, int(term_id))
    elif semester is not None:
        term_q = AcademicTerm.query.filter(AcademicTerm.semester_number == int(semester))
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
        raise ApiError(
            "No active class matches the provided academic classification.",
            status_code=404,
            code="CLASS_NOT_FOUND",
        )
    return cls


def serialize_student(student: Student, enrollment: StudentEnrollment | None = None) -> dict:
    user = student.user
    if enrollment is None:
        enrollment = StudentEnrollment.query.filter_by(
            student_id=student.id, status="active"
        ).first()

    cls = db.session.get(AcademicClass, enrollment.class_id) if enrollment else None
    dept = db.session.get(Department, cls.department_id) if cls and cls.department_id else None
    prog = db.session.get(Program, cls.program_id) if cls and cls.program_id else None
    term = db.session.get(AcademicTerm, cls.term_id) if cls else None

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
        "section": cls.section if cls else None,
        "department": dept.name if dept else None,
        "program": prog.name if prog else None,
        "semester": term.name if term else None,
        "academicYear": term.academic_year if term else None,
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
    per_page = min(100, max(1, _parse_int(filters.get("perPage"), "perPage") or 20))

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

    return {
        "items": [serialize_student(stu, enr) for stu, enr in rows],
        "total": total,
        "page": page,
        "perPage": per_page,
        "classCounts": [
            {"classId": cid, "className": cname, "section": sec, "count": cnt}
            for cid, cname, sec, cnt in counts_rows
        ],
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
