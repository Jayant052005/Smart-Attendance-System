"""Tests for Phase 9: Student/Teacher/Admin reports, denominator policy, Excel/PDF/CSV exports, and notifications."""

from io import BytesIO

from openpyxl import load_workbook
import pytest

from app import create_app
from app.extensions import db
from app.models.user import User
from app.security.rate_limit import login_rate_limiter


@pytest.fixture()
def phase9_ctx():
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


def _seed_reporting_data(app):
    admin = app.test_client()
    admin_headers = {"X-CSRF-Token": _login(admin, "admin@college.edu", "AdminPass123!")}

    dept_id = _json(
        admin.post("/api/v1/admin/departments", headers=admin_headers, json={"name": "CSE", "code": "CSE"})
    )["item"]["id"]
    prog_id = _json(
        admin.post(
            "/api/v1/admin/programs",
            headers=admin_headers,
            json={"name": "B.Tech CSE", "code": "BTCSE", "departmentId": dept_id},
        )
    )["item"]["id"]
    term_id = _json(
        admin.post(
            "/api/v1/admin/terms",
            headers=admin_headers,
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
            headers=admin_headers,
            json={"name": "CSE-4-A", "section": "A", "departmentId": dept_id, "programId": prog_id, "termId": term_id},
        )
    )["item"]["id"]
    cls_b_id = _json(
        admin.post(
            "/api/v1/admin/classes",
            headers=admin_headers,
            json={"name": "CSE-4-B", "section": "B", "departmentId": dept_id, "programId": prog_id, "termId": term_id},
        )
    )["item"]["id"]
    subj1_id = _json(
        admin.post(
            "/api/v1/admin/subjects",
            headers=admin_headers,
            json={"code": "CS401", "name": "Algorithms", "programId": prog_id, "termId": term_id, "credits": 4},
        )
    )["item"]["id"]
    subj2_id = _json(
        admin.post(
            "/api/v1/admin/subjects",
            headers=admin_headers,
            json={"code": "CS402", "name": "Operating Systems", "programId": prog_id, "termId": term_id, "credits": 4},
        )
    )["item"]["id"]

    t1_id = _json(
        admin.post(
            "/api/v1/admin/teachers",
            headers=admin_headers,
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
        admin.post(
            "/api/v1/admin/teachers",
            headers=admin_headers,
            json={
                "name": "Prof. Karan",
                "email": "karan@college.edu",
                "employeeCode": "FAC-02",
                "departmentId": dept_id,
                "password": "TeacherPass123!",
            },
        )
    )["item"]["id"]

    _json(admin.post("/api/v1/admin/assignments", headers=admin_headers, json={"teacherId": t1_id, "classId": cls_a_id, "subjectId": subj1_id}))
    _json(admin.post("/api/v1/admin/assignments", headers=admin_headers, json={"teacherId": t1_id, "classId": cls_a_id, "subjectId": subj2_id}))
    _json(admin.post("/api/v1/admin/assignments", headers=admin_headers, json={"teacherId": t2_id, "classId": cls_b_id, "subjectId": subj1_id}))

    # Timetable slots: Tue CS401, Wed CS401, Thu CS402, Fri CS402 (Class A) and Tue CS401 (Class B)
    tt_a_tue = _json(
        admin.post(
            "/api/v1/admin/timetable",
            headers=admin_headers,
            json={"classId": cls_a_id, "subjectId": subj1_id, "teacherId": t1_id, "day": "Tuesday", "startTime": "09:00", "endTime": "09:55"},
        )
    )["item"]["id"]
    tt_a_wed = _json(
        admin.post(
            "/api/v1/admin/timetable",
            headers=admin_headers,
            json={"classId": cls_a_id, "subjectId": subj1_id, "teacherId": t1_id, "day": "Wednesday", "startTime": "10:00", "endTime": "10:55"},
        )
    )["item"]["id"]
    tt_a_thu = _json(
        admin.post(
            "/api/v1/admin/timetable",
            headers=admin_headers,
            json={"classId": cls_a_id, "subjectId": subj2_id, "teacherId": t1_id, "day": "Thursday", "startTime": "11:00", "endTime": "11:55"},
        )
    )["item"]["id"]
    tt_a_fri = _json(
        admin.post(
            "/api/v1/admin/timetable",
            headers=admin_headers,
            json={"classId": cls_a_id, "subjectId": subj2_id, "teacherId": t1_id, "day": "Friday", "startTime": "12:00", "endTime": "12:55"},
        )
    )["item"]["id"]
    tt_b_tue = _json(
        admin.post(
            "/api/v1/admin/timetable",
            headers=admin_headers,
            json={"classId": cls_b_id, "subjectId": subj1_id, "teacherId": t2_id, "day": "Tuesday", "startTime": "09:00", "endTime": "09:55"},
        )
    )["item"]["id"]

    # Students enrolled starting 2026-07-01 via admissionDate so November/December sessions are covered
    stu_a1_id = _json(
        admin.post(
            "/api/v1/admin/students",
            headers=admin_headers,
            json={"name": "Rahul Kumar", "rollNumber": "CS-01", "email": "rahul@college.edu", "classId": cls_a_id, "admissionDate": "2026-07-01", "password": "StudentPass123!"},
        )
    )["item"]["id"]
    stu_a2_id = _json(
        admin.post(
            "/api/v1/admin/students",
            headers=admin_headers,
            json={"name": "Sneha Verma", "rollNumber": "CS-02", "email": "sneha@college.edu", "classId": cls_a_id, "admissionDate": "2026-07-01", "password": "StudentPass123!"},
        )
    )["item"]["id"]
    stu_b1_id = _json(
        admin.post(
            "/api/v1/admin/students",
            headers=admin_headers,
            json={"name": "Amit Singh", "rollNumber": "CS-B01", "email": "amit@college.edu", "classId": cls_b_id, "admissionDate": "2026-07-01", "password": "StudentPass123!"},
        )
    )["item"]["id"]

    # Adjust enrolled_on to 2026-07-01 in DB so Nov 2026 sessions precede today cleanly
    with app.app_context():
        from app.models.enrollment import StudentEnrollment
        from datetime import date

        for enr in StudentEnrollment.query.all():
            enr.enrolled_on = date(2026, 7, 1)
        db.session.commit()

    t1 = app.test_client()
    t1_headers = {"X-CSRF-Token": _login(t1, "meera@college.edu", "TeacherPass123!")}
    t2 = app.test_client()
    t2_headers = {"X-CSRF-Token": _login(t2, "karan@college.edu", "TeacherPass123!")}

    # 1. Nov 10 (Tue) CS401 conducted: a1=present, a2=absent
    s1 = _json(t1.post("/api/v1/teacher/sessions", headers=t1_headers, json={"timetableEntryId": tt_a_tue, "sessionDate": "2026-11-10", "activate": True}))["item"]["id"]
    assert t1.post(f"/api/v1/teacher/sessions/{s1}/attendance", headers=t1_headers, json={"records": [{"studentId": stu_a1_id, "status": "present"}, {"studentId": stu_a2_id, "status": "absent"}], "finalize": True}).status_code == 200

    # 2. Dec 01 (Tue) CS401 conducted: a1=present, a2 LEFT UNMARKED
    s2 = _json(t1.post("/api/v1/teacher/sessions", headers=t1_headers, json={"timetableEntryId": tt_a_tue, "sessionDate": "2026-12-01", "activate": True}))["item"]["id"]
    assert t1.post(f"/api/v1/teacher/sessions/{s2}/attendance", headers=t1_headers, json={"records": [{"studentId": stu_a1_id, "status": "present"}], "finalize": True}).status_code == 200

    # 3. Dec 02 (Wed) CS401 not_conducted (excluded from denominator/absences)
    s3 = _json(t1.post("/api/v1/teacher/sessions", headers=t1_headers, json={"timetableEntryId": tt_a_wed, "sessionDate": "2026-12-02"}))["item"]["id"]
    assert t1.post(f"/api/v1/teacher/sessions/{s3}/not-conducted", headers=t1_headers, json={"reason": "Workshop"}).status_code == 200

    # 4. Dec 03 (Thu) CS402 cancelled (excluded from denominator/absences)
    s4 = _json(t1.post("/api/v1/teacher/sessions", headers=t1_headers, json={"timetableEntryId": tt_a_thu, "sessionDate": "2026-12-03"}))["item"]["id"]
    assert t1.post(f"/api/v1/teacher/sessions/{s4}/cancel", headers=t1_headers, json={"reason": "Holiday prep"}).status_code == 200

    # 5. Dec 04 (Fri) CS402 conducted: a1=absent, a2=present
    s5 = _json(t1.post("/api/v1/teacher/sessions", headers=t1_headers, json={"timetableEntryId": tt_a_fri, "sessionDate": "2026-12-04", "activate": True}))["item"]["id"]
    assert t1.post(f"/api/v1/teacher/sessions/{s5}/attendance", headers=t1_headers, json={"records": [{"studentId": stu_a1_id, "status": "absent"}, {"studentId": stu_a2_id, "status": "present"}], "finalize": True}).status_code == 200

    # 6. Dec 01 (Tue) Class B CS401 conducted by t2: b1=present
    sb1 = _json(t2.post("/api/v1/teacher/sessions", headers=t2_headers, json={"timetableEntryId": tt_b_tue, "sessionDate": "2026-12-01", "activate": True}))["item"]["id"]
    assert t2.post(f"/api/v1/teacher/sessions/{sb1}/attendance", headers=t2_headers, json={"records": [{"studentId": stu_b1_id, "status": "present"}], "finalize": True}).status_code == 200

    return {
        "admin": admin,
        "admin_headers": admin_headers,
        "t1": t1,
        "t2": t2,
        "cls_a_id": cls_a_id,
        "cls_b_id": cls_b_id,
        "term_id": term_id,
        "stu_a1_id": stu_a1_id,
        "stu_a2_id": stu_a2_id,
    }


def test_student_teacher_admin_reports_and_denominator_policy(phase9_ctx):
    app = phase9_ctx["app"]
    ctx = _seed_reporting_data(app)

    # Student 1 reports: daily, monthly, subject, semester
    stu1 = app.test_client()
    _login(stu1, "rahul@college.edu", "StudentPass123!")

    rep1 = _json(stu1.get("/api/v1/student/reports"))
    assert rep1["policy"]["denominator"] == "conducted_sessions"
    assert rep1["summary"]["conducted"] == 3
    assert rep1["summary"]["present"] == 2
    assert rep1["summary"]["absent"] == 1
    assert rep1["summary"]["unmarked"] == 0
    assert rep1["summary"]["cancelled"] == 2
    assert rep1["summary"]["percentage"] == 66.67

    by_subj = {s["subjectCode"]: s for s in rep1["subjectSummaries"]}
    assert by_subj["CS401"]["conducted"] == 2 and by_subj["CS401"]["percentage"] == 100.0
    assert by_subj["CS402"]["conducted"] == 1 and by_subj["CS402"]["present"] == 0 and by_subj["CS402"]["cancelled"] == 1

    by_month = {m["month"]: m for m in rep1["monthlySummaries"]}
    assert by_month["2026-11"]["conducted"] == 1 and by_month["2026-11"]["percentage"] == 100.0
    assert by_month["2026-12"]["conducted"] == 2 and by_month["2026-12"]["percentage"] == 50.0

    assert len(rep1["semesterSummaries"]) == 1
    assert rep1["semesterSummaries"][0]["percentage"] == 66.67

    # Student 1 month + subject filters
    nov_only = _json(stu1.get("/api/v1/student/attendance?month=2026-11&subject=CS401"))
    assert len(nov_only["records"]) == 1 and nov_only["summary"]["percentage"] == 100.0

    # Student 2 tests unmarked-student policy (1 present, 1 absent, 1 unmarked in 3 conducted = 33.33%)
    stu2 = app.test_client()
    _login(stu2, "sneha@college.edu", "StudentPass123!")
    rep2 = _json(stu2.get("/api/v1/student/me/attendance/summary"))
    assert rep2["summary"]["conducted"] == 3
    assert rep2["summary"]["present"] == 1
    assert rep2["summary"]["absent"] == 1
    assert rep2["summary"]["unmarked"] == 1
    assert rep2["summary"]["percentage"] == 33.33

    # Teacher 1 scoped reports: sees only Class A, 403 for Class B
    t1_rep = _json(ctx["t1"].get("/api/v1/teacher/reports"))
    assert t1_rep["summary"]["conductedSessions"] == 3
    assert t1_rep["summary"]["notConductedSessions"] == 1
    assert t1_rep["summary"]["cancelledSessions"] == 1
    assert t1_rep["summary"]["present"] == 3
    assert t1_rep["summary"]["expectedMarks"] == 6  # 3 conducted * 2 students
    assert t1_rep["summary"]["percentage"] == 50.0

    assert ctx["t1"].get(f"/api/v1/teachers/me/classes/{ctx['cls_a_id']}/attendance").status_code == 200
    assert ctx["t1"].get(f"/api/v1/teachers/me/classes/{ctx['cls_b_id']}/attendance").status_code == 403
    assert ctx["t1"].get(f"/api/v1/teacher/reports?classId={ctx['cls_b_id']}").status_code == 403

    # Admin reports: overview, subjects, classes, teachers, monthly, semesters, students
    admin = ctx["admin"]
    overview = _json(admin.get("/api/v1/admin/reports/overview"))
    assert overview["summary"]["conductedSessions"] == 4
    assert overview["summary"]["notConductedSessions"] == 1
    assert overview["summary"]["cancelledSessions"] == 1
    assert overview["summary"]["totalStudents"] == 3
    assert overview["summary"]["overallAttendancePct"] == 57.14  # 4 present / 7 expected marks

    subj_rep = {i["subjectCode"]: i for i in _json(admin.get("/api/v1/admin/reports/subjects"))["items"]}
    assert subj_rep["CS401"]["conducted"] == 3 and subj_rep["CS401"]["present"] == 3

    cls_rep = {i["className"]: i for i in _json(admin.get("/api/v1/admin/reports/classes"))["items"]}
    assert cls_rep["CSE-4-A"]["conducted"] == 3 and cls_rep["CSE-4-B"]["conducted"] == 1

    teacher_rep = {i["employeeCode"]: i for i in _json(admin.get("/api/v1/admin/reports/teachers"))["items"]}
    assert teacher_rep["FAC-01"]["conducted"] == 3 and teacher_rep["FAC-02"]["conducted"] == 1

    monthly_rep = {i["month"]: i for i in _json(admin.get("/api/v1/admin/reports/monthly"))["items"]}
    assert monthly_rep["2026-11"]["conducted"] == 1 and monthly_rep["2026-12"]["conducted"] == 3

    sem_rep = _json(admin.get("/api/v1/admin/reports/semesters"))["items"]
    assert len(sem_rep) == 1 and sem_rep[0]["conducted"] == 4

    stu_rep = {i["rollNumber"]: i for i in _json(admin.get("/api/v1/admin/reports/students"))["items"]}
    assert stu_rep["CS-01"]["percentage"] == 66.67 and stu_rep["CS-B01"]["percentage"] == 100.0


def test_exports_xlsx_pdf_csv_and_in_app_notifications(phase9_ctx):
    app = phase9_ctx["app"]
    ctx = _seed_reporting_data(app)
    admin = ctx["admin"]
    admin_headers = ctx["admin_headers"]

    stu1 = app.test_client()
    stu1_headers = {"X-CSRF-Token": _login(stu1, "rahul@college.edu", "StudentPass123!")}
    stu2 = app.test_client()
    stu2_headers = {"X-CSRF-Token": _login(stu2, "sneha@college.edu", "StudentPass123!")}

    # Excel export (.xlsx) verified with openpyxl
    xlsx_resp = admin.get("/api/v1/admin/reports/export?format=xlsx&reportType=subjects")
    assert xlsx_resp.status_code == 200
    assert "spreadsheetml" in xlsx_resp.content_type
    wb = load_workbook(BytesIO(xlsx_resp.data))
    ws = wb.active
    assert ws is not None
    rows = list(ws.iter_rows(values_only=True))
    assert rows[1][0] == "Subject Code"
    codes = {r[0] for r in rows[2:]}
    assert codes == {"CS401", "CS402"}

    # PDF export (.pdf) verified by header and mimetype
    pdf_resp = ctx["t1"].get("/api/v1/teacher/reports/export?format=pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content_type.startswith("application/pdf")
    assert pdf_resp.data.startswith(b"%PDF-")

    # Student CSV export
    csv_resp = stu1.get("/api/v1/student/reports/export?format=csv")
    assert csv_resp.status_code == 200
    csv_text = csv_resp.data.decode("utf-8")
    assert "CS401" in csv_text and "CS402" in csv_text

    # In-app notifications (/api/v1/notifications)
    # Non-admin cannot dispatch notifications
    assert (
        stu1.post(
            "/api/v1/notifications",
            headers=stu1_headers,
            json={"role": "student", "title": "Hack", "message": "No"},
        ).status_code
        == 403
    )

    # Admin broadcasts to students
    send_resp = admin.post(
        "/api/v1/notifications",
        headers=admin_headers,
        json={"role": "student", "title": "Attendance Reminder", "message": "Mid-term review next week."},
    )
    assert send_resp.status_code == 201
    assert _json(send_resp)["count"] == 3

    # Admin sends direct notification to stu1
    with app.app_context():
        from app.models.profiles import Student

        s1_uid = db.session.get(Student, ctx["stu_a1_id"]).user_id
    direct_resp = admin.post(
        "/api/v1/notifications",
        headers=admin_headers,
        json={"userId": s1_uid, "title": "Lab Update", "message": "Room changed to 305."},
    )
    assert direct_resp.status_code == 201

    n_list = _json(stu1.get("/api/v1/notifications"))
    assert n_list["unreadCount"] == 2
    assert len(n_list["items"]) == 2
    first_notif_id = n_list["items"][0]["id"]

    # Another student cannot mark stu1's notification read
    assert stu2.post(f"/api/v1/notifications/{first_notif_id}/read", headers=stu2_headers).status_code == 403

    # stu1 marks one read, checks unreadOnly filter, then marks all read
    read_one = _json(stu1.post(f"/api/v1/notifications/{first_notif_id}/read", headers=stu1_headers))
    assert read_one["item"]["isRead"] is True

    unread_list = _json(stu1.get("/api/v1/notifications?unreadOnly=true"))
    assert unread_list["unreadCount"] == 1 and len(unread_list["items"]) == 1

    read_all = _json(stu1.post("/api/v1/notifications/read-all", headers=stu1_headers))
    assert read_all["markedCount"] == 1
    assert _json(stu1.get("/api/v1/notifications"))["unreadCount"] == 0
