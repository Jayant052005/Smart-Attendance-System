"""Section 6: QR Attendance Tests (backend-testing.md), including concurrent duplicate scans."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, time
import threading
import pytest

from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Program, Subject
from app.models.attendance import AttendanceRecord, ClassSession
from app.models.enrollment import StudentEnrollment, TeacherAssignment
from app.models.profiles import Student, Teacher
from app.models.timetable import TimetableEntry
from app.models.user import User
from app.qr.services import issue_student_qr, revoke_student_qr
from app.security.rate_limit import (
    login_rate_limiter,
    scan_failure_rate_limiter,
    scan_rate_limiter,
)


def _seed_qr_env(app):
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

        admin_u = User(email="admin@college.edu", role="admin", full_name="Super Admin")
        admin_u.set_password("AdminPass123!")
        t1_u = User(email="t1@college.edu", role="teacher", full_name="Prof. Meera")
        t1_u.set_password("TeacherPass123!")
        t2_u = User(email="t2@college.edu", role="teacher", full_name="Prof. Vikram")
        t2_u.set_password("TeacherPass123!")

        s1_u = User(email="s1@college.edu", role="student", full_name="Aarav Sharma")
        s1_u.set_password("StudentPass123!")
        s2_u = User(email="s2@college.edu", role="student", full_name="Riya Verma")
        s2_u.set_password("StudentPass123!")
        s_inactive_u = User(
            email="sinactive@college.edu", role="student", full_name="Inactive Student", is_active=False
        )
        s_inactive_u.set_password("StudentPass123!")
        s_other_u = User(email="sother@college.edu", role="student", full_name="Other Class Student")
        s_other_u.set_password("StudentPass123!")

        db.session.add_all([admin_u, t1_u, t2_u, s1_u, s2_u, s_inactive_u, s_other_u])
        db.session.flush()

        t1 = Teacher(user_id=t1_u.id, employee_id="TCH-201", department_id=dept.id)
        t2 = Teacher(user_id=t2_u.id, employee_id="TCH-202", department_id=dept.id)
        s1 = Student(user_id=s1_u.id, institutional_id="STU-201", roll_number="CS24-201")
        s2 = Student(user_id=s2_u.id, institutional_id="STU-202", roll_number="CS24-202")
        s_inactive = Student(user_id=s_inactive_u.id, institutional_id="STU-203", roll_number="CS24-203")
        s_other = Student(user_id=s_other_u.id, institutional_id="STU-204", roll_number="CS24-204")
        db.session.add_all([t1, t2, s1, s2, s_inactive, s_other])
        db.session.flush()

        db.session.add_all(
            [
                StudentEnrollment(student_id=s1.id, class_id=cls_a.id, term_id=term.id, status="active"),
                StudentEnrollment(student_id=s2.id, class_id=cls_a.id, term_id=term.id, status="active"),
                StudentEnrollment(student_id=s_inactive.id, class_id=cls_a.id, term_id=term.id, status="active"),
                StudentEnrollment(student_id=s_other.id, class_id=cls_b.id, term_id=term.id, status="active"),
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
        db.session.add(slot_a)
        db.session.flush()

        qr_s1 = issue_student_qr(s1.id, actor_user_id=admin_u.id, return_credential=True)
        qr_s2 = issue_student_qr(s2.id, actor_user_id=admin_u.id, return_credential=True)
        qr_inactive = issue_student_qr(s_inactive.id, actor_user_id=admin_u.id, return_credential=True)
        qr_other = issue_student_qr(s_other.id, actor_user_id=admin_u.id, return_credential=True)
        revoke_student_qr(s2.id, actor_user_id=admin_u.id, reason="Lost card")

        db.session.commit()
        data = {
            "app": app,
            "slot_a_id": slot_a.id,
            "s1_id": s1.id,
            "qr_s1": qr_s1["rawCredential"],
            "qr_revoked": qr_s2["rawCredential"],
            "qr_inactive": qr_inactive["rawCredential"],
            "qr_other": qr_other["rawCredential"],
        }
        db.session.remove()
        return data


@pytest.fixture()
def qr_env():
    login_rate_limiter.clear_all()
    scan_rate_limiter.clear_all()
    scan_failure_rate_limiter.clear_all()
    app = create_app("testing")
    return _seed_qr_env(app)


def _login_and_start_session(app, slot_id: int, email: str = "t1@college.edu"):
    client = app.test_client()
    login_resp = client.post(
        "/api/v1/auth/login", json={"userId": email, "password": "TeacherPass123!"}
    )
    assert login_resp.status_code == 200
    csrf = login_resp.get_json()["csrfToken"]
    headers = {"X-CSRF-Token": csrf}

    ses_resp = client.post(
        "/api/v1/teacher/sessions",
        headers=headers,
        json={"timetableEntryId": slot_id, "sessionDate": "2026-12-14"},
    )
    assert ses_resp.status_code == 201
    ses_id = ses_resp.get_json()["item"]["id"]

    act_resp = client.post(f"/api/v1/teacher/sessions/{ses_id}/activate", headers=headers)
    assert act_resp.status_code == 200
    return client, headers, ses_id


def test_qr_scan_validation_rejection_cases(qr_env):
    app = qr_env["app"]
    client, headers, ses_id = _login_and_start_session(app, qr_env["slot_a_id"])

    # 1. Valid QR marks student Present
    ok = client.post(
        f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
        headers=headers,
        json={"qrCredential": qr_env["qr_s1"]},
    )
    assert ok.status_code == 200
    assert ok.get_json()["attendanceStatus"] == "PRESENT"
    assert ok.get_json()["duplicate"] is False

    # 2. Duplicate scan is reported as already recorded without creating a second row
    dup = client.post(
        f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
        headers=headers,
        json={"qrCredential": qr_env["qr_s1"]},
    )
    assert dup.status_code in (200, 409)
    with app.app_context():
        assert AttendanceRecord.query.filter_by(session_id=ses_id, student_id=qr_env["s1_id"]).count() == 1

    # 3. Invalid (empty) QR rejected
    empty_resp = client.post(
        f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
        headers=headers,
        json={"qrCredential": "   "},
    )
    assert empty_resp.status_code == 422

    # 4. Unknown QR rejected
    unknown_resp = client.post(
        f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
        headers=headers,
        json={"qrCredential": "sc_qr_unknown_nonexistent_token"},
    )
    assert unknown_resp.status_code in (400, 404, 422)

    # 5. Revoked QR rejected
    revoked_resp = client.post(
        f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
        headers=headers,
        json={"qrCredential": qr_env["qr_revoked"]},
    )
    assert revoked_resp.status_code in (403, 404, 422)

    # 6. Inactive student rejected
    inactive_resp = client.post(
        f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
        headers=headers,
        json={"qrCredential": qr_env["qr_inactive"]},
    )
    assert inactive_resp.status_code == 403

    # 7. Wrong-class student rejected
    wrong_cls_resp = client.post(
        f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
        headers=headers,
        json={"qrCredential": qr_env["qr_other"]},
    )
    assert wrong_cls_resp.status_code in (403, 422)

    # 8. Unauthorized teacher scan rejected
    c2 = app.test_client()
    csrf2 = c2.post(
        "/api/v1/auth/login", json={"userId": "t2@college.edu", "password": "TeacherPass123!"}
    ).get_json()["csrfToken"]
    unauth_resp = c2.post(
        f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
        headers={"X-CSRF-Token": csrf2},
        json={"qrCredential": qr_env["qr_s1"]},
    )
    assert unauth_resp.status_code == 403

    # 9. Closed session rejects scans
    close_resp = client.post(f"/api/v1/teacher/sessions/{ses_id}/close", headers=headers)
    assert close_resp.status_code == 200
    closed_scan = client.post(
        f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
        headers=headers,
        json={"qrCredential": qr_env["qr_s1"]},
    )
    assert closed_scan.status_code in (409, 422)


def test_concurrent_duplicate_scans_create_only_one_record(tmp_path, monkeypatch):
    login_rate_limiter.clear_all()
    scan_rate_limiter.clear_all()
    scan_failure_rate_limiter.clear_all()

    db_file = tmp_path / "concurrent_qr.db"
    monkeypatch.setattr(
        TestingConfig,
        "SQLALCHEMY_DATABASE_URI",
        f"sqlite:///{db_file.as_posix()}?check_same_thread=False",
    )

    app = create_app("testing")
    env = _seed_qr_env(app)

    client, headers, ses_id = _login_and_start_session(app, env["slot_a_id"])
    cookies = client.get_cookie("session")
    csrf_cookie = client.get_cookie("sc_csrf_token")
    assert cookies is not None and csrf_cookie is not None

    barrier = threading.Barrier(2)

    def _worker():
        worker_client = app.test_client()
        worker_client.set_cookie("session", cookies.value)
        worker_client.set_cookie("sc_csrf_token", csrf_cookie.value)
        barrier.wait(timeout=5)
        resp = worker_client.post(
            f"/api/v1/teacher/attendance-sessions/{ses_id}/scans",
            headers=headers,
            json={"qrCredential": env["qr_s1"]},
        )
        return resp.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(lambda _: _worker(), range(2)))

    assert all(code in (200, 409) for code in statuses)
    with app.app_context():
        count = AttendanceRecord.query.filter_by(session_id=ses_id, student_id=env["s1_id"]).count()
        assert count == 1
