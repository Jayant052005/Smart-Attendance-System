"""Student and Admin QR Identity API routes."""

from flask import Blueprint, jsonify, make_response, request
from flask_login import current_user

from app.qr.services import (
    backfill_missing_student_qrs,
    get_admin_student_qr_status,
    get_student_own_qr,
    revoke_student_qr,
    rotate_student_qr,
)
from app.security.authz import get_authenticated_student, require_admin, require_roles

student_qr_bp = Blueprint("student_qr", __name__, url_prefix="/student/me")
admin_qr_bp = Blueprint("admin_qr", __name__, url_prefix="/admin/students")


@student_qr_bp.get("/qr")
@require_roles("student")
def get_my_qr_route():
    student = get_authenticated_student()
    result = get_student_own_qr(student.id)
    resp = make_response(jsonify(result), 200)
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
    resp.headers["Pragma"] = "no-cache"
    return resp


@admin_qr_bp.get("/<int:student_id>/qr")
@require_admin
def admin_get_student_qr_route(student_id: int):
    result = get_admin_student_qr_status(student_id)
    return jsonify(result), 200


@admin_qr_bp.post("/<int:student_id>/qr/revoke")
@require_admin
def admin_revoke_student_qr_route(student_id: int):
    payload = request.get_json(silent=True) or {}
    result = revoke_student_qr(
        student_id,
        actor_user_id=current_user.id,
        reason=payload.get("reason"),
    )
    return jsonify(result), 200


@admin_qr_bp.post("/<int:student_id>/qr/rotate")
@require_admin
def admin_rotate_student_qr_route(student_id: int):
    payload = request.get_json(silent=True) or {}
    result = rotate_student_qr(
        student_id,
        actor_user_id=current_user.id,
        reason=payload.get("reason"),
    )
    return jsonify(result), 200


@admin_qr_bp.post("/qr/backfill")
@require_admin
def admin_backfill_qr_route():
    result = backfill_missing_student_qrs(actor_user_id=current_user.id)
    return jsonify(result), 200
