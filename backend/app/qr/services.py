"""Secure QR credential generation, hashing, retrieval, revocation, rotation, and backfill."""

import base64
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import hmac
from io import BytesIO
import uuid

from flask import current_app
import qrcode
from qrcode.constants import ERROR_CORRECT_M

from app.errors import ApiError
from app.extensions import db
from app.models.profiles import Student
from app.models.security import StudentQRIdentifier
from app.security.audit import record_audit_log


def _utcnow_sec() -> datetime:
    """UTC timestamp truncated to whole seconds for SQLite/PostgreSQL parity."""
    return datetime.now(timezone.utc).replace(microsecond=0)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _get_qr_secret() -> str:
    return str(
        current_app.config.get("QR_HMAC_SECRET")
        or current_app.config.get("SECRET_KEY")
        or "dev-insecure-secret-change-me"
    )


def hash_qr_credential(raw_credential: str) -> str:
    """Returns SHA-256 hex digest of a raw QR credential."""
    normalized = str(raw_credential or "").strip()
    if not normalized:
        raise ApiError("QR credential cannot be empty.", status_code=422, code="VALIDATION_ERROR")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def derive_qr_credential(student_id: int, qr_id: int, issued_at: datetime) -> str:
    """
    Derives an opaque, non-PII, high-entropy credential using HMAC-SHA256.
    Only the SHA-256 hash of this credential is persisted in `student_qr_identifiers`.
    """
    epoch = int(_as_utc(issued_at).timestamp())
    message = f"v1:{student_id}:{qr_id}:{epoch}".encode("utf-8")
    digest = hmac.new(_get_qr_secret().encode("utf-8"), message, hashlib.sha256).digest()
    token = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return f"SCQR.{token}"


@lru_cache(maxsize=256)
def render_qr_data_uri(raw_credential: str) -> str:
    """Renders a PNG QR code as a base64 data URI (cached per credential)."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(raw_credential)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _serialize_qr_meta(qr_row: StudentQRIdentifier | None) -> dict:
    if not qr_row:
        return {"status": "none", "issuedAt": None, "revokedAt": None}
    status = "active" if qr_row.revoked_at is None else "revoked"
    return {
        "qrId": qr_row.id,
        "studentId": qr_row.student_id,
        "status": status,
        "issuedAt": _as_utc(qr_row.issued_at).isoformat(),
        "revokedAt": _as_utc(qr_row.revoked_at).isoformat() if qr_row.revoked_at else None,
    }


def _create_qr_row(
    student_id: int,
    actor_user_id: int | None = None,
) -> tuple[StudentQRIdentifier, str]:
    issued_at = _utcnow_sec()
    qr_row = StudentQRIdentifier(
        student_id=student_id,
        identifier_hash=f"pending:{uuid.uuid4().hex}",
        issued_at=issued_at,
        issued_by=actor_user_id,
    )
    db.session.add(qr_row)
    db.session.flush()

    raw_credential = derive_qr_credential(student_id, qr_row.id, issued_at)
    digest = hash_qr_credential(raw_credential)
    if StudentQRIdentifier.query.filter(
        StudentQRIdentifier.identifier_hash == digest,
        StudentQRIdentifier.id != qr_row.id,
    ).first():
        raise ApiError("Generated QR credential hash collision.", status_code=409, code="QR_HASH_CONFLICT")

    qr_row.identifier_hash = digest
    return qr_row, raw_credential


def issue_student_qr(
    student_id: int,
    actor_user_id: int | None = None,
    *,
    commit: bool = True,
    record_audit: bool = True,
    return_credential: bool = False,
) -> dict:
    """
    Issues a new active QR credential for `student_id`.
    Rejects duplicates if an active (unrevoked) credential already exists.
    """
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")

    existing_active = StudentQRIdentifier.query.filter_by(
        student_id=student_id, revoked_at=None
    ).first()
    if existing_active:
        raise ApiError(
            "Student already has an active QR credential.",
            status_code=409,
            code="QR_ALREADY_ACTIVE",
        )

    qr_row, raw_credential = _create_qr_row(student_id, actor_user_id=actor_user_id)

    if record_audit:
        record_audit_log(
            actor_user_id=actor_user_id,
            action="qr.issued",
            entity_type="student_qr",
            entity_id=qr_row.id,
            new_values={"studentId": student_id, "status": "active"},
        )

    if commit:
        db.session.commit()
    else:
        db.session.flush()

    result = _serialize_qr_meta(qr_row)
    if return_credential:
        result["rawCredential"] = raw_credential
    return result


def get_student_own_qr(student_id: int) -> dict:
    """
    Returns the authenticated student's own QR PNG data URI (when active)
    or status metadata if revoked/absent.
    """
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")
    if not student.user.is_active:
        raise ApiError("Student account is inactive.", status_code=403, code="ACCOUNT_INACTIVE")

    active_qr = StudentQRIdentifier.query.filter_by(
        student_id=student_id, revoked_at=None
    ).first()
    if not active_qr:
        latest = (
            StudentQRIdentifier.query.filter_by(student_id=student_id)
            .order_by(StudentQRIdentifier.id.desc())
            .first()
        )
        return {
            "status": "revoked" if latest else "none",
            "qrCode": None,
            "issuedAt": _as_utc(latest.issued_at).isoformat() if latest else None,
            "revokedAt": (
                _as_utc(latest.revoked_at).isoformat()
                if latest and latest.revoked_at
                else None
            ),
        }

    raw_credential = derive_qr_credential(student_id, active_qr.id, active_qr.issued_at)
    if hash_qr_credential(raw_credential) != active_qr.identifier_hash:
        raise ApiError(
            "Active QR credential failed integrity verification.",
            status_code=500,
            code="QR_INTEGRITY_ERROR",
        )

    return {
        "status": "active",
        "issuedAt": _as_utc(active_qr.issued_at).isoformat(),
        "qrCode": render_qr_data_uri(raw_credential),
    }


def get_admin_student_qr_status(student_id: int) -> dict:
    """Returns QR credential status and history count for administrators (no raw secrets)."""
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")

    rows = (
        StudentQRIdentifier.query.filter_by(student_id=student_id)
        .order_by(StudentQRIdentifier.id.desc())
        .all()
    )
    latest = rows[0] if rows else None
    meta = _serialize_qr_meta(latest)
    meta["studentId"] = student_id
    meta["historyCount"] = len(rows)
    return meta


def revoke_student_qr(
    student_id: int, actor_user_id: int, reason: str | None = None
) -> dict:
    """Revokes the student's active QR credential without deleting historical attendance."""
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")

    active_qr = StudentQRIdentifier.query.filter_by(
        student_id=student_id, revoked_at=None
    ).first()
    if not active_qr:
        raise ApiError(
            "No active QR credential found to revoke.",
            status_code=404,
            code="QR_NOT_ACTIVE",
        )

    active_qr.revoked_at = _utcnow_sec()
    record_audit_log(
        actor_user_id=actor_user_id,
        action="qr.revoked",
        entity_type="student_qr",
        entity_id=active_qr.id,
        old_values={"studentId": student_id, "status": "active"},
        new_values={"studentId": student_id, "status": "revoked"},
        reason=(reason or "Administrative revocation").strip(),
    )
    db.session.commit()
    return _serialize_qr_meta(active_qr)


