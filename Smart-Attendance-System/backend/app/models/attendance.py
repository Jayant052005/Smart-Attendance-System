"""Class session, attendance record, and correction history models."""

from datetime import datetime, timezone
from app.extensions import BaseModel, PK_TYPE, db


def _utcnow():
    return datetime.now(timezone.utc)


class ClassSession(BaseModel):
    __tablename__ = "class_sessions"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    timetable_entry_id = db.Column(
        db.BigInteger,
        db.ForeignKey("timetable_entries.id", ondelete="RESTRICT"),
        nullable=False,
    )
    session_date = db.Column(db.Date, nullable=False)
    starts_at = db.Column(db.DateTime(timezone=True), nullable=False)
    ends_at = db.Column(db.DateTime(timezone=True), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="scheduled")
    not_conducted_reason = db.Column(db.Text)
    opened_at = db.Column(db.DateTime(timezone=True))
    submitted_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('scheduled', 'active', 'conducted', 'cancelled', 'not_conducted')",
            name="ck_class_sessions_status",
        ),
        db.CheckConstraint("ends_at > starts_at", name="ck_class_sessions_times"),
        db.CheckConstraint(
            "status <> 'not_conducted' OR ("
            "not_conducted_reason IS NOT NULL AND LENGTH(TRIM(not_conducted_reason)) > 0)",
            name="ck_class_sessions_reason",
        ),
        db.UniqueConstraint(
            "timetable_entry_id", "session_date", name="uq_class_sessions_entry_date"
        ),
        db.Index("idx_sessions_date_status", "session_date", "status"),
    )


class AttendanceRecord(BaseModel):
    __tablename__ = "attendance_records"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    session_id = db.Column(
        db.BigInteger, db.ForeignKey("class_sessions.id", ondelete="RESTRICT"), nullable=False
    )
    student_id = db.Column(
        db.BigInteger, db.ForeignKey("students.id", ondelete="RESTRICT"), nullable=False
    )
    status = db.Column(db.String(20), nullable=False)
    capture_method = db.Column(db.String(20), nullable=False)
    note = db.Column(db.Text)
    recorded_by = db.Column(
        db.BigInteger, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    recorded_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    __table_args__ = (
        db.CheckConstraint("status IN ('present', 'absent')", name="ck_attendance_status"),
        db.CheckConstraint(
            "capture_method IN ('qr', 'manual')", name="ck_attendance_capture_method"
        ),
        db.UniqueConstraint("session_id", "student_id", name="uq_attendance_session_student"),
        db.Index("idx_attendance_student", "student_id", "recorded_at"),
        db.Index("idx_attendance_session", "session_id"),
    )


class AttendanceCorrection(BaseModel):
    __tablename__ = "attendance_corrections"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    attendance_record_id = db.Column(
        db.BigInteger,
        db.ForeignKey("attendance_records.id", ondelete="RESTRICT"),
        nullable=False,
    )
    old_status = db.Column(db.String(20), nullable=False)
    new_status = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    corrected_by = db.Column(
        db.BigInteger, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    corrected_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
