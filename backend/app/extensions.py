"""Shared Flask extensions instantiated once to avoid circular imports."""

from typing import Any
from flask_cors import CORS
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
cors = CORS()

# Typed as Any so static checkers allow keyword arguments on SQLAlchemy Column models
BaseModel: Any = db.Model

# BigInteger on PostgreSQL, auto-incrementing Integer on SQLite for local tests
PK_TYPE = db.BigInteger().with_variant(db.Integer(), "sqlite")
