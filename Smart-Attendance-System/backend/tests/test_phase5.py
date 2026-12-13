"""Tests for Phase 5: Academic Setup, Teacher Registration, Assignments, Timetable & Holidays."""

from datetime import date
import pytest

from app import create_app
from app.extensions import db
from app.models.user import User
from app.security.rate_limit import login_rate_limiter


@pytest.fixture()
def phase5_ctx():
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


def _login(client, user_id: str, password: str):
    resp = client.post("/api/v1/auth/login", json={"userId": user_id, "password": password})
    assert resp.status_code == 200
    return resp.get_json()["csrfToken"]


def test_academic_catalog_crud_and_validations(phase5_ctx):
    app = phase5_ctx["app"]
    client = app.test_client()
    csrf = _login(client, "admin@college.edu", "AdminPass123!")
    headers = {"X-CSRF-Token": csrf}

    # Department
    d1 = client.post("/api/v1/admin/departments", headers=headers, json={"name": "Computer Science", "code": "cs"})
    assert d1.status_code == 201
    dept_id = d1.get_json()["item"]["id"]
    assert d1.get_json()["item"]["code"] == "CS"
    assert client.post("/api/v1/admin/departments", headers=headers, json={"name": "Computer Science", "code": "CS2"}).status_code == 409

    # Program
    p1 = client.post("/api/v1/admin/programs", headers=headers, json={"name": "B.Tech CSE", "code": "btcse", "departmentId": dept_id})
    assert p1.status_code == 201
    prog_id = p1.get_json()["item"]["id"]

    # Term / Semester
    bad_term = client.post(
        "/api/v1/admin/terms",
        headers=headers,
        json={"name": "Semester 4", "academicYear": "2026-27", "startsOn": "2026-12-31", "endsOn": "2026-07-01"},
    )
    assert bad_term.status_code == 422

    t1 = client.post(
        "/api/v1/admin/terms",
        headers=headers,
        json={"name": "Semester 4", "academicYear": "2026-27", "semesterNumber": 4, "startsOn": "2026-07-01", "endsOn": "2026-12-31"},
    )
    assert t1.status_code == 201
    term_id = t1.get_json()["item"]["id"]

    # Class & Subject
    c1 = client.post(
        "/api/v1/admin/classes",
        headers=headers,
        json={"name": "CS-A", "batch": "CS-A", "section": "A", "departmentId": dept_id, "programId": prog_id, "termId": term_id, "capacity": 60},
    )
    assert c1.status_code == 201
    cls_a_id = c1.get_json()["item"]["id"]
    assert client.post("/api/v1/admin/classes", headers=headers, json={"name": "CS-A", "section": "A", "termId": term_id}).status_code == 409

    s1 = client.post(
        "/api/v1/admin/subjects",
        headers=headers,
        json={"code": "cs401", "name": "Data Structures", "programId": prog_id, "termId": term_id, "credits": 4},
    )
    assert s1.status_code == 201
    subj_id = s1.get_json()["item"]["id"]
    assert client.post("/api/v1/admin/subjects", headers=headers, json={"code": "CS401", "name": "Dup", "termId": term_id}).status_code == 409

    catalog = client.get("/api/v1/admin/academic-catalog")
    assert catalog.status_code == 200
    assert len(catalog.get_json()["classes"]) == 1
    assert catalog.get_json()["subjects"][0]["id"] == subj_id
    assert client.get(f"/api/v1/admin/classes/{cls_a_id}/students").status_code == 200


