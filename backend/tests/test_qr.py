"""Tests for Phase 4: QR Identity Generation, Retrieval, Revocation, Rotation & Backfill."""

from datetime import date
import pytest
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.extensions import db
from app.models.academic import AcademicClass, AcademicTerm, Department, Program
from app.models.profiles import Student
from app.models.security import AuditLog, StudentQRIdentifier
from app.models.user import User
from app.qr.services import (
    backfill_missing_student_qrs,
    derive_qr_credential,
    hash_qr_credential,
    issue_student_qr,
    resolve_active_qr_credential,
)
from app.security.rate_limit import login_rate_limiter


@pytest.fixture()
def qr_ctx():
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
        db.session.add(cls_a)

        admin_user = User(email="admin@college.edu", role="admin", full_name="Super Admin")
        admin_user.set_password("AdminPass123!")
        teacher_user = User(email="teacher@college.edu", role="teacher", full_name="Prof. Meera")
        teacher_user.set_password("TeacherPass123!")

        legacy_user = User(email="legacy@college.edu", role="student", full_name="Legacy Student")
        legacy_user.set_password("StudentPass123!")
        db.session.add_all([admin_user, teacher_user, legacy_user])
        db.session.flush()

        legacy_stu = Student(
            user_id=legacy_user.id,
            institutional_id="LEG-001",
            roll_number="CS24-090",
        )
        db.session.add(legacy_stu)
        db.session.commit()

        ctx_data = {
            "app": app,
            "cls_a_id": cls_a.id,
            "legacy_stu_id": legacy_stu.id,
        }

    yield ctx_data

    with app.app_context():
        db.session.remove()
        db.drop_all()


def _login(client, user_id: str, password: str):
    resp = client.post("/api/v1/auth/login", json={"userId": user_id, "password": password})
    assert resp.status_code == 200
    return resp.get_json()["csrfToken"]


def test_registration_generates_hashed_qr_and_student_retrieves_own_qr(qr_ctx):
    app = qr_ctx["app"]
    admin_client = app.test_client()
    admin_csrf = _login(admin_client, "admin@college.edu", "AdminPass123!")

    reg = admin_client.post(
        "/api/v1/admin/students",
        headers={"X-CSRF-Token": admin_csrf},
        json={
            "name": "Aarav Sharma",
            "rollNumber": "CS24-001",
            "email": "aarav@college.edu",
            "classId": qr_ctx["cls_a_id"],
            "password": "StudentPass123!",
        },
    )
    assert reg.status_code == 201
    item = reg.get_json()["item"]
    assert item["qrStatus"] == "active"
    stu_id = item["id"]

    reg2 = admin_client.post(
        "/api/v1/admin/students",
        headers={"X-CSRF-Token": admin_csrf},
        json={
            "name": "Kabir Mehta",
            "rollNumber": "CS24-002",
            "email": "kabir@college.edu",
            "classId": qr_ctx["cls_a_id"],
            "password": "StudentPass123!",
        },
    )
    assert reg2.status_code == 201
    stu2_id = reg2.get_json()["item"]["id"]

    with app.app_context():
        qr_row = StudentQRIdentifier.query.filter_by(student_id=stu_id, revoked_at=None).first()
        qr_row2 = StudentQRIdentifier.query.filter_by(student_id=stu2_id, revoked_at=None).first()
        assert qr_row is not None and qr_row2 is not None
        raw_cred = derive_qr_credential(stu_id, qr_row.id, qr_row.issued_at)
        raw_cred2 = derive_qr_credential(stu2_id, qr_row2.id, qr_row2.issued_at)
        assert raw_cred.startswith("SCQR.") and len(raw_cred) >= 40
        assert raw_cred != raw_cred2
        assert qr_row.identifier_hash != qr_row2.identifier_hash
        assert "CS24-001" not in raw_cred
        assert "aarav" not in raw_cred.lower()
        assert str(stu_id) not in raw_cred or len(raw_cred) >= 40
        assert qr_row.identifier_hash == hash_qr_credential(raw_cred)
        assert len(qr_row.identifier_hash) == 64

        audit_rows = AuditLog.query.all()
        assert all(raw_cred not in str(a.new_values or "") for a in audit_rows)
        assert all(raw_cred2 not in str(a.new_values or "") for a in audit_rows)

    # Authenticated student retrieves own QR code
    stu_client = app.test_client()
    _login(stu_client, "aarav@college.edu", "StudentPass123!")
    qr_resp = stu_client.get("/api/v1/student/me/qr")
    assert qr_resp.status_code == 200
    qr_data = qr_resp.get_json()
    assert qr_data["status"] == "active"
    assert qr_data["qrCode"].startswith("data:image/png;base64,")

    # Non-student or unauthenticated access to /student/me/qr is rejected
    assert app.test_client().get("/api/v1/student/me/qr").status_code == 401
    assert admin_client.get("/api/v1/student/me/qr").status_code == 403


