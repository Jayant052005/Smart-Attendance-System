"""Foundation smoke tests for app factory, health endpoint, error handler, and schema."""

from app import create_app
from app.errors import ApiError
from app.extensions import db


def test_health_endpoint():
    app = create_app("testing")
    client = app.test_client()

    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "version": "v1"}


def test_api_error_format():
    app = create_app("testing")

    @app.get("/api/v1/_test-error")
    def _boom():
        raise ApiError(
            "Validation failed.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors={"email": "Invalid email."},
        )

    client = app.test_client()
    resp = client.get("/api/v1/_test-error")
    assert resp.status_code == 422
    assert resp.get_json() == {
        "message": "Validation failed.",
        "code": "VALIDATION_ERROR",
        "fieldErrors": {"email": "Invalid email."},
    }


def test_metadata_creates_all_18_tables():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        table_names = set(db.inspect(db.engine).get_table_names())
        expected = {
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
        assert expected.issubset(table_names)
