"""Tests for Phase 3: Student Management, Classification, Deactivation & Transfer."""

from datetime import date, datetime, timezone
import pytest

from app import create_app
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Program, Subject
from app.models.attendance import AttendanceRecord, ClassSession
from app.models.profiles import Teacher
from app.models.timetable import TimetableEntry
from app.models.user import User
from app.security.rate_limit import login_rate_limiter


@pytest.fixture()
def admin_client():
    login_rate_limiter.clear_all()
    app = create_app("testing")
    with app.app_context():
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
        db.session.add_all([cls_a, cls_b])

        admin_user = User(email="admin@college.edu", role="admin", full_name="Super Admin")
        admin_user.set_password("AdminPass123!")
        teacher_user = User(email="teacher@college.edu", role="teacher", full_name="Prof. Meera")
        teacher_user.set_password("TeacherPass123!")
        db.session.add_all([admin_user, teacher_user])
        db.session.commit()

        client = app.test_client()
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"userId": "admin@college.edu", "password": "AdminPass123!"},
        )
        csrf = login_resp.get_json()["csrfToken"]

        yield {
            "app": app,
            "client": client,
            "csrf": csrf,
            "cls_a_id": cls_a.id,
            "cls_b_id": cls_b.id,
        }
        db.session.remove()


def test_student_registration_classification_and_duplicates(admin_client):
    client = admin_client["client"]
    headers = {"X-CSRF-Token": admin_client["csrf"]}

    # Register using classification fields (order-independent)
    resp = client.post(
        "/api/v1/admin/students",
        headers=headers,
        json={
            "name": "Aarav Sharma",
            "rollNumber": "CS24-001",
            "email": "aarav@college.edu",
            "department": "CS",
            "program": "BTCS",
            "semester": 4,
            "section": "A",
            "academicYear": "2026-27",
        },
    )
    assert resp.status_code == 201
    item = resp.get_json()["item"]
    assert item["classId"] == admin_client["cls_a_id"]
    assert item["department"] == "Computer Science"

    # Duplicate email rejected with 409
    dup_email = client.post(
        "/api/v1/admin/students",
        headers=headers,
        json={
            "name": "Other Student",
            "rollNumber": "CS24-099",
            "email": "aarav@college.edu",
            "classId": admin_client["cls_a_id"],
        },
    )
    assert dup_email.status_code == 409

    # Duplicate roll number rejected with 409
    dup_roll = client.post(
        "/api/v1/admin/students",
        headers=headers,
        json={
            "name": "Other Student",
            "rollNumber": "CS24-001",
            "email": "other@college.edu",
            "classId": admin_client["cls_a_id"],
        },
    )
    assert dup_roll.status_code == 409

    # Invalid / missing required student data is rejected with 422
    missing_fields = client.post(
        "/api/v1/admin/students",
        headers=headers,
        json={"name": "", "email": "", "rollNumber": "", "classId": admin_client["cls_a_id"]},
    )
    assert missing_fields.status_code == 422
    assert missing_fields.get_json()["code"] == "VALIDATION_ERROR"

    invalid_class = client.post(
        "/api/v1/admin/students",
        headers=headers,
        json={"name": "Bad Class Student", "rollNumber": "CS24-999", "email": "bad@college.edu", "classId": 99999},
    )
    assert invalid_class.status_code in (404, 422)


