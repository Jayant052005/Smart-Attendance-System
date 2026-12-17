"""Central export of all SQLAlchemy models for Flask-Migrate discovery."""

from app.models.academic import AcademicClass, AcademicTerm, Department, Program, Subject
from app.models.attendance import AttendanceCorrection, AttendanceRecord, ClassSession
from app.models.enrollment import StudentEnrollment, TeacherAssignment
from app.models.profiles import Student, Teacher
from app.models.security import AuditLog, Notification, StudentQRIdentifier
from app.models.timetable import Holiday, TimetableEntry, TimetableException
from app.models.user import User

__all__ = [
    "AcademicClass",
    "AcademicTerm",
    "AttendanceCorrection",
    "AttendanceRecord",
    "AuditLog",
    "ClassSession",
    "Department",
    "Holiday",
    "Notification",
    "Program",
    "Student",
    "StudentEnrollment",
    "StudentQRIdentifier",
    "Subject",
    "Teacher",
    "TeacherAssignment",
    "TimetableEntry",
    "TimetableException",
    "User",
]
