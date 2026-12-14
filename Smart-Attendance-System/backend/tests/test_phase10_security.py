"""Tests for Phase 10: Audit logs, scan rate limiting, safe errors, QR protection, HTTPS deployment, and bypass prevention."""

import pytest

from app import create_app
from app.extensions import db
from app.models.user import User
from app.security.audit import record_audit_log
from app.security.rate_limit import clear_all_rate_limiters


@pytest.fixture()
def phase10_ctx():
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


def _seed_entities(app):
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
    cls_a_id = _json(admin.post("/api/v1/admin/classes", headers=admin_headers, json={"name": "CSE-4-A", "section": "A", "departmentId": dept_id, "programId": prog_id, "termId": term_id}))["item"]["id"]
    cls_b_id = _json(admin.post("/api/v1/admin/classes", headers=admin_headers, json={"name": "CSE-4-B", "section": "B", "departmentId": dept_id, "programId": prog_id, "termId": term_id}))["item"]["id"]
    subj_id = _json(admin.post("/api/v1/admin/subjects", headers=admin_headers, json={"code": "CS401", "name": "Algorithms", "programId": prog_id, "termId": term_id}))["item"]["id"]

    t1_id = _json(admin.post("/api/v1/admin/teachers", headers=admin_headers, json={"name": "Prof. Meera", "email": "meera@college.edu", "employeeCode": "FAC-01", "departmentId": dept_id, "password": "TeacherPass123!"}))["item"]["id"]
    _json(admin.post("/api/v1/admin/teachers", headers=admin_headers, json={"name": "Prof. Karan", "email": "karan@college.edu", "employeeCode": "FAC-02", "departmentId": dept_id, "password": "TeacherPass123!"}))
    _json(admin.post("/api/v1/admin/assignments", headers=admin_headers, json={"teacherId": t1_id, "classId": cls_a_id, "subjectId": subj_id}))
    tt_id = _json(admin.post("/api/v1/admin/timetable", headers=admin_headers, json={"classId": cls_a_id, "subjectId": subj_id, "teacherId": t1_id, "day": "Monday", "startTime": "09:00", "endTime": "09:55"}))["item"]["id"]

    stu_a_id = _json(admin.post("/api/v1/admin/students", headers=admin_headers, json={"name": "Rahul", "rollNumber": "CS-01", "email": "rahul@college.edu", "classId": cls_a_id, "password": "StudentPass123!"}))["item"]["id"]
    stu_b_id = _json(admin.post("/api/v1/admin/students", headers=admin_headers, json={"name": "Amit", "rollNumber": "CS-B01", "email": "amit@college.edu", "classId": cls_b_id, "password": "StudentPass123!"}))["item"]["id"]

    session_id = _json(admin.post("/api/v1/admin/sessions", headers=admin_headers, json={"timetableEntryId": tt_id, "sessionDate": "2026-12-14", "activate": True}))["item"]["id"]
    return {
        "admin": admin,
        "admin_headers": admin_headers,
        "cls_a_id": cls_a_id,
        "cls_b_id": cls_b_id,
        "session_id": session_id,
        "stu_a_id": stu_a_id,
        "stu_b_id": stu_b_id,
    }


