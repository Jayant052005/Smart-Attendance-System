"""Role-based and record-level authorization helpers."""

from functools import wraps
from flask_login import current_user

from app.errors import ApiError
from app.models.enrollment import TeacherAssignment
from app.models.profiles import Student, Teacher


def _ensure_active_user():
    if not current_user.is_authenticated:
        raise ApiError("Authentication required.", status_code=401, code="UNAUTHORIZED")
    if not current_user.is_active:
        raise ApiError("Account is inactive.", status_code=403, code="ACCOUNT_INACTIVE")


def require_roles(*allowed_roles: str):
    """Decorator enforcing authenticated session and authoritative DB role."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            _ensure_active_user()
            if current_user.role not in allowed_roles:
                raise ApiError(
                    "You do not have permission to perform this action.",
                    status_code=403,
                    code="FORBIDDEN",
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def require_admin(fn):
    """Decorator restricting endpoint access to Super Admin."""
    return require_roles("admin")(fn)


def get_authenticated_teacher() -> Teacher:
    _ensure_active_user()
    if current_user.role != "teacher":
        raise ApiError("Teacher access required.", status_code=403, code="FORBIDDEN")
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher:
        raise ApiError("Teacher profile not found.", status_code=403, code="FORBIDDEN")
    return teacher


def require_teacher_class_access(class_id: int, subject_id: int | None = None) -> Teacher:
    """Verifies teacher has an active assignment to `class_id` (and optional `subject_id`)."""
    teacher = get_authenticated_teacher()
    query = TeacherAssignment.query.filter_by(
        teacher_id=teacher.id,
        class_id=class_id,
        is_active=True,
    )
    if subject_id is not None:
        query = query.filter_by(subject_id=subject_id)

    if not query.first():
        raise ApiError(
            "You are not assigned to access this class.",
            status_code=403,
            code="FORBIDDEN",
        )
    return teacher


def get_authenticated_student() -> Student:
    _ensure_active_user()
    if current_user.role != "student":
        raise ApiError("Student access required.", status_code=403, code="FORBIDDEN")
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        raise ApiError("Student profile not found.", status_code=403, code="FORBIDDEN")
    return student


def require_student_ownership(student_id: int) -> Student:
    """Verifies an authenticated student can only access their own record."""
    student = get_authenticated_student()
    if student.id != student_id:
        raise ApiError(
            "Students can only access their own records.",
            status_code=403,
            code="FORBIDDEN",
        )
    return student
