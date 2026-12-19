"""Admin Academic Structure API routes."""

from flask import Blueprint, jsonify, request
from flask_login import current_user

from app.academics.services import (
    generate_terms,
    get_class_students_for_admin,
    list_classes,
    list_departments,
    list_programs,
    list_subjects,
    list_terms,
    save_class,
    save_department,
    save_program,
    save_subject,
    save_term,
    set_class_status,
    set_department_status,
    set_program_status,
    set_subject_status,
    set_term_status,
)
from app.errors import ApiError
from app.pagination import filter_and_paginate
from app.security.authz import require_admin

admin_academics_bp = Blueprint("admin_academics", __name__, url_prefix="/admin")


def _extract_is_active(payload: dict) -> bool:
    if "isActive" in payload:
        return bool(payload["isActive"])
    if "status" in payload:
        return str(payload["status"]).strip().lower() == "active"
    raise ApiError("Provide isActive or status.", status_code=422, code="VALIDATION_ERROR")


# --- Departments ---
@admin_academics_bp.get("/departments")
@require_admin
def list_departments_route():
    return jsonify(filter_and_paginate(list_departments(), request.args, search_fields=("name", "code"))), 200


@admin_academics_bp.post("/departments")
@require_admin
def create_department_route():
    item = save_department(None, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 201


@admin_academics_bp.put("/departments/<int:dept_id>")
@require_admin
def update_department_route(dept_id: int):
    item = save_department(dept_id, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 200


@admin_academics_bp.patch("/departments/<int:dept_id>")
@admin_academics_bp.patch("/departments/<int:dept_id>/status")
@require_admin
def status_department_route(dept_id: int):
    is_active = _extract_is_active(request.get_json(silent=True) or {})
    return jsonify({"item": set_department_status(dept_id, is_active, current_user.id)}), 200


# --- Programs ---
@admin_academics_bp.get("/programs")
@require_admin
def list_programs_route():
    return jsonify(filter_and_paginate(list_programs(), request.args, search_fields=("name", "code"))), 200


@admin_academics_bp.post("/programs")
@require_admin
def create_program_route():
    item = save_program(None, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 201


@admin_academics_bp.put("/programs/<int:prog_id>")
@require_admin
def update_program_route(prog_id: int):
    item = save_program(prog_id, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 200


@admin_academics_bp.patch("/programs/<int:prog_id>")
@admin_academics_bp.patch("/programs/<int:prog_id>/status")
@require_admin
def status_program_route(prog_id: int):
    is_active = _extract_is_active(request.get_json(silent=True) or {})
    return jsonify({"item": set_program_status(prog_id, is_active, current_user.id)}), 200


# --- Academic Terms / Semesters ---
@admin_academics_bp.get("/terms")
@admin_academics_bp.get("/semesters")
@require_admin
def list_terms_route():
    return jsonify(filter_and_paginate(list_terms(), request.args, search_fields=("name", "academicYear"))), 200


@admin_academics_bp.post("/terms")
@admin_academics_bp.post("/semesters")
@require_admin
def create_term_route():
    payload = request.get_json(silent=True) or {}
    if payload.get("semesterCount") is not None:
        items = generate_terms(payload, current_user.id)
        return jsonify({"items": items, "item": items[0]}), 201
    item = save_term(None, payload, current_user.id)
    return jsonify({"item": item}), 201


@admin_academics_bp.put("/terms/<int:term_id>")
@admin_academics_bp.put("/semesters/<int:term_id>")
@require_admin
def update_term_route(term_id: int):
    item = save_term(term_id, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 200


@admin_academics_bp.patch("/terms/<int:term_id>")
@admin_academics_bp.patch("/semesters/<int:term_id>")
@admin_academics_bp.patch("/terms/<int:term_id>/status")
@admin_academics_bp.patch("/semesters/<int:term_id>/status")
@require_admin
def status_term_route(term_id: int):
    is_active = _extract_is_active(request.get_json(silent=True) or {})
    return jsonify({"item": set_term_status(term_id, is_active, current_user.id)}), 200


# --- Classes & Batches ---
@admin_academics_bp.get("/classes")
@require_admin
def list_classes_route():
    paged = filter_and_paginate(list_classes(), request.args, search_fields=("name", "batch", "section", "departmentName", "programName"))
    paged["semesters"] = list_terms()
    return jsonify(paged), 200


@admin_academics_bp.post("/classes")
@require_admin
def create_class_route():
    item = save_class(None, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 201


@admin_academics_bp.put("/classes/<int:class_id>")
@require_admin
def update_class_route(class_id: int):
    item = save_class(class_id, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 200


@admin_academics_bp.patch("/classes/<int:class_id>")
@admin_academics_bp.patch("/classes/<int:class_id>/status")
@require_admin
def status_class_route(class_id: int):
    is_active = _extract_is_active(request.get_json(silent=True) or {})
    return jsonify({"item": set_class_status(class_id, is_active, current_user.id)}), 200


@admin_academics_bp.get("/classes/<int:class_id>/students")
@require_admin
def get_class_students_route(class_id: int):
    data = get_class_students_for_admin(class_id)
    paged = filter_and_paginate(data["items"], request.args, search_fields=("name", "rollNumber", "institutionalId", "email"))
    data.update(paged)
    return jsonify(data), 200


# --- Subjects ---
@admin_academics_bp.get("/subjects")
@require_admin
def list_subjects_route():
    paged = filter_and_paginate(list_subjects(), request.args, search_fields=("code", "name"))
    paged["semesters"] = list_terms()
    return jsonify(paged), 200


@admin_academics_bp.post("/subjects")
@require_admin
def create_subject_route():
    item = save_subject(None, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 201


@admin_academics_bp.put("/subjects/<int:subject_id>")
@require_admin
def update_subject_route(subject_id: int):
    item = save_subject(subject_id, request.get_json(silent=True) or {}, current_user.id)
    return jsonify({"item": item}), 200


@admin_academics_bp.patch("/subjects/<int:subject_id>")
@admin_academics_bp.patch("/subjects/<int:subject_id>/status")
@require_admin
def status_subject_route(subject_id: int):
    is_active = _extract_is_active(request.get_json(silent=True) or {})
    return jsonify({"item": set_subject_status(subject_id, is_active, current_user.id)}), 200


@admin_academics_bp.get("/classes-overview")
@require_admin
def get_classes_overview_route():
    from app.teachers.services import list_assignments, list_teachers

    teachers_res = list_teachers({"perPage": 200})
    return jsonify(
        {
            "classes": list_classes(),
            "semesters": list_terms(),
            "departments": list_departments(),
            "programs": list_programs(),
            "teachers": teachers_res["items"],
            "subjects": list_subjects(),
            "assignments": list_assignments({}),
        }
    ), 200


@admin_academics_bp.get("/academic-catalog")
@require_admin
def get_academic_catalog_route():
    return jsonify(
        {
            "departments": list_departments(),
            "programs": list_programs(),
            "subjects": list_subjects(),
            "semesters": list_terms(),
            "classes": list_classes(),
        }
    ), 200