def test_audit_logs_redaction_and_admin_inspection(phase10_ctx):
    app = phase10_ctx["app"]
    ctx = _seed_entities(app)

    # Nested sensitive keys are recursively redacted in AuditLog
    with app.app_context():
        entry = record_audit_log(
            actor_user_id=1,
            action="security.redaction_test",
            entity_type="test",
            new_values={
                "password": "secret-password",
                "nested": {"rawCredential": "SCQR.secret123", "identifier_hash": "abc123", "safe": "ok"},
                "items": [{"token": "csrf-val", "note": "keep"}],
            },
        )
        db.session.commit()
        assert entry.new_values["password"] == "[REDACTED]"
        assert entry.new_values["nested"]["rawCredential"] == "[REDACTED]"
        assert entry.new_values["nested"]["identifier_hash"] == "[REDACTED]"
        assert entry.new_values["nested"]["safe"] == "ok"
        assert entry.new_values["items"][0]["token"] == "[REDACTED]"
        assert entry.new_values["items"][0]["note"] == "keep"

    # Admin can inspect paginated/filtered audit logs; audit log endpoints are read-only
    logs_resp = ctx["admin"].get("/api/v1/admin/audit-logs?action=security.redaction_test")
    assert logs_resp.status_code == 200
    logs_data = _json(logs_resp)
    assert logs_data["total"] == 1
    assert logs_data["items"][0]["newValues"]["nested"]["rawCredential"] == "[REDACTED]"

    assert ctx["admin"].post("/api/v1/admin/audit-logs", headers=ctx["admin_headers"], json={}).status_code == 405

    # Non-admin blocked from audit logs
    stu = app.test_client()
    _login(stu, "rahul@college.edu", "StudentPass123!")
    assert stu.get("/api/v1/admin/audit-logs").status_code == 403


def test_scan_rate_limiting_safe_errors_and_qr_protection(phase10_ctx):
    app = phase10_ctx["app"]
    app.config["SCAN_FAILURE_RATE_LIMIT_MAX"] = 3
    app.config["SCAN_RATE_LIMIT_MAX"] = 20

    @app.get("/api/v1/_test_boom")
    def _boom():
        raise RuntimeError("DB_PASSWORD=super-secret-leak")

    ctx = _seed_entities(app)

    t1 = app.test_client()
    t1_headers = {"X-CSRF-Token": _login(t1, "meera@college.edu", "TeacherPass123!")}

    # Repeated invalid QR scans trigger 429 TOO_MANY_REQUESTS and leave sanitized audit trail
    for i in range(3):
        resp = t1.post(
            f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
            headers=t1_headers,
            json={"qrCredential": f"SCQR.invalid-{i}"},
        )
        assert resp.status_code == 404

    throttled = t1.post(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/scans",
        headers=t1_headers,
        json={"qrCredential": "SCQR.invalid-4"},
    )
    assert throttled.status_code == 429
    assert _json(throttled)["code"] == "TOO_MANY_REQUESTS"

    # Verify rejected scan audit logs never leak the submitted credential
    audit_resp = _json(ctx["admin"].get("/api/v1/admin/audit-logs?action=attendance.qr_scan_rejected"))
    assert audit_resp["total"] == 3
    assert "SCQR.invalid-" not in str(audit_resp)

    # QR credential protection headers on student own QR endpoint and no secrets on admin QR meta
    stu = app.test_client()
    _login(stu, "rahul@college.edu", "StudentPass123!")
    qr_resp = stu.get("/api/v1/student/me/qr")
    assert qr_resp.status_code == 200
    assert "no-store" in qr_resp.headers.get("Cache-Control", "")

    admin_qr = _json(ctx["admin"].get(f"/api/v1/admin/students/{ctx['stu_a_id']}/qr"))
    assert "rawCredential" not in admin_qr
    assert "qrCode" not in admin_qr
    assert "identifier_hash" not in str(admin_qr)

    # Safe error handling on unexpected exceptions (no stack trace in response body)
    app.config["PROPAGATE_EXCEPTIONS"] = False
    boom_resp = ctx["admin"].get("/api/v1/_test_boom")
    assert boom_resp.status_code == 500
    boom_data = _json(boom_resp)
    assert boom_data["code"] == "INTERNAL_SERVER_ERROR"
    assert "super-secret-leak" not in str(boom_data)
    assert "Traceback" not in str(boom_data)


