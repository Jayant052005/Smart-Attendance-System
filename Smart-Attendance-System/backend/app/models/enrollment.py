"""Student enrollment and teacher assignment models."""

from datetime import date
from app.extensions import BaseModel, PK_TYPE, db


class StudentEnrollment(BaseModel):
    __tablename__ = "student_enrollments"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    student_id = db.Column(
        db.BigInteger, db.ForeignKey("students.id", ondelete="RESTRICT"), nullable=False
    )
    class_id = db.Column(
        db.BigInteger, db.ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False
    )
    term_id = db.Column(
        db.BigInteger, db.ForeignKey("academic_terms.id", ondelete="RESTRICT"), nullable=False
    )
    enrolled_on = db.Column(db.Date, nullable=False, default=date.today)
    ended_on = db.Column(db.Date)
    status = db.Column(db.String(20), nullable=False, default="active")

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('active', 'completed', 'withdrawn')",
            name="ck_student_enrollments_status",
        ),
        db.CheckConstraint(
            "ended_on IS NULL OR ended_on >= enrolled_on",
            name="ck_student_enrollments_dates",
        ),
        db.UniqueConstraint(
            "student_id", "class_id", "term_id", name="uq_student_enrollments_student_class_term"
        ),
        db.Index("idx_enrollments_class_status", "class_id", "status"),
    )


class TeacherAssignment(BaseModel):
    __tablename__ = "teacher_assignments"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    teacher_id = db.Column(
        db.BigInteger, db.ForeignKey("teachers.id", ondelete="RESTRICT"), nullable=False
    )
    class_id = db.Column(
        db.BigInteger, db.ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False
    )
    subject_id = db.Column(
        db.BigInteger, db.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False
    )
    term_id = db.Column(
        db.BigInteger, db.ForeignKey("academic_terms.id", ondelete="RESTRICT"), nullable=False
    )
    assigned_from = db.Column(db.Date)
    assigned_until = db.Column(db.Date)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    __table_args__ = (
        db.CheckConstraint(
            "assigned_until IS NULL OR assigned_from IS NULL OR assigned_until >= assigned_from",
            name="ck_teacher_assignments_dates",
        ),
        db.UniqueConstraint(
            "teacher_id",
            "class_id",
            "subject_id",
            "term_id",
            name="uq_teacher_assignments_unique",
        ),
        db.Index("idx_assignments_teacher_term", "teacher_id", "term_id", "is_active"),
    )
