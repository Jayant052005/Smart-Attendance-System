"""Student and Teacher profile models."""

from datetime import datetime, timezone
from app.extensions import BaseModel, PK_TYPE, db


def _utcnow():
    return datetime.now(timezone.utc)


class Student(BaseModel):
    __tablename__ = "students"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.BigInteger, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, unique=True
    )
    institutional_id = db.Column(db.String(60), nullable=False, unique=True)
    roll_number = db.Column(db.String(60), unique=True)
    admission_number = db.Column(db.String(60), unique=True)
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(20))
    admission_date = db.Column(db.Date)
    profile_photo_url = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    user = db.relationship("User", backref=db.backref("student_profile", uselist=False))


class Teacher(BaseModel):
    __tablename__ = "teachers"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.BigInteger, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, unique=True
    )
    employee_id = db.Column(db.String(60), nullable=False, unique=True)
    department_id = db.Column(
        db.BigInteger, db.ForeignKey("departments.id", ondelete="RESTRICT")
    )
    designation = db.Column(db.String(100))
    profile_photo_url = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    user = db.relationship("User", backref=db.backref("teacher_profile", uselist=False))
