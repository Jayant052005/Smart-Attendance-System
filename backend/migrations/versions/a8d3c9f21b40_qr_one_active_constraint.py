"""Enforce one active QR identifier per student.

Revision ID: a8d3c9f21b40
Revises: ef1195165722
Create Date: 2026-12-14 00:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = "a8d3c9f21b40"
down_revision = "ef1195165722"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("student_qr_identifiers", schema=None) as batch_op:
        batch_op.create_index(
            "uq_qr_one_active_per_student",
            ["student_id"],
            unique=True,
            sqlite_where=sa.text("revoked_at IS NULL"),
            postgresql_where=sa.text("revoked_at IS NULL"),
        )


def downgrade():
    with op.batch_alter_table("student_qr_identifiers", schema=None) as batch_op:
        batch_op.drop_index("uq_qr_one_active_per_student")
