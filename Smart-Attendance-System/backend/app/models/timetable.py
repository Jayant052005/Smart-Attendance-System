"""Timetable, holiday, and schedule exception models."""

from datetime import datetime, timezone
from app.extensions import BaseModel, PK_TYPE, db


def _utcnow():
    return datetime.now(timezone.utc)


class TimetableEntry(BaseModel):
    __tablename__ = "timetable_entries"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    class_id = db.Column(
        db.BigInteger, db.ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False
    )
    subject_id = db.Column(
        db.BigInteger, db.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False
    )
    teacher_id = db.Column(
        db.BigInteger, db.ForeignKey("teachers.id", ondelete="RESTRICT"), nullable=False
    )
    term_id = db.Column(
        db.BigInteger, db.ForeignKey("academic_terms.id", ondelete="RESTRICT"), nullable=False
    )
    day_of_week = db.Column(db.SmallInteger, nullable=False)
    starts_at = db.Column(db.Time, nullable=False)
    ends_at = db.Column(db.Time, nullable=False)
    room = db.Column(db.String(80))
    effective_from = db.Column(db.Date, nullable=False)
    effective_until = db.Column(db.Date)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    __table_args__ = (
        db.CheckConstraint("day_of_week BETWEEN 1 AND 7", name="ck_timetable_day"),
        db.CheckConstraint("ends_at > starts_at", name="ck_timetable_times"),
        db.CheckConstraint(
            "effective_until IS NULL OR effective_until >= effective_from",
            name="ck_timetable_effective_dates",
        ),
        db.Index("idx_timetable_class_day", "class_id", "day_of_week", "is_active"),
        db.Index("idx_timetable_teacher_day", "teacher_id", "day_of_week", "is_active"),
    )


class Holiday(BaseModel):
    __tablename__ = "holidays"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    holiday_date = db.Column(db.Date, nullable=False, unique=True)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text)
    created_by = db.Column(db.BigInteger, db.ForeignKey("users.id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)


class TimetableException(BaseModel):
    __tablename__ = "timetable_exceptions"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    timetable_entry_id = db.Column(
        db.BigInteger,
        db.ForeignKey("timetable_entries.id", ondelete="RESTRICT"),
        nullable=False,
    )
    exception_date = db.Column(db.Date, nullable=False)
    exception_type = db.Column(db.String(20), nullable=False)
    replacement_date = db.Column(db.Date)
    replacement_starts_at = db.Column(db.Time)
    replacement_ends_at = db.Column(db.Time)
    reason = db.Column(db.Text)
    created_by = db.Column(db.BigInteger, db.ForeignKey("users.id", ondelete="SET NULL"))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    __table_args__ = (
        db.CheckConstraint(
            "exception_type IN ('cancelled', 'rescheduled', 'extra_class')",
            name="ck_timetable_exception_type",
        ),
        db.CheckConstraint(
            "exception_type <> 'rescheduled' OR ("
            "replacement_date IS NOT NULL AND replacement_starts_at IS NOT NULL "
            "AND replacement_ends_at IS NOT NULL AND replacement_ends_at > replacement_starts_at)",
            name="ck_timetable_exception_rescheduled",
        ),
        db.UniqueConstraint(
            "timetable_entry_id", "exception_date", name="uq_timetable_exception_entry_date"
        ),
    )
