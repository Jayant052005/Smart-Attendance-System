"""Authentication, CSRF, rate-limiting, and role/record authorization tests."""

from datetime import date
import pytest

from app import create_app
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Program, Subject
from app.models.enrollment import TeacherAssignment
from app.models.profiles import Student, Teacher
from app.models.user import User
from app.security.rate_limit import login_rate_limiter


@pytest.fixture()
def app_ctx():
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
        subj = Subject(program_id=prog.id, term_id=term.id, name="DSA", code="CS401")
        db.session.add_all([cls_a, cls_b, subj])
        db.session.flush()

        admin_user = User(email="admin@college.edu", role="admin", full_name="Super Admin")
        admin_user.set_password("AdminPass123!")

        teacher_user = User(email="teacher@college.edu", role="teacher", full_name="Prof. Meera")
        teacher_user.set_password("TeacherPass123!")

        student_user_1 = User(email="stu1@college.edu", role="student", full_name="Aarav Sharma")
        student_user_1.set_password("StudentPass123!")

        student_user_2 = User(email="stu2@college.edu", role="student", full_name="Riya Verma")
        student_user_2.set_password("StudentPass123!")

        inactive_user = User(
            email="inactive@college.edu", role="student", full_name="Inactive User", is_active=False
        )
        inactive_user.set_password("InactivePass123!")

        db.session.add_all([admin_user, teacher_user, student_user_1, student_user_2, inactive_user])
        db.session.flush()

        teacher = Teacher(user_id=teacher_user.id, employee_id="TCH-014", department_id=dept.id)
        stu1 = Student(user_id=student_user_1.id, institutional_id="STU-001", roll_number="CS24-001")
        stu2 = Student(user_id=student_user_2.id, institutional_id="STU-002", roll_number="CS24-002")
        db.session.add_all([teacher, stu1, stu2])
        db.session.flush()

        # Teacher assigned ONLY to cls_a, NOT cls_b
        db.session.add(
            TeacherAssignment(
                teacher_id=teacher.id, class_id=cls_a.id, subject_id=subj.id, term_id=term.id
            )
        )
        db.session.commit()

        yield {
            "app": app,
            "cls_a_id": cls_a.id,
            "cls_b_id": cls_b.id,
            "stu1_id": stu1.id,
            "stu2_id": stu2.id,
        }
        db.session.remove()


def _login(client, user_id: str, password: str, role: str | None = None):
    payload = {"userId": user_id, "password": password}
    if role:
        payload["role"] = role
    return client.post("/api/v1/auth/login", json=payload)


def test_login_logout_and_current_user(app_ctx):
    client = app_ctx["app"].test_client()

    # Unauthenticated /auth/me rejected
    assert client.get("/api/v1/auth/me").status_code == 401

    # Login by roll number works
    resp = _login(client, "CS24-001", "StudentPass123!")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["user"]["role"] == "student"
    csrf_token = data["csrfToken"]

    # /auth/me returns active session
    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.get_json()["user"]["email"] == "stu1@college.edu"

    # Logout without CSRF fails with 403
    assert client.post("/api/v1/auth/logout").status_code == 403

    # Logout with CSRF succeeds and invalidates session
    out_resp = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert out_resp.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 401


def test_invalid_password_and_inactive_user_rejected(app_ctx):
    client = app_ctx["app"].test_client()

    bad = _login(client, "admin@college.edu", "WrongPassword")
    assert bad.status_code == 401

    inactive = _login(client, "inactive@college.edu", "InactivePass123!")
    assert inactive.status_code == 403
    assert inactive.get_json()["code"] == "ACCOUNT_INACTIVE"


def test_role_and_record_level_authorization(app_ctx):
    client = app_ctx["app"].test_client()

    # Protected routes reject unauthenticated requests across all roles
    assert client.get("/api/v1/admin/auth-check").status_code == 401
    assert client.get("/api/v1/admin/students").status_code == 401
    assert client.get("/api/v1/teachers/me/classes").status_code == 401
    assert client.get("/api/v1/teacher/sessions").status_code == 401
    assert client.get("/api/v1/student/me/qr").status_code == 401
    assert client.get("/api/v1/notifications").status_code == 401

    # Role mismatch on login is rejected
    mismatch = _login(client, "stu1@college.edu", "StudentPass123!", role="admin")
    assert mismatch.status_code == 403

    # Student cannot access admin or teacher endpoints, nor another student's record
    _login(client, "stu1@college.edu", "StudentPass123!")
    assert client.get("/api/v1/admin/auth-check").status_code == 403
    assert client.get("/api/v1/teachers/me/classes").status_code == 403
    assert client.get(f"/api/v1/student/{app_ctx['stu1_id']}/auth-check").status_code == 200
    assert client.get(f"/api/v1/student/{app_ctx['stu2_id']}/auth-check").status_code == 403

    # Teacher can access assigned class A, forbidden on unassigned class B, admin, and student routes
    _login(client, "TCH-014", "TeacherPass123!")
    assert client.get(f"/api/v1/teachers/me/classes/{app_ctx['cls_a_id']}/auth-check").status_code == 200
    assert client.get(f"/api/v1/teachers/me/classes/{app_ctx['cls_b_id']}/auth-check").status_code == 403
    assert client.get("/api/v1/admin/auth-check").status_code == 403
    assert client.get("/api/v1/student/me/qr").status_code == 403

    # Admin can access admin endpoint
    _login(client, "admin@college.edu", "AdminPass123!")
    assert client.get("/api/v1/admin/auth-check").status_code == 200


def test_login_throttling(app_ctx):
    client = app_ctx["app"].test_client()

    for _ in range(5):
        resp = _login(client, "admin@college.edu", "WrongPass")
        assert resp.status_code == 401

    throttled = _login(client, "admin@college.edu", "AdminPass123!")
    assert throttled.status_code == 429
    assert throttled.get_json()["code"] == "TOO_MANY_REQUESTS"
