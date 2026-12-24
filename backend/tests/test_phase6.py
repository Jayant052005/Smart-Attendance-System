"""Tests for Phase 6: Attendance Sessions generation, timezone/holidays/exceptions, teacher checks, lifecycle, and history."""

import pytest

from app import create_app
from app.extensions import db
from app.models.user import User
from app.security.rate_limit import login_rate_limiter


@pytest.fixture()
def phase6_ctx():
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


def _login(client, user_id: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"userId": user_id, "password": password})
    assert resp.status_code == 200
    data = resp.get_json()
    assert data is not None
    return data["csrfToken"]


def _json(resp):
    data = resp.get_json()
    assert data is not None
    return data


def _seed_academic_and_timetable(admin_client, headers):
    dept_id = _json(
        admin_client.post("/api/v1/admin/departments", headers=headers, json={"name": "CSE", "code": "CSE"})
    )["item"]["id"]
    prog_id = _json(
        admin_client.post(
            "/api/v1/admin/programs",
            headers=headers,
            json={"name": "B.Tech CSE", "code": "BTCSE", "departmentId": dept_id},
        )
    )["item"]["id"]
    term_id = _json(
        admin_client.post(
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
    cls_id = _json(
        admin_client.post(
            "/api/v1/admin/classes",
            headers=headers,
            json={"name": "CSE-4-A", "section": "A", "departmentId": dept_id, "programId": prog_id, "termId": term_id},
        )
    )["item"]["id"]
    subj1_id = _json(
        admin_client.post(
            "/api/v1/admin/subjects",
            headers=headers,
            json={"code": "CS401", "name": "Algorithms", "programId": prog_id, "termId": term_id, "credits": 4},
        )
    )["item"]["id"]
    subj2_id = _json(
        admin_client.post(
            "/api/v1/admin/subjects",
            headers=headers,
            json={"code": "CS402", "name": "Operating Systems", "programId": prog_id, "termId": term_id, "credits": 4},
        )
    )["item"]["id"]

    t1_id = _json(
        admin_client.post(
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
    t2_id = _json(
        admin_client.post(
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
    )["item"]["id"]

    asn1_id = _json(
        admin_client.post(
            "/api/v1/admin/assignments",
            headers=headers,
            json={"teacherId": t1_id, "classId": cls_id, "subjectId": subj1_id},
        )
    )["item"]["id"]
    asn2_id = _json(
        admin_client.post(
            "/api/v1/admin/assignments",
            headers=headers,
            json={"teacherId": t1_id, "classId": cls_id, "subjectId": subj2_id},
        )
    )["item"]["id"]

    # Monday CS401, Wednesday CS401, Thursday CS402
    tt_mon = _json(
        admin_client.post(
            "/api/v1/admin/timetable",
            headers=headers,
            json={
                "classId": cls_id,
                "subjectId": subj1_id,
                "teacherId": t1_id,
                "day": "Monday",
                "startTime": "09:00",
                "endTime": "09:55",
                "room": "302",
            },
        )
    )["item"]["id"]
    tt_wed = _json(
        admin_client.post(
            "/api/v1/admin/timetable",
            headers=headers,
            json={
                "classId": cls_id,
                "subjectId": subj1_id,
                "teacherId": t1_id,
                "day": "Wednesday",
                "startTime": "10:00",
                "endTime": "10:55",
                "room": "302",
            },
        )
    )["item"]["id"]
    tt_thu = _json(
        admin_client.post(
            "/api/v1/admin/timetable",
            headers=headers,
            json={
                "classId": cls_id,
                "subjectId": subj2_id,
                "teacherId": t1_id,
                "day": "Thursday",
                "startTime": "11:00",
                "endTime": "11:55",
                "room": "304",
            },
        )
    )["item"]["id"]

    return {
        "cls_id": cls_id,
        "subj1_id": subj1_id,
        "subj2_id": subj2_id,
        "t1_id": t1_id,
        "t2_id": t2_id,
        "asn1_id": asn1_id,
        "asn2_id": asn2_id,
        "tt_mon": tt_mon,
        "tt_wed": tt_wed,
        "tt_thu": tt_thu,
    }


def test_session_generation_ist_weekends_holidays_exceptions_and_dedup(phase6_ctx):
    app = phase6_ctx["app"]
    admin = app.test_client()
    csrf = _login(admin, "admin@college.edu", "AdminPass123!")
    headers = {"X-CSRF-Token": csrf}
    seeded = _seed_academic_and_timetable(admin, headers)

    # Holiday on Wednesday 2026-12-16
    assert (
        admin.post(
            "/api/v1/admin/holidays",
            headers=headers,
            json={"date": "2026-12-16", "name": "Annual Convocation"},
        ).status_code
        == 201
    )

    # Reschedule Monday 2026-12-14 slot to Tuesday 2026-12-15 14:00-14:55
    assert (
        admin.post(
            "/api/v1/admin/timetable-exceptions",
            headers=headers,
            json={
                "timetableEntryId": seeded["tt_mon"],
                "exceptionDate": "2026-12-14",
                "exceptionType": "rescheduled",
                "replacementDate": "2026-12-15",
                "replacementStartsAt": "14:00",
                "replacementEndsAt": "14:55",
                "reason": "Faculty seminar",
            },
        ).status_code
        == 201
    )

    # Cancel Thursday 2026-12-17 slot via exception
    assert (
        admin.post(
            "/api/v1/admin/timetable-exceptions",
            headers=headers,
            json={
                "timetableEntryId": seeded["tt_thu"],
                "exceptionDate": "2026-12-17",
                "exceptionType": "cancelled",
                "reason": "Lab maintenance",
            },
        ).status_code
        == 201
    )

    # Extra class on Saturday 2026-12-19 (weekend override)
    assert (
        admin.post(
            "/api/v1/admin/timetable-exceptions",
            headers=headers,
            json={
                "timetableEntryId": seeded["tt_thu"],
                "exceptionDate": "2026-12-19",
                "exceptionType": "extra_class",
                "replacementStartsAt": "10:00",
                "replacementEndsAt": "11:00",
                "reason": "Revision class",
            },
        ).status_code
        == 201
    )

    # Generate for Mon 2026-12-14 .. Sun 2026-12-20
    gen_resp = admin.post(
        "/api/v1/admin/sessions/generate",
        headers=headers,
        json={"startDate": "2026-12-14", "endDate": "2026-12-20"},
    )
    assert gen_resp.status_code == 200
    gen_data = _json(gen_resp)

    assert gen_data["timezone"] == "Asia/Kolkata"
    assert gen_data["createdCount"] == 3  # Tue rescheduled, Thu cancelled, Sat extra_class
    assert len(gen_data["skippedHolidays"]) == 1
    assert gen_data["skippedHolidays"][0]["date"] == "2026-12-16"
    assert gen_data["skippedWeekends"] == ["2026-12-19", "2026-12-20"]

    by_date = {item["sessionDate"]: item for item in gen_data["items"]}
    assert "2026-12-14" not in by_date  # moved to 2026-12-15
    assert "2026-12-16" not in by_date  # holiday skipped

    tue = by_date["2026-12-15"]
    assert tue["status"] == "scheduled"
    assert tue["startTime"] == "14:00"
    assert tue["endTime"] == "14:55"
    assert tue["startsAt"].endswith("+05:30")

    thu = by_date["2026-12-17"]
    assert thu["status"] == "cancelled"
    assert thu["notConductedReason"] == "Lab maintenance"

    sat = by_date["2026-12-19"]
    assert sat["status"] == "scheduled"
    assert sat["startTime"] == "10:00"
    assert sat["endTime"] == "11:00"

    # Re-running generation must prevent duplicates
    regen_resp = admin.post(
        "/api/v1/admin/sessions/generate",
        headers=headers,
        json={"startDate": "2026-12-14", "endDate": "2026-12-20"},
    )
    assert regen_resp.status_code == 200
    regen_data = _json(regen_resp)
    assert regen_data["createdCount"] == 0
    assert regen_data["skippedExisting"] == 3


def test_session_creation_teacher_validation_lifecycle_and_history(phase6_ctx):
    app = phase6_ctx["app"]
    admin = app.test_client()
    admin_csrf = _login(admin, "admin@college.edu", "AdminPass123!")
    admin_headers = {"X-CSRF-Token": admin_csrf}
    seeded = _seed_academic_and_timetable(admin, admin_headers)

    # Holiday blocks manual creation
    assert (
        admin.post(
            "/api/v1/admin/holidays",
            headers=admin_headers,
            json={"date": "2026-12-23", "name": "Campus Day"},
        ).status_code
        == 201
    )
    assert (
        admin.post(
            "/api/v1/admin/sessions",
            headers=admin_headers,
            json={"timetableEntryId": seeded["tt_wed"], "sessionDate": "2026-12-23"},
        ).status_code
        == 422
    )

    # Teacher 2 cannot create or access Teacher 1's sessions
    t2_client = app.test_client()
    t2_csrf = _login(t2_client, "karan@college.edu", "TeacherPass123!")
    t2_headers = {"X-CSRF-Token": t2_csrf}
    assert (
        t2_client.post(
            "/api/v1/teacher/sessions",
            headers=t2_headers,
            json={"timetableEntryId": seeded["tt_mon"], "sessionDate": "2026-12-21"},
        ).status_code
        == 403
    )

    # Teacher 1 creates two sessions (Mon 2026-12-21 and Thu 2026-12-24) and admin creates Wed 2026-12-30
    t1_client = app.test_client()
    t1_csrf = _login(t1_client, "meera@college.edu", "TeacherPass123!")
    t1_headers = {"X-CSRF-Token": t1_csrf}

    s_mon_resp = t1_client.post(
        "/api/v1/teacher/sessions",
        headers=t1_headers,
        json={"timetableEntryId": seeded["tt_mon"], "sessionDate": "2026-12-21"},
    )
    assert s_mon_resp.status_code == 201
    s_mon_id = _json(s_mon_resp)["item"]["id"]

    # Duplicate manual creation fails with 409
    assert (
        t1_client.post(
            "/api/v1/teacher/sessions",
            headers=t1_headers,
            json={"timetableEntryId": seeded["tt_mon"], "sessionDate": "2026-12-21"},
        ).status_code
        == 409
    )

    # Teacher 2 cannot view or activate Teacher 1's session
    assert t2_client.get(f"/api/v1/teacher/sessions/{s_mon_id}").status_code == 403
    assert t2_client.post(f"/api/v1/teacher/sessions/{s_mon_id}/activate", headers=t2_headers).status_code == 403

    # Activate -> Close lifecycle
    act_resp = t1_client.post(f"/api/v1/teacher/sessions/{s_mon_id}/activate", headers=t1_headers)
    assert act_resp.status_code == 200
    act_data = _json(act_resp)
    assert act_data["item"]["status"] == "active"
    assert act_data["sessionState"] == "in-progress"
    assert act_data["item"]["openedAt"] is not None

    # Double activation blocked
    assert t1_client.post(f"/api/v1/teacher/sessions/{s_mon_id}/activate", headers=t1_headers).status_code == 409

    close_resp = t1_client.post(f"/api/v1/teacher/sessions/{s_mon_id}/close", headers=t1_headers)
    assert close_resp.status_code == 200
    close_data = _json(close_resp)
    assert close_data["item"]["status"] == "conducted"
    assert close_data["sessionState"] == "submitted"
    assert close_data["item"]["submittedAt"] is not None

    # Closed session cannot be re-opened, cancelled, or marked not_conducted
    assert t1_client.post(f"/api/v1/teacher/sessions/{s_mon_id}/activate", headers=t1_headers).status_code == 409
    assert (
        t1_client.post(
            f"/api/v1/teacher/sessions/{s_mon_id}/not-conducted",
            headers=t1_headers,
            json={"reason": "Late change"},
        ).status_code
        == 409
    )

    # Not-conducted requires non-empty reason
    s_thu_id = _json(
        t1_client.post(
            "/api/v1/teacher/sessions",
            headers=t1_headers,
            json={"timetableEntryId": seeded["tt_thu"], "sessionDate": "2026-12-24"},
        )
    )["item"]["id"]
    assert (
        t1_client.post(
            f"/api/v1/teacher/sessions/{s_thu_id}/not-conducted",
            headers=t1_headers,
            json={"reason": "   "},
        ).status_code
        == 422
    )
    nc_resp = t1_client.post(
        f"/api/v1/teacher/sessions/{s_thu_id}/not-conducted",
        headers=t1_headers,
        json={"reason": "Power outage"},
    )
    assert nc_resp.status_code == 200
    nc_data = _json(nc_resp)
    assert nc_data["item"]["status"] == "not_conducted"
    assert nc_data["sessionState"] == "not-conducted"
    assert nc_data["notConductedReason"] == "Power outage"

    # Admin creates future session for Mon 2026-12-28, then revokes teacher's assignment for CS401
    s_future_id = _json(
        admin.post(
            "/api/v1/admin/sessions",
            headers=admin_headers,
            json={"timetableEntryId": seeded["tt_mon"], "sessionDate": "2026-12-28"},
        )
    )["item"]["id"]
    assert admin.delete(f"/api/v1/admin/assignments/{seeded['asn1_id']}", headers=admin_headers).status_code == 200

    # Teacher 1 cannot activate the session after assignment deactivation
    assert t1_client.post(f"/api/v1/teacher/sessions/{s_future_id}/activate", headers=t1_headers).status_code == 403

    # Admin cancels future session
    cancel_resp = admin.post(
        f"/api/v1/admin/sessions/{s_future_id}/cancel",
        headers=admin_headers,
        json={"reason": "Schedule revised"},
    )
    assert cancel_resp.status_code == 200
    assert _json(cancel_resp)["item"]["status"] == "cancelled"

    # Historical sessions and full audit trail remain intact
    hist_resp = t1_client.get("/api/v1/teacher/sessions?includeHistory=true")
    assert hist_resp.status_code == 200
    items = _json(hist_resp)["items"]
    assert {s_mon_id, s_thu_id, s_future_id}.issubset({item["id"] for item in items})

    detail = _json(admin.get(f"/api/v1/admin/sessions/{s_mon_id}"))["item"]
    actions = [h["action"] for h in detail["history"]]
    assert actions == ["session.created", "session.activated", "session.closed"]
