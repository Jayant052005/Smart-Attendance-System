"""User authentication model."""

from datetime import datetime, timezone
from typing import Any
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import BaseModel, PK_TYPE, db


def _utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, BaseModel):
    __tablename__ = "users"

    id = db.Column(PK_TYPE, primary_key=True, autoincrement=True)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.Text, nullable=False)
    role = db.Column(db.String(20), nullable=False)
    full_name = db.Column(db.String(160), nullable=False)
    phone = db.Column(db.String(30))
    is_active: Any = db.Column(db.Boolean, nullable=False, default=True)
    last_login_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    __table_args__ = (
        db.CheckConstraint("role IN ('student', 'teacher', 'admin')", name="ck_users_role"),
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)
