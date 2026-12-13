"""Teacher management, assignment, and teacher-scoped access module."""

from app.teachers.routes import admin_teachers_bp, teacher_portal_bp

__all__ = ["admin_teachers_bp", "teacher_portal_bp"]
