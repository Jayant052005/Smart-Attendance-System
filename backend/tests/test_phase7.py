"""Tests for Phase 7: Student QR attendance scanning, validations, duplicate prevention, and security."""

import pytest

from app import create_app
from app.extensions import db
from app.models.attendance import AttendanceRecord
from app.models.security import AuditLog, StudentQRIdentifier
from app.models.user import User
from app.qr.services import derive_qr_credential
from app.security.rate_limit import login_rate_limiter


@pytest.fixture()
def phase7_ctx():
    login_rate_limiter.clear_all()
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        admin_user = User(email="admin@college.edu", role="admin", full_name="Super Admin")
        admin_user.set_password("AdminPass123!")
        db.session.add(admin_user)
        db.session.commit()

    yield {"app": app}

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


def _active_qr_token_for(app, student_id: int) -> str:
    with app.app_context():
        row = StudentQRIdentifier.query.filter_by(student_id=student_id, revoked_at=None).first()
        assert row is not None
        return derive_qr_credential(student_id, row.id, row.issued_at)


def _setup_environment(app):
    admin = app.test_client()
    csrf = _login(admin, "admin@college.edu", "AdminPass123!")
    headers = {"X-CSRF-Token": csrf}

    dept_id = _json(
        admin.post("/api/v1/admin/departments", headers=headers, json={"name": "CSE", "code": "CSE"})
    )["item"]["id"]
    prog_id = _json(
        admin.post(
            "/api/v1/admin/programs",
            headers=headers,
            json={"name": "B.Tech CSE", "code": "BTCSE", "departmentId": dept_id},
        )
    )["item"]["id"]
    term_id = _json(
        admin.post(
            "/api/v1/admin/terms",
            headers=headers,
            json={
                "name": "Semester 4",
                "academicYear": "2026-27",
                "semesterNumber": 4,
                "startsOn": "2026-07-01",
                "endsOn": "2026-12-31",
            },
        )
    )["item"]["id"]
    cls_a_id = _json(
        admin.post(
            "/api/v1/admin/classes",
            headers=headers,
            json={"name": "CSE-4-A", "section": "A", "departmentId": dept_id, "programId": prog_id, "termId": term_id},
        )
    )["item"]["id"]
    cls_b_id = _json(
        admin.post(
            "/api/v1/admin/classes",
            headers=headers,
            json={"name": "CSE-4-B", "section": "B", "departmentId": dept_id, "programId": prog_id, "termId": term_id},
        )
    )["item"]["id"]
    subj_id = _json(
        admin.post(
            "/api/v1/admin/subjects",
            headers=headers,
            json={"code": "CS401", "name": "Algorithms", "programId": prog_id, "termId": term_id, "credits": 4},
        )
    )["item"]["id"]

    t1_id = _json(
        admin.post(
            "/api/v1/admin/teachers",
            headers=headers,
            json={
                "name": "Prof. Meera",
                "email": "meera@college.edu",
                "employeeCode": "FAC-01",
                "departmentId": dept_id,
                "password": "TeacherPass123!",
            },
        )
    )["item"]["id"]
    _json(
        admin.post(
            "/api/v1/admin/teachers",
            headers=headers,
            json={
                "name": "Prof. Karan",
                "email": "karan@college.edu",
                "employeeCode": "FAC-02",
                "departmentId": dept_id,
                "password": "TeacherPass123!",
            },
        )
    )
    _json(
        admin.post(
            "/api/v1/admin/assignments",
            headers=headers,
            json={"teacherId": t1_id, "classId": cls_a_id, "subjectId": subj_id},
        )
    )
    tt_id = _json(
        admin.post(
            "/api/v1/admin/timetable",
            headers=headers,
            json={
                "classId": cls_a_id,
                "subjectId": subj_id,
                "teacherId": t1_id,
                "day": "Monday",
                "startTime": "09:00",
                "endTime": "09:55",
                "room": "302",
            },
        )
    )["item"]["id"]

    stu_a1_id = _json(
        admin.post(
            "/api/v1/admin/students",
            headers=headers,
            json={
                "name": "Rahul Kumar",
                "rollNumber": "CS-01",
                "email": "rahul@college.edu",
                "classId": cls_a_id,
                "password": "StudentPass123!",
            },
        )
    )["item"]["id"]
    stu_a2_id = _json(
        admin.post(
            "/api/v1/admin/students",
            headers=headers,
            json={
                "name": "Sneha Verma",
                "rollNumber": "CS-02",
                "email": "sneha@college.edu",
                "classId": cls_a_id,
                "password": "StudentPass123!",
            },
        )
    )["item"]["id"]
    stu_b1_id = _json(
        admin.post(
            "/api/v1/admin/students",
            headers=headers,
            json={
                "name": "Amit Singh",
                "rollNumber": "CS-B01",
                "email": "amit@college.edu",
                "classId": cls_b_id,
                "password": "StudentPass123!",
            },
        )
    )["item"]["id"]

    # Create a scheduled session for Monday 2026-12-14
    session_id = _json(
        admin.post(
            "/api/v1/admin/sessions",
            headers=headers,
            json={"timetableEntryId": tt_id, "sessionDate": "2026-12-14"},
        )
    )["item"]["id"]

    return {
        "admin": admin,
        "admin_headers": headers,
        "cls_a_id": cls_a_id,
        "cls_b_id": cls_b_id,
        "tt_id": tt_id,
        "session_id": session_id,
        "stu_a1_id": stu_a1_id,
        "stu_a2_id": stu_a2_id,
        "stu_b1_id": stu_b1_id,
    }


