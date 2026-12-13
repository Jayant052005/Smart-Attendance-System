# Phase 2 – Backend & Database: Automatic Student Classification & Role-Based Class-Wise Access

> Extracted from `to do 1.txt` (Phase 1 frontend is complete). Do not touch backend code or database schema until Phase 2 begins.

## 2.1 Automatic Student Classification (Server-Side Persistence)
- Automatically identify or resolve the student's Department, Course, Semester, Class, and Section on the server.
- Save the student information in the PostgreSQL database.
- Automatically assign the student to the appropriate class based on selected academic details regardless of registration order.
- Enforce duplicate prevention (unique constraints on Student ID / Roll Number and Email) in SQL.
- Return authoritative class-wise student counts and preserve original session attendance records during student transfers.

## 2.2 Backend Authorization and Security
Implement authorization at the backend level, not just by hiding frontend buttons:
- Create a teacher-to-class assignment relationship in the SQL database.
- Verify the authenticated teacher's ID on every class-related API request.
- Validate class ownership before returning student records.
- Reject unauthorized requests with HTTP `403 Forbidden`.
- Never trust a class ID supplied by the frontend without checking teacher permissions.
- Prevent teachers from modifying student registration details unless explicitly granted permission.
- Super Admin retains full student and class management privileges.
- Maintain audit logs for class assignments and student transfers.

## 2.3 SQL Database Requirements (PostgreSQL & SQLAlchemy)
Create or update these tables with proper foreign keys, indexes, and unique constraints:

### `students`
- `id`, `user_id`, `student_id`, `full_name`, `email`, `phone`, `department_id`, `program_id`, `semester`, `class_id`, `section`, `academic_session`, `admission_date`, `status`

### `classes`
- `id`, `class_name`, `department_id`, `program_id`, `semester`, `section`, `academic_session`

### `teacher_assignments`
- `id`, `teacher_id`, `class_id`, `assigned_by`, `assigned_at`, `is_active`

## 2.4 Backend API Endpoints
Super Admin:
- `POST /api/v1/admin/students`
- `GET /api/v1/admin/students`
- `PUT /api/v1/admin/students/{id}`
- `GET /api/v1/admin/classes`
- `GET /api/v1/admin/classes/{id}/students`
- `POST /api/v1/admin/teacher-assignments`
- `GET /api/v1/admin/students/export` (Excel/PDF/CSV server export)

Teacher (all endpoints must verify teacher class assignment before returning data):
- `GET /api/v1/teachers/me/classes`
- `GET /api/v1/teachers/me/classes/{class_id}/students`
- `GET /api/v1/teachers/me/classes/{class_id}/students/{student_id}`
- `GET /api/v1/teachers/me/classes/{class_id}/attendance`

## 2.5 End-to-End Phase 2 Acceptance Verification
1. Super Admin can register students in any order and persist to PostgreSQL.
2. Students are automatically organized by academic class details and counts update in DB.
3. Teachers see only their assigned classes and cannot access unassigned classes via tampered API URLs or parameters (`403 Forbidden`).
4. Super Admin can assign/reassign teachers to classes and transfer students with audit logs while preserving historical session attendance records.
5. Full compatibility with the existing PostgreSQL database and attendance workflows.