def rotate_student_qr(
    student_id: int,
    actor_user_id: int,
    reason: str | None = None,
    *,
    return_credential: bool = False,
) -> dict:
    """
    Transactionally revokes any active QR credential for `student_id`
    and issues a replacement credential.
    """
    student = db.session.get(Student, student_id)
    if not student:
        raise ApiError("Student not found.", status_code=404, code="NOT_FOUND")

    now = _utcnow_sec()
    previous_id = None
    active_qr = StudentQRIdentifier.query.filter_by(
        student_id=student_id, revoked_at=None
    ).first()
    if active_qr:
        active_qr.revoked_at = now
        previous_id = active_qr.id
        db.session.flush()

    new_qr = issue_student_qr(
        student_id,
        actor_user_id=actor_user_id,
        commit=False,
        record_audit=False,
        return_credential=return_credential,
    )
    record_audit_log(
        actor_user_id=actor_user_id,
        action="qr.rotated",
        entity_type="student_qr",
        entity_id=new_qr["qrId"],
        old_values={"previousQrId": previous_id, "studentId": student_id},
        new_values={"newQrId": new_qr["qrId"], "studentId": student_id, "status": "active"},
        reason=(reason or "Administrative QR rotation").strip(),
    )
    db.session.commit()

    new_qr["previousQrId"] = previous_id
    return new_qr


def backfill_missing_student_qrs(actor_user_id: int | None = None) -> dict:
    """
    Idempotently issues QR credentials for existing students who have no
    `student_qr_identifiers` records yet (leaves active and admin-revoked students untouched).
    """
    existing_student_ids = db.session.query(StudentQRIdentifier.student_id).distinct()
    missing_students = Student.query.filter(~Student.id.in_(existing_student_ids)).all()
    total_students = Student.query.count()

    issued_ids = []
    for student in missing_students:
        created = issue_student_qr(
            student.id,
            actor_user_id=actor_user_id,
            commit=False,
            record_audit=False,
        )
        issued_ids.append(created["qrId"])

    if issued_ids:
        record_audit_log(
            actor_user_id=actor_user_id,
            action="qr.backfilled",
            entity_type="student_qr",
            entity_id=None,
            new_values={"issuedCount": len(issued_ids)},
        )
        db.session.commit()

    return {
        "issuedCount": len(issued_ids),
        "skippedCount": total_students - len(issued_ids),
        "totalStudents": total_students,
    }


def resolve_active_qr_credential(
    raw_credential: str,
) -> tuple[StudentQRIdentifier, Student] | None:
    """Resolves an active QR credential hash to `(StudentQRIdentifier, Student)`."""
    digest = hash_qr_credential(raw_credential)
    qr_row = StudentQRIdentifier.query.filter_by(
        identifier_hash=digest, revoked_at=None
    ).first()
    if not qr_row:
        return None
    student = db.session.get(Student, qr_row.student_id)
    if not student:
        return None
    return qr_row, student