def test_qr_revocation_and_rotation_lifecycle(qr_ctx):
    app = qr_ctx["app"]
    admin_client = app.test_client()
    admin_csrf = _login(admin_client, "admin@college.edu", "AdminPass123!")

    reg = admin_client.post(
        "/api/v1/admin/students",
        headers={"X-CSRF-Token": admin_csrf},
        json={
            "name": "Priya Nair",
            "rollNumber": "CS24-010",
            "email": "priya@college.edu",
            "classId": qr_ctx["cls_a_id"],
            "password": "StudentPass123!",
        },
    )
    stu_id = reg.get_json()["item"]["id"]

    with app.app_context():
        first_qr = StudentQRIdentifier.query.filter_by(student_id=stu_id, revoked_at=None).first()
        first_qr_id = first_qr.id
        first_raw = derive_qr_credential(stu_id, first_qr.id, first_qr.issued_at)

    stu_client = app.test_client()
    _login(stu_client, "priya@college.edu", "StudentPass123!")
    first_png = stu_client.get("/api/v1/student/me/qr").get_json()["qrCode"]

    # Rotate QR credential
    rot = admin_client.post(
        f"/api/v1/admin/students/{stu_id}/qr/rotate",
        headers={"X-CSRF-Token": admin_csrf},
        json={"reason": "Lost ID card"},
    )
    assert rot.status_code == 200
    rot_data = rot.get_json()
    assert rot_data["status"] == "active"
    assert rot_data["previousQrId"] == first_qr_id
    assert rot_data["qrId"] != first_qr_id

    with app.app_context():
        assert resolve_active_qr_credential(first_raw) is None
        new_qr = StudentQRIdentifier.query.filter_by(student_id=stu_id, revoked_at=None).first()
        new_raw = derive_qr_credential(stu_id, new_qr.id, new_qr.issued_at)
        assert new_raw != first_raw
        resolved = resolve_active_qr_credential(new_raw)
        assert resolved is not None and resolved[1].id == stu_id

    rotated_png = stu_client.get("/api/v1/student/me/qr").get_json()["qrCode"]
    assert rotated_png != first_png

    # Revoke QR credential
    rev = admin_client.post(
        f"/api/v1/admin/students/{stu_id}/qr/revoke",
        headers={"X-CSRF-Token": admin_csrf},
        json={"reason": "Suspected sharing"},
    )
    assert rev.status_code == 200
    assert rev.get_json()["status"] == "revoked"

    with app.app_context():
        assert resolve_active_qr_credential(new_raw) is None

    after_rev = stu_client.get("/api/v1/student/me/qr").get_json()
    assert after_rev["status"] == "revoked"
    assert after_rev["qrCode"] is None

    rev_again = admin_client.post(
        f"/api/v1/admin/students/{stu_id}/qr/revoke",
        headers={"X-CSRF-Token": admin_csrf},
        json={},
    )
    assert rev_again.status_code == 404


def test_backfill_is_idempotent_and_respects_revoked_students(qr_ctx):
    app = qr_ctx["app"]
    admin_client = app.test_client()
    admin_csrf = _login(admin_client, "admin@college.edu", "AdminPass123!")
    legacy_id = qr_ctx["legacy_stu_id"]

    bf1 = admin_client.post("/api/v1/admin/students/qr/backfill", headers={"X-CSRF-Token": admin_csrf})
    assert bf1.status_code == 200
    assert bf1.get_json()["issuedCount"] == 1

    bf2 = admin_client.post("/api/v1/admin/students/qr/backfill", headers={"X-CSRF-Token": admin_csrf})
    assert bf2.status_code == 200
    assert bf2.get_json()["issuedCount"] == 0

    rev = admin_client.post(
        f"/api/v1/admin/students/{legacy_id}/qr/revoke",
        headers={"X-CSRF-Token": admin_csrf},
        json={"reason": "Revoked test"},
    )
    assert rev.status_code == 200

    with app.app_context():
        bf3 = backfill_missing_student_qrs()
        assert bf3["issuedCount"] == 0


def test_duplicate_active_qr_prevented_by_service_and_db_constraint(qr_ctx):
    app = qr_ctx["app"]
    legacy_id = qr_ctx["legacy_stu_id"]

    with app.app_context():
        issue_student_qr(legacy_id, commit=True)

        with pytest.raises(Exception) as exc_info:
            issue_student_qr(legacy_id, commit=True)
        assert getattr(exc_info.value, "status_code", None) == 409

        dup_row = StudentQRIdentifier(
            student_id=legacy_id,
            identifier_hash="f" * 64,
            revoked_at=None,
        )
        db.session.add(dup_row)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()

    teacher_client = app.test_client()
    teacher_csrf = _login(teacher_client, "teacher@college.edu", "TeacherPass123!")
    assert (
        teacher_client.post(
            f"/api/v1/admin/students/{legacy_id}/qr/rotate",
            headers={"X-CSRF-Token": teacher_csrf},
            json={},
        ).status_code
        == 403
    )
