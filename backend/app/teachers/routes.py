"""Admin Teacher/Assignment API routes and Teacher-scoped API routes."""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.errors import ApiError
from app.extensions import db
from app.models.profiles import Teacher
from app.pagination import filter_and_paginate
from app.security.audit import record_audit_log
from app.security.authz import get_authenticated_teacher, require_admin, require_roles
from app.teachers.services import (
    create_teacher_assignment,
    deactivate_assignment,
    get_assigned_class_student_detail,
    get_assigned_class_students,
    get_my_assigned_classes,
    get_my_assignments,
    get_my_timetable,
    list_assignments,
    list_teachers,
    register_teacher,
    serialize_teacher,
    set_teacher_status,
    update_teacher,
)

admin_teachers_bp = Blueprint("admin_teachers", __name__, url_prefix="/admin")
teacher_portal_bp = Blueprint("teacher_portal", __name__)


def _extract_is_active(payload: dict) -> bool:
    if "isActive" in payload:
        return bool(payload["isActive"])
    if "status" in payload:
        return str(payload["status"]).strip().lower() == "active"
    raise ApiError("Provide isActive or status.", status_code=422, code="VALIDATION_ERROR")


# --- Admin Teacher Management ---
@admin_teachers_bp.get("/teachers")
@require_admin
def list_teachers_route():
    return jsonify(list_teachers(request.args)), 200


@admin_teachers_bp.post("/teachers")
@require_admin
def create_teacher_route():
    item = register_teacher(request.get_json(silent=True) or {}, actor_user_id=current_user.id)
    return jsonify({"item": item}), 201


@admin_teachers_bp.get("/teachers/<int:teacher_id>")
@require_admin
def get_teacher_route(teacher_id: int):
    teacher = db.session.get(Teacher, teacher_id)
    if not teacher:
        raise ApiError("Teacher not found.", status_code=404, code="NOT_FOUND")
    return jsonify({"item": serialize_teacher(teacher)}), 200


@admin_teachers_bp.put("/teachers/<int:teacher_id>")
@require_admin
def update_teacher_route(teacher_id: int):
    item = update_teacher(teacher_id, request.get_json(silent=True) or {}, actor_user_id=current_user.id)
    return jsonify({"item": item}), 200


@admin_teachers_bp.patch("/teachers/<int:teacher_id>")
@admin_teachers_bp.patch("/teachers/<int:teacher_id>/status")
@require_admin
def status_teacher_route(teacher_id: int):
    is_active = _extract_is_active(request.get_json(silent=True) or {})
    return jsonify({"item": set_teacher_status(teacher_id, is_active, current_user.id)}), 200


# --- Admin Teacher Assignments ---
@admin_teachers_bp.get("/assignments")
@require_admin
def list_assignments_route():
    return jsonify(
        filter_and_paginate(
            list_assignments(request.args),
            request.args,
            search_fields=("teacherName", "employeeCode", "className", "subjectCode", "subjectName"),
        )
    ), 200


@admin_teachers_bp.post("/assignments")
@admin_teachers_bp.post("/teacher-assignments")
@require_admin
def create_assignment_route():
    item = create_teacher_assignment(request.get_json(silent=True) or {}, actor_user_id=current_user.id)
    return jsonify({"item": item}), 201


@admin_teachers_bp.get("/teachers/<int:teacher_id>/assignments")
@require_admin
def list_specific_teacher_assignments_route(teacher_id: int):
    if not db.session.get(Teacher, teacher_id):
        raise ApiError("Teacher not found.", status_code=404, code="NOT_FOUND")
    return jsonify(
        filter_and_paginate(
            list_assignments({"teacherId": teacher_id}),
            request.args,
            search_fields=("className", "subjectCode", "subjectName"),
        )
    ), 200


@admin_teachers_bp.post("/teachers/<int:teacher_id>/assignments")
@require_admin
def assign_specific_teacher_route(teacher_id: int):
    item = create_teacher_assignment(
        request.get_json(silent=True) or {},
        actor_user_id=current_user.id,
        teacher_id_override=teacher_id,
    )
    return jsonify({"item": item}), 201


@admin_teachers_bp.delete("/assignments/<int:assignment_id>")
@require_admin
def delete_assignment_route(assignment_id: int):
    item = deactivate_assignment(assignment_id, actor_user_id=current_user.id)
    return jsonify({"ok": True, "item": item}), 200


# --- Teacher-Scoped Portal Routes ---
@teacher_portal_bp.get("/teachers/me/assignments")
@teacher_portal_bp.get("/teacher/me/assignments")
@require_roles("teacher")
def my_assignments_route():
    return jsonify(
        filter_and_paginate(
            get_my_assignments(),
            request.args,
            search_fields=("className", "subjectCode", "subjectName"),
        )
    ), 200


