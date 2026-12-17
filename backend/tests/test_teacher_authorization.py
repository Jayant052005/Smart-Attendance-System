"""Section 5: Teacher Authorization Tests (backend-testing.md)."""

from datetime import date, time
import pytest

from app import create_app
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Program, Subject
from app.models.enrollment import StudentEnrollment, TeacherAssignment
from app.models.profiles import Student, Teacher
from app.models.timetable import TimetableEntry
from app.models.user import User
from app.security.rate_limit import login_rate_limiter


@pytest.fixture()
def teacher_authz_env():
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
        subj_a = Subject(program_id=prog.id, term_id=term.id, name="DSA", code="CS401")
        subj_b = Subject(program_id=prog.id, term_id=term.id, name="DBMS", code="CS402")
        db.session.add_all([cls_a, cls_b, subj_a, subj_b])
        db.session.flush()

        t1_user = User(email="t1@college.edu", role="teacher", full_name="Prof. Meera")
        t1_user.set_password("TeacherPass123!")
        t2_user = User(email="t2@college.edu", role="teacher", full_name="Prof. Vikram")
        t2_user.set_password("TeacherPass123!")
        s_a_user = User(email="sa@college.edu", role="student", full_name="Aarav Sharma")
        s_a_user.set_password("StudentPass123!")
        s_b_user = User(email="sb@college.edu", role="student", full_name="Riya Verma")
        s_b_user.set_password("StudentPass123!")
        db.session.add_all([t1_user, t2_user, s_a_user, s_b_user])
        db.session.flush()

        t1 = Teacher(user_id=t1_user.id, employee_id="TCH-101", department_id=dept.id)
        t2 = Teacher(user_id=t2_user.id, employee_id="TCH-102", department_id=dept.id)
        s_a = Student(user_id=s_a_user.id, institutional_id="STU-A", roll_number="CS24-001")
        s_b = Student(user_id=s_b_user.id, institutional_id="STU-B", roll_number="CS24-002")
        db.session.add_all([t1, t2, s_a, s_b])
        db.session.flush()

        db.session.add_all(
            [
                StudentEnrollment(student_id=s_a.id, class_id=cls_a.id, term_id=term.id, status="active"),
                StudentEnrollment(student_id=s_b.id, class_id=cls_b.id, term_id=term.id, status="active"),
                TeacherAssignment(teacher_id=t1.id, class_id=cls_a.id, subject_id=subj_a.id, term_id=term.id),
                TeacherAssignment(teacher_id=t2.id, class_id=cls_b.id, subject_id=subj_b.id, term_id=term.id),
            ]
        )

        slot_a = TimetableEntry(
            class_id=cls_a.id,
            subject_id=subj_a.id,
            teacher_id=t1.id,
            term_id=term.id,
            day_of_week=1,
            starts_at=time(9, 0),
            ends_at=time(9, 55),
            room="Room 302",
            effective_from=date(2026, 7, 1),
        )
        slot_b = TimetableEntry(
            class_id=cls_b.id,
            subject_id=subj_b.id,
            teacher_id=t2.id,
            term_id=term.id,
            day_of_week=1,
            starts_at=time(10, 0),
            ends_at=time(10, 55),
            room="Lab 2",
            effective_from=date(2026, 7, 1),
        )
        db.session.add_all([slot_a, slot_b])
        db.session.commit()

        fixture_data = {
            "app": app,
            "cls_a_id": cls_a.id,
            "cls_b_id": cls_b.id,
            "subj_a_id": subj_a.id,
            "subj_b_id": subj_b.id,
            "slot_a_id": slot_a.id,
            "slot_b_id": slot_b.id,
            "s_a_id": s_a.id,
            "s_b_id": s_b.id,
        }
        db.session.remove()

    yield fixture_data


def _login(client, email: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"userId": email, "password": password})
    assert resp.status_code == 200
    return resp.get_json()["csrfToken"]