def test_https_deployment_requirements_and_security_headers(monkeypatch):
    # Production fails fast with placeholder/short secrets or insecure HTTP settings
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("SECRET_KEY", "too-short")
    monkeypatch.setenv("QR_HMAC_SECRET", "also-short")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")

    monkeypatch.setenv("SECRET_KEY", "A" * 40)
    monkeypatch.setenv("QR_HMAC_SECRET", "B" * 40)
    monkeypatch.setenv("SESSION_COOKIE_SECURE", "false")
    with pytest.raises(RuntimeError, match="SESSION_COOKIE_SECURE"):
        create_app("production")

    monkeypatch.setenv("SESSION_COOKIE_SECURE", "true")
    monkeypatch.setenv("REQUIRE_HTTPS", "true")
    monkeypatch.setenv("CORS_ORIGINS", "http://insecure.example.com")
    with pytest.raises(RuntimeError, match="CORS origin"):
        create_app("production")

    # Valid production configuration boots cleanly and enforces HTTPS + security headers
    monkeypatch.setenv("CORS_ORIGINS", "https://attendance.college.edu")
    prod_app = create_app("production")
    client = prod_app.test_client()

    http_resp = client.get("/api/v1/health")
    assert http_resp.status_code == 403
    assert _json(http_resp)["code"] == "HTTPS_REQUIRED"
    assert http_resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert http_resp.headers.get("X-Frame-Options") == "DENY"

    https_resp = client.get("/api/v1/health", headers={"X-Forwarded-Proto": "https"})
    assert https_resp.status_code == 200
    assert https_resp.headers.get("Strict-Transport-Security") == "max-age=31536000; includeSubDomains"
    assert https_resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert https_resp.headers.get("X-Frame-Options") == "DENY"


def test_authorization_bypass_attempts(phase10_ctx):
    app = phase10_ctx["app"]
    ctx = _seed_entities(app)

    anon = app.test_client()
    assert anon.get("/api/v1/admin/students").status_code == 401
    assert anon.get("/api/v1/teacher/sessions").status_code == 401
    assert anon.get("/api/v1/student/me/qr").status_code == 401
    assert anon.get("/api/v1/notifications").status_code == 401

    stu_a = app.test_client()
    stu_a_csrf = _login(stu_a, "rahul@college.edu", "StudentPass123!")
    stu_a_headers = {"X-CSRF-Token": stu_a_csrf}

    # CSRF bypass blocked on authenticated writes
    assert stu_a.post("/api/v1/notifications/read-all").status_code == 403
    assert stu_a.post("/api/v1/notifications/read-all", headers={"X-CSRF-Token": "wrong"}).status_code == 403

    # Student privilege escalation attempts blocked
    assert stu_a.get("/api/v1/admin/security-status").status_code == 403
    assert stu_a.post("/api/v1/admin/sessions/generate", headers=stu_a_headers, json={}).status_code == 403
    assert stu_a.post(f"/api/v1/teacher/sessions/{ctx['session_id']}/attendance", headers=stu_a_headers, json={"records": [{"studentId": ctx["stu_a_id"], "status": "present"}]}).status_code == 403
    assert stu_a.get(f"/api/v1/student/{ctx['stu_b_id']}/auth-check").status_code == 403

    # Teacher 2 horizontal bypass attempts against Teacher 1's class/session blocked
    t2 = app.test_client()
    t2_headers = {"X-CSRF-Token": _login(t2, "karan@college.edu", "TeacherPass123!")}
    assert t2.get(f"/api/v1/teachers/me/classes/{ctx['cls_a_id']}/students").status_code == 403
    assert t2.get(f"/api/v1/teachers/me/classes/{ctx['cls_a_id']}/attendance").status_code == 403
    assert t2.get(f"/api/v1/teacher/sessions/{ctx['session_id']}/roster").status_code == 403
    assert t2.post(f"/api/v1/teacher/sessions/{ctx['session_id']}/close", headers=t2_headers).status_code == 403
    assert t2.post(
        f"/api/v1/teacher/sessions/{ctx['session_id']}/corrections",
        headers=t2_headers,
        json={"studentId": ctx["stu_a_id"], "status": "present", "reason": "Bypass"},
    ).status_code == 403