@teacher_portal_bp.get("/teachers/me/classes")
@teacher_portal_bp.get("/teacher/classes")
@require_roles("teacher")
def my_classes_route():
    return jsonify(
        filter_and_paginate(
            get_my_assigned_classes(),
            request.args,
            search_fields=("name", "batch", "section", "departmentName"),
        )
    ), 200


@teacher_portal_bp.get("/teachers/me/classes/<int:class_id>/students")
@require_roles("teacher")
def my_class_students_route(class_id: int):
    raw_subj = request.args.get("subjectId")
    subject_id = int(raw_subj) if raw_subj and str(raw_subj).isdigit() else None
    data = get_assigned_class_students(
        class_id,
        search_q=request.args.get("q"),
        subject_id=subject_id,
    )
    paged = filter_and_paginate(data["items"], request.args, search_fields=("name", "rollNumber", "institutionalId", "email"))
    data.update(paged)
    return jsonify(data), 200


@teacher_portal_bp.get("/teachers/me/classes/<int:class_id>/students/<int:student_id>")
@require_roles("teacher")
def my_class_student_detail_route(class_id: int, student_id: int):
    raw_subj = request.args.get("subjectId")
    subject_id = int(raw_subj) if raw_subj and str(raw_subj).isdigit() else None
    return jsonify(get_assigned_class_student_detail(class_id, student_id, subject_id=subject_id)), 200


@teacher_portal_bp.get("/teachers/me/timetable")
@teacher_portal_bp.get("/teacher/timetable")
@require_roles("teacher")
def my_timetable_route():
    items = get_my_timetable()
    day_names = {1: "Monday", 2: "Tuesday", 3: "Wednesday", 4: "Thursday", 5: "Friday", 6: "Saturday", 7: "Sunday"}
    weekly: dict[str, list[dict]] = {name: [] for name in day_names.values()}
    for slot in items:
        d_name = day_names.get(slot.get("dayOfWeek"))
        if d_name:
            weekly[d_name].append(slot)
    paged = filter_and_paginate(items, request.args, search_fields=("className", "subjectCode", "subjectName", "room"))
    paged["weeklyTimetable"] = weekly
    return jsonify(paged), 200


@teacher_portal_bp.get("/teacher/dashboard")
@require_roles("teacher")
def teacher_dashboard_route():
    from app.notifications.services import list_user_notifications
    from app.sessions.services import get_teacher_sessions_payload

    teacher = get_authenticated_teacher()
    sessions_data = get_teacher_sessions_payload(request.args)
    notifs = list_user_notifications(current_user.id)
    return jsonify(
        {
            "profile": serialize_teacher(teacher),
            "assignedSessions": sessions_data["assignedSessions"],
            "rosters": sessions_data["rosters"],
            "assignedClasses": get_my_assigned_classes(),
            "holidayToday": sessions_data.get("holidayToday"),
            "recentActivity": notifs["items"][:10],
            "unreadNotifications": notifs["unreadCount"],
        }
    ), 200


@teacher_portal_bp.get("/teacher/profile")
@require_roles("teacher")
def get_teacher_profile_route():
    from app.models.academic import Subject
    from app.models.enrollment import TeacherAssignment

    teacher = get_authenticated_teacher()
    profile = serialize_teacher(teacher)
    subjs = (
        db.session.query(Subject)
        .join(TeacherAssignment, TeacherAssignment.subject_id == Subject.id)
        .filter(TeacherAssignment.teacher_id == teacher.id, TeacherAssignment.is_active.is_(True))
        .distinct()
        .order_by(Subject.code.asc())
        .all()
    )
    profile["assignedSubjects"] = ", ".join(f"{s.code} — {s.name}" for s in subjs)
    return jsonify({"profile": profile}), 200


@teacher_portal_bp.put("/teacher/profile")
@require_roles("teacher")
def update_teacher_profile_route():
    teacher = get_authenticated_teacher()
    payload = request.get_json(silent=True) or {}
    old_snap = serialize_teacher(teacher)
    if "phone" in payload:
        teacher.user.phone = str(payload.get("phone") or "").strip() or None
    if "designation" in payload:
        teacher.designation = str(payload.get("designation") or "").strip() or None
    if "name" in payload and str(payload.get("name") or "").strip():
        teacher.user.full_name = str(payload["name"]).strip()
    record_audit_log(
        actor_user_id=current_user.id,
        action="teacher.profile_updated",
        entity_type="teacher",
        entity_id=teacher.id,
        old_values=old_snap,
        new_values=serialize_teacher(teacher),
    )
    db.session.commit()
    return jsonify({"profile": serialize_teacher(teacher)}), 200
