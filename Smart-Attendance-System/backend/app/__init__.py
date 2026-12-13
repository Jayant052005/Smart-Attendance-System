"""Flask application factory."""

import os
from pathlib import Path
from flask import Flask

from app import models  # noqa: F401 - register models with SQLAlchemy/Migrate
from app.api import api_v1_bp
from app.config import CONFIG_BY_NAME
from app.errors import ApiError, register_error_handlers
from app.extensions import cors, db, login_manager, migrate
from app.logging_config import configure_logging
from app.security.csrf import verify_csrf_on_write


def create_app(config_name: str | None = None) -> Flask:
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    config_cls = CONFIG_BY_NAME.get(env_name, CONFIG_BY_NAME["development"])

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_cls)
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

    app.before_request(verify_csrf_on_write)
    app.register_blueprint(api_v1_bp)
    register_error_handlers(app)

    @app.cli.command("backfill-qr")
    def backfill_qr_command():
        """Idempotently issue QR credentials for students missing QR records."""
        from app.qr.services import backfill_missing_student_qrs

        summary = backfill_missing_student_qrs()
        print(
            f"Backfill complete: issued={summary['issuedCount']}, "
            f"skipped={summary['skippedCount']}, total={summary['totalStudents']}"
        )

    return app
