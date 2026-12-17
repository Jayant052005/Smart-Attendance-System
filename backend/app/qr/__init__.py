"""QR identity generation, retrieval, revocation, rotation, and backfill module."""

from app.qr.routes import admin_qr_bp, student_qr_bp

__all__ = ["admin_qr_bp", "student_qr_bp"]
