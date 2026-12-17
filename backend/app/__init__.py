"""Flask application factory."""

import os
from pathlib import Path
from flask import Flask

from app import models  # noqa: F401 - register models with SQLAlchemy/Migrate
from app.api import api_v1_bp
from app.config import CONFIG_BY_NAME, _as_bool
from app.errors import ApiError, register_error_handlers
from app.extensions import cors, db, login_manager, migrate
from app.logging_config import configure_logging
from app.security.csrf import verify_csrf_on_write
from app.security.headers import (
    apply_security_headers,
    enforce_https_request,
    validate_production_security,
)


def create_app(config_name: str | None = None) -> Flask:
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    config_cls = CONFIG_BY_NAME.get(env_name, CONFIG_BY_NAME["development"])

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_cls)
    if env_name == "production":
        if "SECRET_KEY" in os.environ:
            app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
        if "QR_HMAC_SECRET" in os.environ:
            app.config["QR_HMAC_SECRET"] = os.environ["QR_HMAC_SECRET"]
        if "DATABASE_URL" in os.environ:
            app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
        if "SESSION_COOKIE_SECURE" in os.environ:
            app.config["SESSION_COOKIE_SECURE"] = _as_bool(os.environ.get("SESSION_COOKIE_SECURE"), True)
        if "REQUIRE_HTTPS" in os.environ:
            app.config["REQUIRE_HTTPS"] = _as_bool(os.environ.get("REQUIRE_HTTPS"), True)
        if "CORS_ORIGINS" in os.environ:
            app.config["CORS_ORIGINS"] = [
                o.strip() for o in os.environ["CORS_ORIGINS"].split(",") if o.strip()
            ]
        validate_production_security(app)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    configure_logging(app)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
    )

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(models.User, int(user_id))

    @login_manager.unauthorized_handler
    def handle_unauthorized():
        raise ApiError("Authentication required.", status_code=401, code="UNAUTHORIZED")

    app.before_request(enforce_https_request)
    app.before_request(verify_csrf_on_write)
    app.after_request(apply_security_headers)
    app.register_blueprint(api_v1_bp)
    register_error_handlers(app)

    @app.get("/")
    def root_index():
        return {"service": "Smart Attendance API", "version": "v1", "health": "/api/v1/health"}, 200

    @app.cli.command("backfill-qr")
    def backfill_qr_command():
        """Idempotently issue QR credentials for students missing QR records."""
        from app.qr.services import backfill_missing_student_qrs

        summary = backfill_missing_student_qrs()
        print(
            f"Backfill complete: issued={summary['issuedCount']}, "
            f"skipped={summary['skippedCount']}, total={summary['totalStudents']}"
        )

    @app.cli.command("seed-dev")
    def seed_dev_command():
        """Idempotently seed local demo users and academic structure when empty."""
        from datetime import date, datetime, time, timezone
        from zoneinfo import ZoneInfo

        if models.User.query.count() > 0:
            print("Database already contains users; skipping seed.")
            return

        admin = models.User(email="admin@college.edu", role="admin", full_name="Super Admin")
        admin.set_password("AdminPass123!")
        t_user = models.User(email="meera@college.edu", role="teacher", full_name="Prof. Meera")
        t_user.set_password("TeacherPass123!")
        s1_user = models.User(email="rahul@college.edu", role="student", full_name="Rahul Kumar")
        s1_user.set_password("StudentPass123!")
        s2_user = models.User(email="sneha@college.edu", role="student", full_name="Sneha Verma")
        s2_user.set_password("StudentPass123!")
        db.session.add_all([admin, t_user, s1_user, s2_user])
        db.session.flush()

        dept = models.Department(name="Computer Science", code="CS")
        db.session.add(dept)
        db.session.flush()
        prog = models.Program(department_id=dept.id, name="B.Tech CSE", code="BTCSE")
        term = models.AcademicTerm(
            name="Semester 4",
            academic_year="2026-27",
            semester_number=4,
            starts_on=date(2026, 7, 1),
            ends_on=date(2026, 12, 31),
        )
        db.session.add_all([prog, term])
        db.session.flush()

        cls = models.AcademicClass(
            department_id=dept.id, program_id=prog.id, term_id=term.id, name="CS-A", section="A"
        )
        subj = models.Subject(program_id=prog.id, term_id=term.id, name="Data Structures", code="CS401")
        teacher = models.Teacher(user_id=t_user.id, employee_id="TCH-014", department_id=dept.id, designation="Associate Professor")
        stu1 = models.Student(user_id=s1_user.id, institutional_id="STU-001", roll_number="CS24-001", admission_date=date(2026, 7, 1))
        stu2 = models.Student(user_id=s2_user.id, institutional_id="STU-002", roll_number="CS24-002", admission_date=date(2026, 7, 1))
        db.session.add_all([cls, subj, teacher, stu1, stu2])
        db.session.flush()

        db.session.add_all(
            [
                models.StudentEnrollment(student_id=stu1.id, class_id=cls.id, term_id=term.id, enrolled_on=date(2026, 7, 1), status="active"),
                models.StudentEnrollment(student_id=stu2.id, class_id=cls.id, term_id=term.id, enrolled_on=date(2026, 7, 1), status="active"),
                models.TeacherAssignment(teacher_id=teacher.id, class_id=cls.id, subject_id=subj.id, term_id=term.id, is_active=True),
            ]
        )

        ist = ZoneInfo("Asia/Kolkata")
        today_ist = datetime.now(ist).date()
        tt = models.TimetableEntry(
            class_id=cls.id,
            subject_id=subj.id,
            teacher_id=teacher.id,
            term_id=term.id,
            day_of_week=today_ist.isoweekday(),
            starts_at=time(9, 0),
            ends_at=time(9, 55),
            room="Room 302",
            effective_from=date(2026, 7, 1),
            effective_until=date(2026, 12, 31),
        )
        db.session.add(tt)
        db.session.flush()

        db.session.add(
            models.ClassSession(
                timetable_entry_id=tt.id,
                session_date=today_ist,
                starts_at=datetime.combine(today_ist, time(9, 0), tzinfo=ist).astimezone(timezone.utc),
                ends_at=datetime.combine(today_ist, time(9, 55), tzinfo=ist).astimezone(timezone.utc),
                status="active",
                opened_at=datetime.now(timezone.utc),
            )
        )

        from app.qr.services import issue_student_qr

        issue_student_qr(stu1.id, actor_user_id=admin.id, commit=False)
        issue_student_qr(stu2.id, actor_user_id=admin.id, commit=False)
        db.session.commit()
        print("Seeded dev Admin, Teacher, 2 Students, and active session.")

    return app
