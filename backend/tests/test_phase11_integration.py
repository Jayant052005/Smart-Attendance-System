"""Phase 11 end-to-end integration tests: migrations, pagination, all roles, QR + manual attendance, reports, and history."""

from datetime import date
from pathlib import Path
import subprocess
import sys

import pytest

from app import create_app
from app.extensions import db
from app.models.security import StudentQRIdentifier
from app.models.user import User
from app.qr.services import derive_qr_credential
from app.security.rate_limit import clear_all_rate_limiters


@pytest.fixture()
def phase11_ctx():
    clear_all_rate_limiters()
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        admin_user = User(email="admin@college.edu", role="admin", full_name="Super Admin")
        admin_user.set_password("AdminPass123!")
        db.session.add(admin_user)
        db.session.commit()

    yield {"app": app}

    clear_all_rate_limiters()
    with app.app_context():
        db.session.remove()
        db.drop_all()


def _json(resp):
    data = resp.get_json()
    assert data is not None
    return data


def _login(client, user_id: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"userId": user_id, "password": password})
    assert resp.status_code == 200
    return _json(resp)["csrfToken"]


def test_clean_alembic_migration_upgrade_head(tmp_path):
    backend_dir = Path(__file__).resolve().parent.parent
    db_file = tmp_path / "clean_mig.db"
    env = dict(**__import__("os").environ)
    env["DATABASE_URL"] = f"sqlite:///{db_file.as_posix()}"
    env["FLASK_APP"] = "run.py"

    proc = subprocess.run(
        [sys.executable, "-m", "flask", "db", "upgrade", "head"],
        cwd=str(backend_dir),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout

    # Verify alembic created all 18 application tables plus alembic_version
    import sqlite3

    with sqlite3.connect(db_file) as conn:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
    expected = {
        "alembic_version",
        "users",
        "departments",
        "programs",
        "academic_terms",
        "classes",
        "students",
        "teachers",
        "subjects",
        "student_enrollments",
        "teacher_assignments",
        "timetable_entries",
        "holidays",
        "timetable_exceptions",
        "class_sessions",
        "attendance_records",
        "attendance_corrections",
        "student_qr_identifiers",
        "audit_logs",
        "notifications",
    }
    assert expected.issubset(tables)


def test_pagination_filtering_and_end_to_end_multi_role_lifecycle(phase11_ctx):
    app = phase11_ctx["app"]
    admin = app.test_client()
    admin_headers = {"X-CSRF-Token": _login(admin, "admin@college.edu", "AdminPass123!")}

    # Weekend policy + Academic structure
    wp = admin.put("/api/v1/admin/weekend-policy", headers=admin_headers, json={"saturdayOff": True, "sundayOff": True})
    assert wp.status_code == 200
    hols = _json(admin.get("/api/v1/admin/holidays"))
    assert hols["weekendSettings"] == {"saturdayOff": True, "sundayOff": True}

    d1 = _json(admin.post("/api/v1/admin/departments", headers=admin_headers, json={"name": "Computer Science", "code": "CSE"}))["item"]["id"]
    _json(admin.post("/api/v1/admin/departments", headers=admin_headers, json={"name": "Electronics", "code": "ECE"}))
    _json(admin.post("/api/v1/admin/departments", headers=admin_headers, json={"name": "Mechanical", "code": "ME"}))

    # Pagination & search across list endpoints
    dept_page1 = _json(admin.get("/api/v1/admin/departments?page=1&perPage=2"))
    assert dept_page1["total"] == 3 and len(dept_page1["items"]) == 2 and dept_page1["totalPages"] == 2
    dept_page2 = _json(admin.get("/api/v1/admin/departments?page=2&perPage=2"))
    assert len(dept_page2["items"]) == 1
    dept_search = _json(admin.get("/api/v1/admin/departments?q=elec"))
    assert dept_search["total"] == 1 and dept_search["items"][0]["code"] == "ECE"
    assert admin.get("/api/v1/admin/departments?page=0").status_code == 422

    prog_id = _json(admin.post("/api/v1/admin/programs", headers=admin_headers, json={"name": "B.Tech CSE", "code": "BTCSE", "departmentId": d1}))["item"]["id"]
    term_id = _json(admin.post("/api/v1/admin/semesters", headers=admin_headers, json={"name": "Semester 4", "academicYear": "2026-27", "semesterNumber": 4, "startsOn": "2026-07-01", "endsOn": "2026-12-31"}))["item"]["id"]
    cls_a_id = _json(admin.post("/api/v1/admin/classes", headers=admin_headers, json={"name": "CSE-4-A", "section": "A", "departmentId": d1, "programId": prog_id, "termId": term_id}))["item"]["id"]
    cls_b_id = _json(admin.post("/api/v1/admin/classes", headers=admin_headers, json={"name": "CSE-4-B", "section": "B", "departmentId": d1, "programId": prog_id, "termId": term_id}))["item"]["id"]
    subj_id = _json(admin.post("/api/v1/admin/subjects", headers=admin_headers, json={"code": "CS401", "name": "Algorithms", "programId": prog_id, "termId": term_id}))["item"]["id"]

    t1_id = _json(admin.post("/api/v1/admin/teachers", headers=admin_headers, json={"name": "Prof. Meera", "email": "meera@college.edu", "employeeCode": "FAC-01", "departmentId": d1, "password": "TeacherPass123!"}))["item"]["id"]
    _json(admin.post("/api/v1/admin/assignments", headers=admin_headers, json={"teacherId": t1_id, "classId": cls_a_id, "subjectId": subj_id}))
    tt_id = _json(admin.post("/api/v1/admin/timetable", headers=admin_headers, json={"classId": cls_a_id, "subjectId": subj_id, "teacherId": t1_id, "day": "Monday", "startTime": "09:00", "endTime": "09:55", "room": "301"}))["item"]["id"]

    stu1_id = _json(admin.post("/api/v1/admin/students", headers=admin_headers, json={"name": "Rahul Kumar", "rollNumber": "CS-01", "email": "rahul@college.edu", "classId": cls_a_id, "password": "StudentPass123!"}))["item"]["id"]
    stu2_id = _json(admin.post("/api/v1/admin/students", headers=admin_headers, json={"name": "Sneha Verma", "rollNumber": "CS-02", "email": "sneha@college.edu", "classId": cls_a_id, "password": "StudentPass123!"}))["item"]["id"]

    with app.app_context():
        from app.models.enrollment import StudentEnrollment

        for enr in StudentEnrollment.query.all():
            enr.enrolled_on = date(2026, 7, 1)
        qr_row = StudentQRIdentifier.query.filter_by(student_id=stu1_id, revoked_at=None).first()
        assert qr_row is not None
        stu1_qr = derive_qr_credential(stu1_id, qr_row.id, qr_row.issued_at)
        db.session.commit()

    # Generate session for Monday 2026-12-14
    gen = _json(admin.post("/api/v1/admin/sessions/generate", headers=admin_headers, json={"date": "2026-12-14"}))
    assert gen["createdCount"] == 1
    session_id = gen["items"][0]["id"]

    # Teacher dashboard, timetable, profile, activate session, QR scan stu1, manual stu2, close & correct stu2
    t1 = app.test_client()
    t1_headers = {"X-CSRF-Token": _login(t1, "meera@college.edu", "TeacherPass123!")}
    t_dash = _json(t1.get("/api/v1/teacher/dashboard"))
    assert len(t_dash["assignedSessions"]) == 1
    assert "Monday" in _json(t1.get("/api/v1/teacher/timetable"))["weeklyTimetable"]
    assert _json(t1.put("/api/v1/teacher/profile", headers=t1_headers, json={"phone": "9998887776"}))["profile"]["phone"] == "9998887776"

    assert t1.post(f"/api/v1/teacher/sessions/{session_id}/activate", headers=t1_headers).status_code == 200
    assert t1.post(f"/api/v1/teacher/sessions/{session_id}/scan", headers=t1_headers, json={"token": stu1_qr}).status_code == 200
    assert (
        t1.post(
            f"/api/v1/teacher/sessions/{session_id}/attendance",
            headers=t1_headers,
            json={"records": [{"studentId": stu2_id, "status": "absent"}], "finalize": True},
        ).status_code
        == 200
    )
    assert (
        t1.post(
            f"/api/v1/teacher/sessions/{session_id}/corrections",
            headers=t1_headers,
            json={"studentId": stu2_id, "status": "present", "reason": "Verified late entry"},
        ).status_code
        == 201
    )

    # Transfer stu1 to Class B; historical Class A attendance record must stay intact!
    assert (
        admin.post(
            f"/api/v1/admin/students/{stu1_id}/transfer",
            headers=admin_headers,
            json={"classId": cls_b_id, "reason": "Section rebalance"},
        ).status_code
        == 200
    )

    stu1 = app.test_client()
    stu1_headers = {"X-CSRF-Token": _login(stu1, "rahul@college.edu", "StudentPass123!")}
    s_dash = _json(stu1.get("/api/v1/student/dashboard"))
    assert s_dash["summary"]["conducted"] == 1 and s_dash["summary"]["present"] == 1 and s_dash["summary"]["percentage"] == 100.0
    assert _json(stu1.put("/api/v1/student/profile", headers=stu1_headers, json={"phone": "9112233445"}))["profile"]["phone"] == "9112233445"
    assert _json(stu1.get("/api/v1/student/me/qr"))["status"] == "active"

    # Admin overview, reports, exports, and audit log pagination match full history
    overview = _json(admin.get("/api/v1/admin/dashboard"))
    assert overview["summary"]["conductedSessions"] == 1
    assert overview["summary"]["overallAttendancePct"] == 100.0
    assert admin.get("/api/v1/admin/reports/export?format=xlsx").status_code == 200
    assert admin.get("/api/v1/admin/reports/export?format=pdf").status_code == 200
    assert _json(admin.get("/api/v1/admin/audit-logs?perPage=5"))["total"] >= 5
