"""Tests for Phase 8: Class roster, manual attendance submission, status validation, duplicate prevention, and correction history."""

import pytest

from app import create_app
from app.extensions import db
from app.models.attendance import AttendanceCorrection, AttendanceRecord
from app.models.security import StudentQRIdentifier
from app.models.user import User
from app.qr.services import derive_qr_credential
from app.security.rate_limit import login_rate_limiter


@pytest.fixture()
def phase8_ctx():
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
    headers = {"X-CSRF-Token": _login(admin, "admin@college.edu", "AdminPass123!")}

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
    stu_a3_id = _json(
        admin.post(
            "/api/v1/admin/students",
            headers=headers,
            json={
                "name": "Vikram Rao",
                "rollNumber": "CS-03",
                "email": "vikram@college.edu",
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

    # Deactivate stu_a3 to confirm inactive students are excluded from roster
    assert (
        admin.patch(
            f"/api/v1/admin/students/{stu_a3_id}/status",
            headers=headers,
            json={"isActive": False},
        ).status_code
        == 200
    )

    session_id = _json(
        admin.post(
            "/api/v1/admin/sessions",
            headers=headers,
            json={"timetableEntryId": tt_id, "sessionDate": "2026-12-14"},
        )
    )["item"]["id"]

    return {
        "session_id": session_id,
        "stu_a1_id": stu_a1_id,
        "stu_a2_id": stu_a2_id,
        "stu_a3_id": stu_a3_id,
        "stu_b1_id": stu_b1_id,
    }


def test_roster_manual_submission_status_validation_and_duplicate_prevention(phase8_ctx):
    app = phase8_ctx["app"]
    ctx = _setup_environment(app)

    t1 = app.test_client()
    t1_headers = {"X-CSRF-Token": _login(t1, "meera@college.edu", "TeacherPass123!")}
    t2 = app.test_client()
    t2_headers = {"X-CSRF-Token": _login(t2, "karan@college.edu", "TeacherPass123!")}

    # Unassigned teacher cannot read roster or submit manual attendance
    assert t2.get(f"/api/v1/teacher/sessions/{ctx['session_id']}/roster").status_code == 403
    assert (
        t2.put(
            f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/manual-attendance",
            headers=t2_headers,
            json={"records": [{"studentId": ctx["stu_a1_id"], "status": "present"}]},
        ).status_code
        == 403
    )

    # Cannot submit manual attendance while session is still scheduled
    not_active = t1.put(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/manual-attendance",
        headers=t1_headers,
        json={"records": [{"studentId": ctx["stu_a1_id"], "status": "present"}]},
    )
    assert not_active.status_code == 409
    assert _json(not_active)["code"] == "SESSION_NOT_ACTIVE"

    # Activate session and inspect roster (only 2 active enrolled Class A students)
    assert t1.post(f"/api/v1/teacher/sessions/{ctx['session_id']}/activate", headers=t1_headers).status_code == 200
    roster_data = _json(t1.get(f"/api/v1/teacher/sessions/{ctx['session_id']}/roster"))
    assert [r["studentId"] for r in roster_data["items"]] == [ctx["stu_a1_id"], ctx["stu_a2_id"]]
    assert all(r["status"] == "not-marked" for r in roster_data["items"])

    # Invalid attendance status rejected
    bad_status = t1.put(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/manual-attendance",
        headers=t1_headers,
        json={"records": [{"studentId": ctx["stu_a1_id"], "status": "late"}]},
    )
    assert bad_status.status_code == 422
    assert _json(bad_status)["code"] == "INVALID_ATTENDANCE_STATUS"

    # Duplicate studentId inside payload rejected atomically
    dup_payload = t1.post(
        f"/api/v1/teacher/sessions/{ctx['session_id']}/attendance",
        headers=t1_headers,
        json={
            "records": [
                {"studentId": ctx["stu_a1_id"], "status": "present"},
                {"studentId": ctx["stu_a1_id"], "status": "absent"},
            ]
        },
    )
    assert dup_payload.status_code == 409
    assert _json(dup_payload)["code"] == "ATTENDANCE_ALREADY_RECORDED"

    # Non-member student from Class B rejected
    wrong_class = t1.post(
        f"/api/v1/teacher/sessions/{ctx['session_id']}/attendance",
        headers=t1_headers,
        json={"records": [{"studentId": ctx["stu_b1_id"], "status": "present"}]},
    )
    assert wrong_class.status_code == 403
    assert _json(wrong_class)["code"] == "STUDENT_NOT_IN_CLASS"

    # Scan stu_a1 via QR first, then attempt duplicate manual record for stu_a1 -> 409
    token_a1 = _active_qr_token_for(app, ctx["stu_a1_id"])
    assert (
        t1.post(
            f"/api/v1/teacher/sessions/{ctx['session_id']}/scan",
            headers=t1_headers,
            json={"token": token_a1},
        ).status_code
        == 200
    )
    dup_against_qr = t1.post(
        f"/api/v1/teacher/sessions/{ctx['session_id']}/attendance",
        headers=t1_headers,
        json={"records": [{"studentId": ctx["stu_a1_id"], "status": "absent"}]},
    )
    assert dup_against_qr.status_code == 409
    assert _json(dup_against_qr)["code"] == "ATTENDANCE_ALREADY_RECORDED"

    # Submit remaining unmarked student stu_a2 with skipRecorded=True and finalize=True
    submit_resp = t1.post(
        f"/api/v1/teacher/sessions/{ctx['session_id']}/attendance",
        headers=t1_headers,
        json={
            "records": [
                {"studentId": ctx["stu_a1_id"], "status": "present"},
                {"studentId": ctx["stu_a2_id"], "status": "absent", "note": "Reported sick"},
            ],
            "skipRecorded": True,
            "finalize": True,
        },
    )
    assert submit_resp.status_code == 200
    submit_data = _json(submit_resp)
    assert submit_data["recordedCount"] == 1
    assert submit_data["skippedCount"] == 1
    assert submit_data["status"] == "conducted"
    assert submit_data["sessionState"] == "submitted"

    # Roster now reflects both QR and Manual capture methods
    roster_after = _json(t1.get(f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/roster"))
    by_id = {r["studentId"]: r for r in roster_after["roster"]}
    assert by_id[ctx["stu_a1_id"]]["status"] == "present"
    assert by_id[ctx["stu_a1_id"]]["captureMethod"] == "qr"
    assert by_id[ctx["stu_a2_id"]]["status"] == "absent"
    assert by_id[ctx["stu_a2_id"]]["captureMethod"] == "manual"
    assert by_id[ctx["stu_a2_id"]]["note"] == "Reported sick"


def test_attendance_correction_history_and_validations(phase8_ctx):
    app = phase8_ctx["app"]
    ctx = _setup_environment(app)

    t1 = app.test_client()
    t1_headers = {"X-CSRF-Token": _login(t1, "meera@college.edu", "TeacherPass123!")}
    t2 = app.test_client()
    t2_headers = {"X-CSRF-Token": _login(t2, "karan@college.edu", "TeacherPass123!")}

    assert t1.post(f"/api/v1/teacher/sessions/{ctx['session_id']}/activate", headers=t1_headers).status_code == 200

    # Submit stu_a1=present, stu_a2=absent and finalize session
    assert (
        t1.post(
            f"/api/v1/teacher/sessions/{ctx['session_id']}/attendance",
            headers=t1_headers,
            json={
                "records": [
                    {"studentId": ctx["stu_a1_id"], "status": "present"},
                    {"studentId": ctx["stu_a2_id"], "status": "absent"},
                ],
                "finalize": True,
            },
        ).status_code
        == 200
    )

    # Unassigned teacher cannot apply correction
    assert (
        t2.post(
            f"/api/v1/teacher/sessions/{ctx['session_id']}/corrections",
            headers=t2_headers,
            json={"studentId": ctx["stu_a2_id"], "status": "present", "reason": "Late entry"},
        ).status_code
        == 403
    )

    # Blank reason or invalid/no-op status rejected
    assert (
        t1.post(
            f"/api/v1/teacher/sessions/{ctx['session_id']}/corrections",
            headers=t1_headers,
            json={"studentId": ctx["stu_a2_id"], "status": "present", "reason": "  "},
        ).status_code
        == 422
    )
    assert (
        t1.post(
            f"/api/v1/teacher/sessions/{ctx['session_id']}/corrections",
            headers=t1_headers,
            json={"studentId": ctx["stu_a2_id"], "status": "absent", "reason": "Same"},
        ).status_code
        == 422
    )

    # Correct stu_a2 from absent -> present, then present -> absent
    c1 = t1.post(
        f"/api/v1/teacher/sessions/{ctx['session_id']}/corrections",
        headers=t1_headers,
        json={"studentId": ctx["stu_a2_id"], "status": "present", "reason": "Arrived with permission"},
    )
    assert c1.status_code == 201
    c1_data = _json(c1)["correction"]
    assert c1_data["oldStatus"] == "absent"
    assert c1_data["newStatus"] == "present"
    assert c1_data["studentRoll"] == "CS-02"
    assert c1_data["editor"] == "Prof. Meera"

    c2 = t1.post(
        f"/api/v1/teacher/attendance-sessions/{ctx['session_id']}/corrections",
        headers=t1_headers,
        json={"studentId": ctx["stu_a2_id"], "status": "absent", "reason": "Marked wrong student"},
    )
    assert c2.status_code == 201

    history = _json(t1.get(f"/api/v1/teacher/sessions/{ctx['session_id']}/corrections"))["items"]
    assert len(history) == 2
    assert [(h["oldStatus"], h["newStatus"], h["reason"]) for h in history] == [
        ("present", "absent", "Marked wrong student"),
        ("absent", "present", "Arrived with permission"),
    ]

    with app.app_context():
        rec = AttendanceRecord.query.filter_by(session_id=ctx["session_id"], student_id=ctx["stu_a2_id"]).first()
        assert rec is not None and rec.status == "absent"
        assert AttendanceCorrection.query.filter_by(attendance_record_id=rec.id).count() == 2