def test_qr_scan_happy_path_duplicate_prevention_and_safe_response(phase7_ctx):
    app = phase7_ctx["app"]
    ctx = _setup_environment(app)

    # Confirm no legacy teacher-generated QR routes remain
    rules = {r.rule for r in app.url_map.iter_rules()}
    assert not any("generate-qr" in rule or "session_qr" in rule for rule in rules)

    t1 = app.test_client()
    t1_csrf = _login(t1, "meera@college.edu", "TeacherPass123!")
    t1_headers = {"X-CSRF-Token": t1_csrf}

    token_a1 = _active_qr_token_for(app, ctx["stu_a1_id"])
    token_a2 = _active_qr_token_for(app, ctx["stu_a2_id"])

    # Session must be active before scanning
    inactive_resp = t1.post(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
        headers=t1_headers,
        json={"qrCredential": token_a1},
    )
    assert inactive_resp.status_code == 409
    assert _json(inactive_resp)["code"] == "SESSION_NOT_ACTIVE"

    # Activate session
    assert t1.post(f"/api/v1/teacher/sessions/{ctx['session_id']}/activate", headers=t1_headers).status_code == 200

    # Scan via /attendance-sessions/{id}/scans ignoring spoofed studentId/classId
    scan1 = t1.post(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
        headers=t1_headers,
        json={
            "qrCredential": token_a1,
            "studentId": ctx["stu_b1_id"],
            "classId": ctx["cls_b_id"],
        },
    )
    assert scan1.status_code == 200
    body1 = _json(scan1)
    assert body1["status"] == "success"
    assert body1["matched"] is True
    assert body1["duplicate"] is False
    assert body1["attendanceStatus"] == "PRESENT"
    assert body1["studentId"] == ctx["stu_a1_id"]
    assert body1["student"]["name"] == "Rahul Kumar"
    assert body1["student"]["rollNumber"] == "CS-01"
    assert "password" not in str(body1).lower()
    assert token_a1 not in str(body1)

    # Duplicate scan rejected cleanly with 409 ATTENDANCE_ALREADY_RECORDED
    dup = t1.post(
        f"/api/v1/teacher/sessions/{ctx['session_id']}/scan",
        headers=t1_headers,
        json={"token": token_a1},
    )
    assert dup.status_code == 409
    assert _json(dup)["code"] == "ATTENDANCE_ALREADY_RECORDED"

    # Second student scans via frontend alias /teacher/sessions/{id}/scan
    scan2 = t1.post(
        f"/api/v1/teacher/sessions/{ctx['session_id']}/scan",
        headers=t1_headers,
        json={"token": token_a2},
    )
    assert scan2.status_code == 200
    assert _json(scan2)["studentId"] == ctx["stu_a2_id"]

    # Summary reflects 2/2 present via QR
    summary = _json(t1.get(f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/summary"))
    assert summary["totalEnrolled"] == 2
    assert summary["presentCount"] == 2
    assert summary["qrCount"] == 2
    assert summary["unmarkedCount"] == 0

    # Audit log never persists raw QR credential
    with app.app_context():
        rows = AttendanceRecord.query.filter_by(session_id=ctx["session_id"]).all()
        assert len(rows) == 2
        assert all(r.capture_method == "qr" and r.status == "present" for r in rows)
        audit_rows = AuditLog.query.filter_by(action="attendance.qr_scanned").all()
        assert len(audit_rows) == 2
        assert all(token_a1 not in str(a.new_values) and token_a2 not in str(a.new_values) for a in audit_rows)


def test_qr_scan_authorization_status_revocation_and_membership_checks(phase7_ctx):
    app = phase7_ctx["app"]
    ctx = _setup_environment(app)
    admin = ctx["admin"]
    admin_headers = ctx["admin_headers"]

    t1 = app.test_client()
    t1_headers = {"X-CSRF-Token": _login(t1, "meera@college.edu", "TeacherPass123!")}
    t2 = app.test_client()
    t2_headers = {"X-CSRF-Token": _login(t2, "karan@college.edu", "TeacherPass123!")}
    stu_client = app.test_client()
    stu_headers = {"X-CSRF-Token": _login(stu_client, "rahul@college.edu", "StudentPass123!")}

    assert t1.post(f"/api/v1/teacher/sessions/{ctx['session_id']}/activate", headers=t1_headers).status_code == 200

    token_a1 = _active_qr_token_for(app, ctx["stu_a1_id"])
    token_a2 = _active_qr_token_for(app, ctx["stu_a2_id"])
    token_b1 = _active_qr_token_for(app, ctx["stu_b1_id"])

    # Unassigned teacher and student roles blocked
    assert (
        t2.post(
            f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
            headers=t2_headers,
            json={"qrCredential": token_a1},
        ).status_code
        == 403
    )
    assert (
        stu_client.post(
            f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
            headers=stu_headers,
            json={"qrCredential": token_a1},
        ).status_code
        == 403
    )

    # Blank or unknown QR rejected
    assert (
        t1.post(
            f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
            headers=t1_headers,
            json={"qrCredential": "   "},
        ).status_code
        == 422
    )
    unk = t1.post(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
        headers=t1_headers,
        json={"qrCredential": "SCQR.does-not-exist"},
    )
    assert unk.status_code == 404
    assert _json(unk)["code"] == "INVALID_QR_CREDENTIAL"

    # Student from Class B cannot scan into Class A session
    wrong_cls = t1.post(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
        headers=t1_headers,
        json={"qrCredential": token_b1},
    )
    assert wrong_cls.status_code == 403
    assert _json(wrong_cls)["code"] == "STUDENT_NOT_IN_CLASS"

    # Rotated/revoked QR credential rejected; newly issued credential succeeds
    assert (
        admin.post(
            f"/api/v1/admin/students/{ctx['stu_a1_id']}/qr/rotate",
            headers=admin_headers,
            json={"reason": "Lost badge"},
        ).status_code
        == 200
    )
    revoked_resp = t1.post(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
        headers=t1_headers,
        json={"qrCredential": token_a1},
    )
    assert revoked_resp.status_code == 403
    assert _json(revoked_resp)["code"] == "QR_REVOKED"

    new_token_a1 = _active_qr_token_for(app, ctx["stu_a1_id"])
    assert (
        t1.post(
            f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
            headers=t1_headers,
            json={"qrCredential": new_token_a1},
        ).status_code
        == 200
    )

    # Deactivated student rejected even with active QR hash
    assert (
        admin.patch(
            f"/api/v1/admin/students/{ctx['stu_a2_id']}/status",
            headers=admin_headers,
            json={"isActive": False},
        ).status_code
        == 200
    )
    inactive_stu = t1.post(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
        headers=t1_headers,
        json={"qrCredential": token_a2},
    )
    assert inactive_stu.status_code == 403
    assert _json(inactive_stu)["code"] == "STUDENT_INACTIVE"

    # Closed session cannot accept late QR scans
    assert t1.post(f"/api/v1/teacher/sessions/{ctx['session_id']}/close", headers=t1_headers).status_code == 200
    closed_scan = t1.post(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
        headers=t1_headers,
        json={"qrCredential": new_token_a1},
    )
    assert closed_scan.status_code == 409
    assert _json(closed_scan)["code"] == "SESSION_NOT_ACTIVE"