def test_teacher_sees_assigned_classes_only(teacher_authz_env):
    client = teacher_authz_env["app"].test_client()
    _login(client, "t1@college.edu", "TeacherPass123!")

    for endpoint in ("/api/v1/teachers/me/classes", "/api/v1/teacher/classes"):
        resp = client.get(endpoint)
        assert resp.status_code == 200
        ids = [item["id"] for item in resp.get_json()["items"]]
        assert ids == [teacher_authz_env["cls_a_id"]]
        assert teacher_authz_env["cls_b_id"] not in ids


def test_teacher_can_start_assigned_session_and_cannot_start_unassigned(teacher_authz_env):
    client = teacher_authz_env["app"].test_client()
    csrf = _login(client, "t1@college.edu", "TeacherPass123!")
    headers = {"X-CSRF-Token": csrf}

    # Assigned session creation & activation succeeds
    create_ok = client.post(
        "/api/v1/teacher/sessions",
        headers=headers,
        json={
            "timetableEntryId": teacher_authz_env["slot_a_id"],
            "sessionDate": "2026-12-14",
        },
    )
    assert create_ok.status_code == 201
    ses_id = create_ok.get_json()["item"]["id"]

    act_ok = client.post(f"/api/v1/teacher/sessions/{ses_id}/activate", headers=headers)
    assert act_ok.status_code == 200
    assert act_ok.get_json()["sessionState"] == "in-progress"

    # Unassigned timetable slot creation is rejected with 403
    denied = client.post(
        "/api/v1/teacher/sessions",
        headers=headers,
        json={"timetableEntryId": teacher_authz_env["slot_b_id"], "sessionDate": "2026-12-14"},
    )
    assert denied.status_code == 403
    assert denied.get_json()["code"] == "FORBIDDEN"


def test_teacher_cannot_view_other_teachers_attendance_or_bypass_by_class_id(teacher_authz_env):
    app = teacher_authz_env["app"]

    # Teacher 2 starts a session for Class B
    c2 = app.test_client()
    csrf2 = _login(c2, "t2@college.edu", "TeacherPass123!")
    s2 = c2.post(
        "/api/v1/teacher/sessions",
        headers={"X-CSRF-Token": csrf2},
        json={"timetableEntryId": teacher_authz_env["slot_b_id"], "sessionDate": "2026-12-14"},
    )
    assert s2.status_code == 201
    ses_b_id = s2.get_json()["item"]["id"]

    # Teacher 1 attempts to access Teacher 2's session, roster, summary, and tampered class IDs
    c1 = app.test_client()
    _login(c1, "t1@college.edu", "TeacherPass123!")

    forbidden_gets = [
        f"/api/v1/teacher/sessions/{ses_b_id}",
        f"/api/v1/teacher/sessions/{ses_b_id}/summary",
        f"/api/v1/teacher/sessions/{ses_b_id}/roster",
        f"/api/v1/teacher/classes/{teacher_authz_env['cls_b_id']}/attendance",
        f"/api/v1/teachers/me/classes/{teacher_authz_env['cls_b_id']}/attendance",
        f"/api/v1/teachers/me/classes/{teacher_authz_env['cls_b_id']}/students",
        f"/api/v1/teachers/me/classes/{teacher_authz_env['cls_b_id']}/students/{teacher_authz_env['s_b_id']}",
    ]
    for path in forbidden_gets:
        resp = c1.get(path)
        assert resp.status_code == 403, f"Expected 403 for {path}, got {resp.status_code}"
        body = resp.get_json()
        assert body["code"] == "FORBIDDEN"
        assert "Riya Verma" not in str(body)

    # Unauthenticated & student role checks return 401 / 403
    anon = app.test_client()
    assert anon.get("/api/v1/teachers/me/classes").status_code == 401

    cs = app.test_client()
    _login(cs, "sa@college.edu", "StudentPass123!")
    assert cs.get("/api/v1/teachers/me/classes").status_code == 403
