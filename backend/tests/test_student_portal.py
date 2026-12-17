"""Section 4 tests: Student Portal QR retrieval, isolation, and personal attendance boundaries."""

from datetime import date
import pytest

from app import create_app
from app.extensions import db
from app.models.enrollment import StudentEnrollment
from app.models.security import StudentQRIdentifier
from app.models.user import User
from app.qr.services import derive_qr_credential
from app.security.rate_limit import clear_all_rate_limiters


@pytest.fixture()
def student_portal_ctx():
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


def test_student_portal_qr_and_attendance_isolation(student_portal_ctx):
    app = student_portal_ctx["app"]
    admin = app.test_client()
    admin_headers = {"X-CSRF-Token": _login(admin, "admin@college.edu", "AdminPass123!")}

    dept_id = _json(admin.post("/api/v1/admin/departments", headers=admin_headers, json={"name": "CSE", "code": "CSE"}))["item"]["id"]
    prog_id = _json(admin.post("/api/v1/admin/programs", headers=admin_headers, json={"name": "B.Tech CSE", "code": "BTCSE", "departmentId": dept_id}))["item"]["id"]
    term_id = _json(
        admin.post(
            "/api/v1/admin/terms",
            headers=admin_headers,
            json={"name": "Sem 4", "academicYear": "2026-27", "semesterNumber": 4, "startsOn": "2026-07-01", "endsOn": "2026-12-31"},
        )
    )["item"]["id"]
    cls_id = _json(admin.post("/api/v1/admin/classes", headers=admin_headers, json={"name": "CSE-4-A", "section": "A", "departmentId": dept_id, "programId": prog_id, "termId": term_id}))["item"]["id"]
    subj_id = _json(admin.post("/api/v1/admin/subjects", headers=admin_headers, json={"code": "CS401", "name": "Algorithms", "programId": prog_id, "termId": term_id}))["item"]["id"]

    t1_id = _json(admin.post("/api/v1/admin/teachers", headers=admin_headers, json={"name": "Prof. Meera", "email": "meera@college.edu", "employeeCode": "FAC-01", "departmentId": dept_id, "password": "TeacherPass123!"}))["item"]["id"]
    _json(admin.post("/api/v1/admin/assignments", headers=admin_headers, json={"teacherId": t1_id, "classId": cls_id, "subjectId": subj_id}))
    tt_id = _json(admin.post("/api/v1/admin/timetable", headers=admin_headers, json={"classId": cls_id, "subjectId": subj_id, "teacherId": t1_id, "day": "Monday", "startTime": "09:00", "endTime": "09:55"}))["item"]["id"]

    stu1_id = _json(admin.post("/api/v1/admin/students", headers=admin_headers, json={"name": "Rahul Kumar", "rollNumber": "CS-01", "email": "rahul@college.edu", "classId": cls_id, "password": "StudentPass123!"}))["item"]["id"]
    stu2_id = _json(admin.post("/api/v1/admin/students", headers=admin_headers, json={"name": "Sneha Verma", "rollNumber": "CS-02", "email": "sneha@college.edu", "classId": cls_id, "password": "StudentPass123!"}))["item"]["id"]

    with app.app_context():
        for enr in StudentEnrollment.query.all():
            enr.enrolled_on = date(2026, 7, 1)
        qr_row1 = StudentQRIdentifier.query.filter_by(student_id=stu1_id, revoked_at=None).first()
        assert qr_row1 is not None
        token1 = derive_qr_credential(stu1_id, qr_row1.id, qr_row1.issued_at)
        db.session.commit()

    # Record attendance: stu1 = present, stu2 = absent in conducted session
    t1 = app.test_client()
    t1_headers = {"X-CSRF-Token": _login(t1, "meera@college.edu", "TeacherPass123!")}
    sess_id = _json(t1.post("/api/v1/teacher/sessions", headers=t1_headers, json={"timetableEntryId": tt_id, "sessionDate": "2026-12-14", "activate": True}))["item"]["id"]
    assert (
        t1.post(
            f"/api/v1/teacher/sessions/{sess_id}/attendance",
            headers=t1_headers,
            json={
                "records": [
                    {"studentId": stu1_id, "status": "present"},
                    {"studentId": stu2_id, "status": "absent"},
                ],
                "finalize": True,
            },
        ).status_code
        == 200
    )

    # Authenticate both students
    stu1 = app.test_client()
    stu1_headers = {"X-CSRF-Token": _login(stu1, "rahul@college.edu", "StudentPass123!")}
    stu2 = app.test_client()
    _login(stu2, "sneha@college.edu", "StudentPass123!")

    # 1. Student retrieves own QR code
    qr1 = stu1.get("/api/v1/student/me/qr")
    qr2 = stu2.get("/api/v1/student/me/qr")
    assert qr1.status_code == 200 and qr2.status_code == 200
    assert _json(qr1)["qrCode"].startswith("data:image/png;base64,")
    assert _json(qr1)["qrCode"] != _json(qr2)["qrCode"]

    # 2. Student cannot retrieve another student's QR code
    assert stu1.get(f"/api/v1/admin/students/{stu2_id}/qr").status_code == 403
    assert stu1.get(f"/api/v1/student/{stu2_id}/auth-check").status_code == 403
    tampered_qr = stu1.get(f"/api/v1/student/me/qr?studentId={stu2_id}")
    assert tampered_qr.status_code == 200
    assert _json(tampered_qr)["qrCode"] == _json(qr1)["qrCode"]

    # 3. Student cannot submit attendance directly (QR scan, manual, or corrections)
    assert stu1.post(f"/api/v1/teacher/sessions/{sess_id}/scan", headers=stu1_headers, json={"token": token1}).status_code == 403
    assert stu1.post(f"/api/v1/teacher/attendance-sessions/{sess_id}/scans", headers=stu1_headers, json={"qrCredential": token1}).status_code == 403
    assert stu1.post(f"/api/v1/teacher/sessions/{sess_id}/attendance", headers=stu1_headers, json={"records": [{"studentId": stu1_id, "status": "present"}]}).status_code == 403
    assert stu1.put(f"/api/v1/teacher/attendance-sessions/{sess_id}/manual-attendance", headers=stu1_headers, json={"records": [{"studentId": stu1_id, "status": "present"}]}).status_code == 403
    assert stu1.post(f"/api/v1/teacher/sessions/{sess_id}/corrections", headers=stu1_headers, json={"studentId": stu1_id, "status": "present", "reason": "Self edit"}).status_code == 403

    # 4. Student views ONLY personal attendance records (even with tampered studentId param)
    att1 = _json(stu1.get(f"/api/v1/student/attendance?studentId={stu2_id}"))
    assert att1["studentId"] == stu1_id
    assert att1["summary"]["present"] == 1 and att1["summary"]["absent"] == 0
    assert att1["records"][0]["attendanceStatus"] == "present"

    att2 = _json(stu2.get("/api/v1/student/me/attendance"))
    assert att2["studentId"] == stu2_id
    assert att2["summary"]["present"] == 0 and att2["summary"]["absent"] == 1
    assert att2["records"][0]["attendanceStatus"] == "absent"

    # Student blocked from teacher/admin attendance reports
    assert stu1.get(f"/api/v1/teacher/classes/{cls_id}/attendance").status_code == 403
    assert stu1.get("/api/v1/admin/reports/students").status_code == 403