def test_search_filter_edit_deactivate_and_transfer_preserves_history(admin_client):
    client = admin_client["client"]
    headers = {"X-CSRF-Token": admin_client["csrf"]}

    r1 = client.post(
        "/api/v1/admin/students",
        headers=headers,
        json={
            "name": "Riya Verma",
            "rollNumber": "CS24-002",
            "email": "riya@college.edu",
            "classId": admin_client["cls_a_id"],
        },
    )
    assert r1.status_code == 201
    stu_id = r1.get_json()["item"]["id"]

    # Search & classCounts
    search_resp = client.get("/api/v1/admin/students?q=riya")
    assert search_resp.status_code == 200
    assert search_resp.get_json()["total"] == 1
    assert search_resp.get_json()["classCounts"][0]["count"] == 1

    # Edit student
    edit_resp = client.put(
        f"/api/v1/admin/students/{stu_id}",
        headers=headers,
        json={"name": "Riya S. Verma", "phone": "+91 99999 00000"},
    )
    assert edit_resp.status_code == 200
    assert edit_resp.get_json()["item"]["name"] == "Riya S. Verma"

    # Transfer to Class B and verify historical enrollment is preserved
    xfer_resp = client.post(
        f"/api/v1/admin/students/{stu_id}/transfer",
        headers=headers,
        json={"targetClassId": admin_client["cls_b_id"], "reason": "Section rebalance"},
    )
    assert xfer_resp.status_code == 200
    assert xfer_resp.get_json()["item"]["classId"] == admin_client["cls_b_id"]

    enr_resp = client.get(f"/api/v1/admin/students/{stu_id}/enrollments")
    assert enr_resp.status_code == 200
    enrollments = enr_resp.get_json()["items"]
    assert len(enrollments) == 2
    assert enrollments[0]["status"] == "completed"
    assert enrollments[0]["classId"] == admin_client["cls_a_id"]
    assert enrollments[1]["status"] == "active"
    assert enrollments[1]["classId"] == admin_client["cls_b_id"]

    # Seed a conducted session attendance record before deactivation to confirm attendance history survives
    with admin_client["app"].app_context():
        cls_a = db.session.get(AcademicClass, admin_client["cls_a_id"])
        teacher_user = User.query.filter_by(role="teacher").first()
        admin_user = User.query.filter_by(role="admin").first()
        assert cls_a is not None and teacher_user is not None and admin_user is not None
        teacher = Teacher(user_id=teacher_user.id, employee_id="TCH-TEST-1", department_id=cls_a.department_id)
        db.session.add(teacher)
        db.session.flush()
        subj = Subject(program_id=cls_a.program_id, term_id=cls_a.term_id, name="DSA", code="CS401")
        db.session.add(subj)
        db.session.flush()
        tt = TimetableEntry(
            class_id=cls_a.id,
            subject_id=subj.id,
            teacher_id=teacher.id,
            term_id=cls_a.term_id,
            day_of_week=1,
            starts_at=datetime(2026, 12, 14, 9, 0).time(),
            ends_at=datetime(2026, 12, 14, 9, 55).time(),
            effective_from=date(2026, 7, 1),
        )
        db.session.add(tt)
        db.session.flush()
        sess = ClassSession(
            timetable_entry_id=tt.id,
            session_date=date(2026, 12, 14),
            starts_at=datetime(2026, 12, 14, 3, 30, tzinfo=timezone.utc),
            ends_at=datetime(2026, 12, 14, 4, 25, tzinfo=timezone.utc),
            status="conducted",
        )
        db.session.add(sess)
        db.session.flush()
        db.session.add(
            AttendanceRecord(
                session_id=sess.id,
                student_id=stu_id,
                status="present",
                capture_method="qr",
                recorded_by=admin_user.id,
            )
        )
        db.session.commit()

    # Deactivate preserves both historical enrollment and attendance history
    deact_resp = client.patch(
        f"/api/v1/admin/students/{stu_id}/status",
        headers=headers,
        json={"isActive": False},
    )
    assert deact_resp.status_code == 200
    assert deact_resp.get_json()["item"]["status"] == "inactive"
    assert len(client.get(f"/api/v1/admin/students/{stu_id}/enrollments").get_json()["items"]) == 2
    with admin_client["app"].app_context():
        assert AttendanceRecord.query.filter_by(student_id=stu_id).count() == 1
    stu_report = client.get(f"/api/v1/admin/reports/students?studentId={stu_id}").get_json()
    assert stu_report["items"][0]["present"] == 1


def test_non_admin_forbidden_from_student_management(admin_client):
    other_client = admin_client["app"].test_client()
    login_resp = other_client.post(
        "/api/v1/auth/login",
        json={"userId": "teacher@college.edu", "password": "TeacherPass123!"},
    )
    csrf = login_resp.get_json()["csrfToken"]

    assert other_client.get("/api/v1/admin/students").status_code == 403
    assert (
        other_client.post(
            "/api/v1/admin/students",
            headers={"X-CSRF-Token": csrf},
            json={"name": "Hack", "email": "h@college.edu", "rollNumber": "X1"},
        ).status_code
        == 403
    )
