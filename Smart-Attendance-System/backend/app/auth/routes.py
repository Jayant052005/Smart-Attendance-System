"""Authentication endpoints: login, logout, current-user, session, and CSRF."""

from datetime import datetime, timezone
from flask import Blueprint, jsonify, make_response, request
from flask_login import current_user, login_user, logout_user

from app.errors import ApiError
from app.extensions import db
from app.models.profiles import Student, Teacher
from app.models.security import Notification
from app.models.user import User
from app.security.audit import record_audit_log
from app.security.authz import _ensure_active_user
from app.security.csrf import attach_csrf_cookie, generate_csrf_token
from app.security.rate_limit import login_rate_limiter

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _resolve_user_by_identifier(identifier: str) -> User | None:
    user = User.query.filter_by(email=identifier.lower()).first()
    if user:
        return user

    student = Student.query.filter(
        (Student.institutional_id == identifier) | (Student.roll_number == identifier)
    ).first()
    if student:
        return student.user

    teacher = Teacher.query.filter_by(employee_id=identifier).first()
    if teacher:
        return teacher.user

    return None


def _serialize_user(user: User) -> dict:
    unread = Notification.query.filter_by(user_id=user.id, read_at=None).count()
    return {
        "id": user.id,
        "email": user.email,
        "name": user.full_name,
        "role": user.role,
        "unreadNotifications": unread,
    }


@auth_bp.get("/csrf")
def get_csrf_token():
    token = generate_csrf_token()
    resp = make_response(jsonify({"csrfToken": token}), 200)
    return attach_csrf_cookie(resp, token)


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    identifier = str(data.get("userId") or data.get("email") or "").strip()
    password = str(data.get("password") or "")
    requested_role = data.get("role")

    field_errors = {}
    if not identifier:
        field_errors["userId"] = "Institutional ID or email is required."
    if not password:
        field_errors["password"] = "Password is required."
    if field_errors:
        raise ApiError(
            "Please provide both user ID and password.",
            status_code=422,
            code="VALIDATION_ERROR",
            field_errors=field_errors,
        )

    rate_key = f"{request.remote_addr or 'local'}:{identifier.lower()}"
    login_rate_limiter.check(rate_key)

    user = _resolve_user_by_identifier(identifier)
    if not user or not user.check_password(password):
        login_rate_limiter.record_failure(rate_key)
        record_audit_log(
            actor_user_id=user.id if user else None,
            action="auth.login_failed",
            entity_type="user",
            entity_id=user.id if user else None,
            reason="Invalid credentials",
        )
        db.session.commit()
        raise ApiError("Invalid credentials.", status_code=401, code="INVALID_CREDENTIALS")

    if not user.is_active:
        record_audit_log(
            actor_user_id=user.id,
            action="auth.login_rejected_inactive",
            entity_type="user",
            entity_id=user.id,
        )
        db.session.commit()
        raise ApiError("This account is inactive.", status_code=403, code="ACCOUNT_INACTIVE")

    # Never trust frontend-supplied role; reject mismatch if explicitly requested
    if requested_role and requested_role != user.role:
        raise ApiError(
            "Your account does not have access to this portal.",
            status_code=403,
            code="FORBIDDEN",
        )

    login_rate_limiter.reset(rate_key)
    user.last_login_at = datetime.now(timezone.utc)
    login_user(user)
    record_audit_log(
        actor_user_id=user.id,
        action="auth.login_success",
        entity_type="user",
        entity_id=user.id,
    )
    db.session.commit()

    csrf_token = generate_csrf_token()
    resp = make_response(jsonify({"user": _serialize_user(user), "csrfToken": csrf_token}), 200)
    return attach_csrf_cookie(resp, csrf_token)


@auth_bp.post("/logout")
def logout():
    _ensure_active_user()
    user_id = current_user.id
    logout_user()
    record_audit_log(
        actor_user_id=user_id,
        action="auth.logout",
        entity_type="user",
        entity_id=user_id,
    )
    db.session.commit()
    return jsonify({"ok": True}), 200


@auth_bp.get("/me")
@auth_bp.get("/session")
def current_session():
    _ensure_active_user()
    return jsonify({"user": _serialize_user(current_user)}), 200
