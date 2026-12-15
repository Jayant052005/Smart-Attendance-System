"""Section 10: Data Integrity Tests (backend-testing.md)."""

from datetime import date, datetime, time, timezone
import pytest
from sqlalchemy import event, func
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Program, Subject
from app.models.attendance import AttendanceRecord, ClassSession
from app.models.enrollment import StudentEnrollment
from app.models.profiles import Student, Teacher
from app.models.timetable import TimetableEntry
from app.models.user import User
from app.qr.services import issue_student_qr, rotate_student_qr
from app.security.rate_limit import login_rate_limiter
from app.students.services import transfer_student


@pytest.fixture()
def integrity_env():
    login_rate_limiter.clear_all()
    app = create_app("testing")
    with app.app_context():
        @event.listens_for(db.engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        db.create_all()

        dept = Department(name="Computer Science", code="CS")
        db.session.add(dept)
        db.session.flush()

        prog = Program(department_id=dept.id, name="B.Tech CS", code="BTCS")
        term = AcademicTerm(
            name="Semester 4",
            academic_year="2026-27",
            semester_number=4,
            starts_on=date(2026, 7, 1),
            ends_on=date(2026, 12, 31),
        )
        db.session.add_all([prog, term])
        db.session.flush()

        cls_a = AcademicClass(
            department_id=dept.id, program_id=prog.id, term_id=term.id, name="CS-A", section="A"
        )
        cls_b = AcademicClass(
            department_id=dept.id, program_id=prog.id, term_id=term.id, name="CS-B", section="B"
        )
        subj = Subject(program_id=prog.id, term_id=term.id, name="DSA", code="CS401")
        db.session.add_all([cls_a, cls_b, subj])
        db.session.flush()

        admin_u = User(email="admin@college.edu", role="admin", full_name="Super Admin")
        admin_u.set_password("AdminPass123!")
        t_u = User(email="t@college.edu", role="teacher", full_name="Prof. Meera")
        t_u.set_password("TeacherPass123!")
        s_u = User(email="s@college.edu", role="student", full_name="Aarav Sharma")
        s_u.set_password("StudentPass123!")
        db.session.add_all([admin_u, t_u, s_u])
        db.session.flush()

        teacher = Teacher(user_id=t_u.id, employee_id="TCH-301", department_id=dept.id)
        student = Student(user_id=s_u.id, institutional_id="STU-301", roll_number="CS24-301")
        db.session.add_all([teacher, student])
        db.session.flush()

        db.session.add(
            StudentEnrollment(student_id=student.id, class_id=cls_a.id, term_id=term.id, status="active")
        )
        slot = TimetableEntry(
            class_id=cls_a.id,
            subject_id=subj.id,
            teacher_id=teacher.id,
            term_id=term.id,
            day_of_week=1,
            starts_at=time(9, 0),
            ends_at=time(9, 55),
            room="Room 302",
            effective_from=date(2026, 7, 1),
        )
        db.session.add(slot)
        db.session.flush()

        ses = ClassSession(
            timetable_entry_id=slot.id,
            session_date=date(2026, 12, 14),
            starts_at=datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc),
            ends_at=datetime(2026, 12, 14, 9, 55, tzinfo=timezone.utc),
            status="active",
        )
        db.session.add(ses)
        db.session.flush()

        issue_student_qr(student.id, actor_user_id=admin_u.id)
        db.session.commit()

        yield {
            "app": app,
            "admin_id": admin_u.id,
            "t_user_id": t_u.id,
            "student_id": student.id,
            "session_id": ses.id,
            "cls_b_id": cls_b.id,
        }
        db.session.remove()


def test_foreign_keys_unique_constraints_and_rollback(integrity_env):
    # 1. Foreign key constraint rejects non-existent session_id
    bad_fk = AttendanceRecord(
        session_id=999999,
        student_id=integrity_env["student_id"],
        status="present",
        capture_method="manual",
        recorded_by=integrity_env["t_user_id"],
    )
    db.session.add(bad_fk)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()

    # 2. Valid record succeeds, duplicate (session_id, student_id) hits UniqueConstraint
    valid = AttendanceRecord(
        session_id=integrity_env["session_id"],
        student_id=integrity_env["student_id"],
        status="present",
        capture_method="qr",
        recorded_by=integrity_env["t_user_id"],
    )
    db.session.add(valid)
    db.session.commit()

    dup = AttendanceRecord(
        session_id=integrity_env["session_id"],
        student_id=integrity_env["student_id"],
        status="present",
        capture_method="manual",
        recorded_by=integrity_env["t_user_id"],
    )
    db.session.add(dup)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()

    # 3. Transaction rollback on failure leaves no partial rows
    db.session.add(Department(name="Temp Dept", code="TMP"))
    db.session.flush()
    db.session.rollback()
    assert Department.query.filter_by(code="TMP").first() is None


def test_attendance_history_survives_qr_rotation_and_transfer(integrity_env):
    rec = AttendanceRecord(
        session_id=integrity_env["session_id"],
        student_id=integrity_env["student_id"],
        status="present",
        capture_method="qr",
        recorded_by=integrity_env["t_user_id"],
    )
    db.session.add(rec)
    db.session.commit()

    # Rotate QR
    rotate_student_qr(
        integrity_env["student_id"],
        actor_user_id=integrity_env["admin_id"],
        reason="Annual rotation",
    )

    # Transfer student to Class B
    transfer_student(
        integrity_env["student_id"],
        {"targetClassId": integrity_env["cls_b_id"], "reason": "Section move"},
        actor_user_id=integrity_env["admin_id"],
    )

    # Attendance history survives both operations intact, with no duplicates
    rows = AttendanceRecord.query.filter_by(
        session_id=integrity_env["session_id"], student_id=integrity_env["student_id"]
    ).all()
    assert len(rows) == 1
    assert rows[0].status == "present"

    dups = (
        db.session.query(AttendanceRecord.session_id, AttendanceRecord.student_id, func.count(AttendanceRecord.id))
        .group_by(AttendanceRecord.session_id, AttendanceRecord.student_id)
        .having(func.count(AttendanceRecord.id) > 1)
        .all()
    )
    assert dups == []
