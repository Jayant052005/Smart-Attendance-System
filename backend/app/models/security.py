"""QR credential, audit log, and notification models."""

from datetime import datetime, timezone
from sqlalchemy.dialects import postgresql
from app.extensions import BaseModel, PK_TYPE, db


def _utcnow():
    return datetime.now(timezone.utc)


_JSON_VARIANT = db.JSON().with_variant(postgresql.JSONB(), "postgresql")


class StudentQRIdentifier(BaseModel):
    __tablename__ = "student_qr_identifiers"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    student_id = db.Column(
        db.BigInteger, db.ForeignKey("students.id", ondelete="RESTRICT"), nullable=False
    )
    identifier_hash = db.Column(db.Text, nullable=False, unique=True)
    issued_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    revoked_at = db.Column(db.DateTime(timezone=True))
    issued_by = db.Column(db.BigInteger, db.ForeignKey("users.id", ondelete="SET NULL"))

    __table_args__ = (
        db.Index("idx_qr_student_active", "student_id", "revoked_at"),
        db.Index(
            "uq_qr_one_active_per_student",
            "student_id",
            unique=True,
            sqlite_where=db.text("revoked_at IS NULL"),
            postgresql_where=db.text("revoked_at IS NULL"),
        ),
    )


class AuditLog(BaseModel):
    __tablename__ = "audit_logs"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    actor_user_id = db.Column(
        db.BigInteger, db.ForeignKey("users.id", ondelete="SET NULL")
    )
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(80), nullable=False)
    entity_id = db.Column(db.BigInteger)
    old_values = db.Column(_JSON_VARIANT)
    new_values = db.Column(_JSON_VARIANT)
    reason = db.Column(db.Text)
    occurred_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    __table_args__ = (
        db.Index("idx_audit_entity", "entity_type", "entity_id", "occurred_at"),
    )


class Notification(BaseModel):
    __tablename__ = "notifications"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.BigInteger, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    read_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    __table_args__ = (
        db.Index("idx_notifications_user_unread", "user_id", "read_at"),
    )