def test_teacher_assignments_scoped_access_and_timetable_conflicts(phase5_ctx):
    app = phase5_ctx["app"]
    admin = app.test_client()
    csrf = _login(admin, "admin@college.edu", "AdminPass123!")
    headers = {"X-CSRF-Token": csrf}

    # Setup department, program, term, 2 classes, 1 subject
    dept_id = admin.post("/api/v1/admin/departments", headers=headers, json={"name": "CSE", "code": "CSE"}).get_json()["item"]["id"]
    prog_id = admin.post("/api/v1/admin/programs", headers=headers, json={"name": "B.Tech CSE", "code": "BTCSE", "departmentId": dept_id}).get_json()["item"]["id"]
    term_id = admin.post("/api/v1/admin/semesters", headers=headers, json={"name": "Semester 3", "academicYear": "2026-27", "semesterNumber": 3}).get_json()["item"]["id"]
    cls_a_id = admin.post("/api/v1/admin/classes", headers=headers, json={"name": "CSE-3-A", "section": "A", "departmentId": dept_id, "programId": prog_id, "termId": term_id}).get_json()["item"]["id"]
    cls_b_id = admin.post("/api/v1/admin/classes", headers=headers, json={"name": "CSE-3-B", "section": "B", "departmentId": dept_id, "programId": prog_id, "termId": term_id}).get_json()["item"]["id"]
    subj_id = admin.post("/api/v1/admin/subjects", headers=headers, json={"code": "CS301", "name": "Algorithms", "programId": prog_id, "termId": term_id, "credits": 4}).get_json()["item"]["id"]

    # Register 2 teachers and 2 students (one in each class)
    t1 = admin.post("/api/v1/admin/teachers", headers=headers, json={"name": "Prof. Meera", "email": "meera@college.edu", "employeeCode": "FAC-01", "departmentId": dept_id, "designation": "Associate Prof", "password": "TeacherPass123!"})
    assert t1.status_code == 201
    teacher1_id = t1.get_json()["item"]["id"]
    assert admin.post("/api/v1/admin/teachers", headers=headers, json={"name": "Dup", "email": "other@college.edu", "employeeCode": "FAC-01"}).status_code == 409

    t2 = admin.post("/api/v1/admin/teachers", headers=headers, json={"name": "Prof. Karan", "email": "karan@college.edu", "employeeCode": "FAC-02", "departmentId": dept_id, "password": "TeacherPass123!"})
    teacher2_id = t2.get_json()["item"]["id"]

    s1 = admin.post("/api/v1/admin/students", headers=headers, json={"name": "Rahul", "rollNumber": "CS-01", "email": "rahul@college.edu", "classId": cls_a_id}).get_json()["item"]["id"]
    s2 = admin.post("/api/v1/admin/students", headers=headers, json={"name": "Amit", "rollNumber": "CS-02", "email": "amit@college.edu", "classId": cls_b_id}).get_json()["item"]["id"]

    # Timetable creation requires active assignment first
    unassigned_tt = admin.post(
        "/api/v1/admin/timetable",
        headers=headers,
        json={"classId": cls_a_id, "subjectId": subj_id, "teacherId": teacher1_id, "day": "Monday", "startTime": "09:00", "endTime": "09:55", "room": "302"},
    )
    assert unassigned_tt.status_code == 422
    assert unassigned_tt.get_json()["code"] == "ASSIGNMENT_REQUIRED"

    # Assign teacher1 -> cls_a, teacher2 -> cls_b
    a1 = admin.post(f"/api/v1/admin/teachers/{teacher1_id}/assignments", headers=headers, json={"classId": cls_a_id, "subjectId": subj_id})
    assert a1.status_code == 201
    asn1_id = a1.get_json()["item"]["id"]
    assert admin.post("/api/v1/admin/teacher-assignments", headers=headers, json={"teacherId": teacher1_id, "classId": cls_a_id, "subjectId": subj_id}).status_code == 409
    assert admin.post("/api/v1/admin/assignments", headers=headers, json={"teacherId": teacher2_id, "classId": cls_b_id, "subjectId": subj_id}).status_code == 201

    # Teacher 1 sees ONLY cls_a and Rahul, NEVER cls_b or Amit
    t1_client = app.test_client()
    _login(t1_client, "meera@college.edu", "TeacherPass123!")
    my_classes = t1_client.get("/api/v1/teachers/me/classes")
    assert my_classes.status_code == 200
    cls_list = my_classes.get_json()["items"]
    assert len(cls_list) == 1
    assert cls_list[0]["id"] == cls_a_id
    assert cls_list[0]["totalStudents"] == 1

    assert len(t1_client.get(f"/api/v1/teachers/me/classes/{cls_a_id}/students").get_json()["items"]) == 1
    assert t1_client.get(f"/api/v1/teachers/me/classes/{cls_a_id}/students/{s1}").status_code == 200
    assert t1_client.get(f"/api/v1/teachers/me/classes/{cls_a_id}/students/{s2}").status_code == 404
    assert t1_client.get(f"/api/v1/teachers/me/classes/{cls_b_id}/students").status_code == 403
    assert t1_client.get(f"/api/v1/teachers/me/classes/{cls_b_id}/students/{s2}").status_code == 403

    # Timetable creation & conflict detection
    tt1 = admin.post(
        "/api/v1/admin/timetable",
        headers=headers,
        json={"classId": cls_a_id, "subjectId": subj_id, "teacherId": teacher1_id, "day": "Monday", "startTime": "09:00", "endTime": "09:55", "room": "Room 302"},
    )
    assert tt1.status_code == 201
    tt1_id = tt1.get_json()["item"]["id"]

    # Overlapping class conflict
    assert admin.post(
        "/api/v1/admin/timetable",
        headers=headers,
        json={"classId": cls_a_id, "subjectId": subj_id, "teacherId": teacher1_id, "day": "Monday", "startTime": "09:30", "endTime": "10:25", "room": "Room 305"},
    ).status_code == 409

    # Overlapping room conflict for different class/teacher
    assert admin.post(
        "/api/v1/admin/timetable",
        headers=headers,
        json={"classId": cls_b_id, "subjectId": subj_id, "teacherId": teacher2_id, "day": "Monday", "startTime": "09:15", "endTime": "10:00", "room": "Room 302"},
    ).status_code == 409

    # Teacher sees assigned timetable slot
    t1_tt = t1_client.get("/api/v1/teachers/me/timetable")
    assert t1_tt.status_code == 200
    assert len(t1_tt.get_json()["items"]) == 1

    # Holidays & schedule exceptions
    h1 = admin.post("/api/v1/admin/holidays", headers=headers, json={"date": "2026-10-02", "name": "Gandhi Jayanti"})
    assert h1.status_code == 201
    assert admin.post("/api/v1/admin/holidays", headers=headers, json={"date": "2026-10-02", "name": "Dup"}).status_code == 409

    e1 = admin.post(
        "/api/v1/admin/timetable-exceptions",
        headers=headers,
        json={"timetableEntryId": tt1_id, "exceptionDate": "2026-09-07", "exceptionType": "cancelled", "reason": "Faculty seminar"},
    )
    assert e1.status_code == 201
    assert admin.post(
        "/api/v1/admin/timetable-exceptions",
        headers=headers,
        json={"timetableEntryId": tt1_id, "exceptionDate": "2026-09-07", "exceptionType": "cancelled"},
    ).status_code == 409

    # Removing assignment revokes teacher access immediately
    assert admin.delete(f"/api/v1/admin/assignments/{asn1_id}", headers=headers).status_code == 200
    assert t1_client.get(f"/api/v1/teachers/me/classes/{cls_a_id}/students").status_code == 403
    assert t1_client.get("/api/v1/teachers/me/classes").get_json()["items"] == []
