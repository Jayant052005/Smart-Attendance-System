"""Academic structure models: departments, programs, terms, classes, subjects."""

from datetime import datetime, timezone
from app.extensions import BaseModel, PK_TYPE, db


def _utcnow():
    return datetime.now(timezone.utc)


class Department(BaseModel):
    __tablename__ = "departments"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    program_id = db.Column(
        db.BigInteger,
        db.ForeignKey("programs.id", ondelete="RESTRICT", use_alter=True, name="fk_departments_program"),
        nullable=True,
    )
    name = db.Column(db.String(120), nullable=False, unique=True)
    code = db.Column(db.String(30), unique=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class Program(BaseModel):
    __tablename__ = "programs"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    department_id = db.Column(
        db.BigInteger, db.ForeignKey("departments.id", ondelete="RESTRICT")
    )
    name = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(30), nullable=False, unique=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class AcademicTerm(BaseModel):
    __tablename__ = "academic_terms"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    program_id = db.Column(
        db.BigInteger, db.ForeignKey("programs.id", ondelete="RESTRICT"), nullable=True
    )
    department_id = db.Column(
        db.BigInteger, db.ForeignKey("departments.id", ondelete="RESTRICT"), nullable=True
    )
    name = db.Column(db.String(100), nullable=False)
    academic_year = db.Column(db.String(20), nullable=False)
    semester_number = db.Column(db.SmallInteger)
    starts_on = db.Column(db.Date, nullable=False)
    ends_on = db.Column(db.Date, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    __table_args__ = (
        db.CheckConstraint("ends_on >= starts_on", name="ck_academic_terms_dates"),
        db.UniqueConstraint(
            "program_id",
            "department_id",
            "name",
            "academic_year",
            name="uq_academic_terms_scope_name_year",
        ),
    )


class AcademicClass(BaseModel):
    __tablename__ = "classes"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    department_id = db.Column(
        db.BigInteger, db.ForeignKey("departments.id", ondelete="RESTRICT")
    )
    program_id = db.Column(
        db.BigInteger, db.ForeignKey("programs.id", ondelete="RESTRICT")
    )
    term_id = db.Column(
        db.BigInteger, db.ForeignKey("academic_terms.id", ondelete="RESTRICT"), nullable=False
    )
    name = db.Column(db.String(160), nullable=False)
    batch_label = db.Column(db.String(80))
    section = db.Column(db.String(30))
    capacity = db.Column(db.Integer)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    __table_args__ = (
        db.UniqueConstraint("term_id", "name", "section", name="uq_classes_term_name_section"),
    )


class Subject(BaseModel):
    __tablename__ = "subjects"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    program_id = db.Column(
        db.BigInteger, db.ForeignKey("programs.id", ondelete="RESTRICT")
    )
    term_id = db.Column(
        db.BigInteger, db.ForeignKey("academic_terms.id", ondelete="RESTRICT"), nullable=False
    )
    name = db.Column(db.String(150), nullable=False)
    code = db.Column(db.String(40), nullable=False)
    credits = db.Column(db.SmallInteger)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    __table_args__ = (
        db.UniqueConstraint("term_id", "code", name="uq_subjects_term_code"),
    )
