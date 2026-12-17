
# Database Schema Documentation

## 1. Database Overview

Database: PostgreSQL

ORM: SQLAlchemy

Migration: Flask-Migrate

The database stores users, students, teachers, academic structures, enrollments, assignments, timetable records, attendance sessions, attendance records, QR identities and audit history.

## 2. Main Tables

### users
Stores authentication accounts.

Suggested fields:
- id
- username
- email
- password_hash
- role
- is_active
- created_at
- updated_at

Roles:
- SUPER_ADMIN
- TEACHER
- STUDENT

### departments
Stores college departments.

Fields:
- id
- department_name
- department_code
- is_active

### programs
Stores courses and academic programmes.

Fields:
- id
- department_id
- program_name
- program_code
- duration

### academic_sessions
Stores academic years.

Fields:
- id
- session_name
- start_date
- end_date
- is_active

### semesters
Stores semester information.

Fields:
- id
- program_id
- semester_number
- semester_name

### classes
Represents a class or section within an academic context.

Fields:
- id
- department_id
- program_id
- semester_id
- academic_session_id
- section_name
- is_active

### students
Stores student profiles.

Fields:
- id
- user_id
- roll_number
- full_name
- date_of_birth
- gender
- phone
- email
- admission_number
- is_active
- created_at
- updated_at

Roll numbers and admission numbers must follow institutional uniqueness rules.

### teachers
Stores teacher profiles.

Fields:
- id
- user_id
- employee_number
- full_name
- phone
- email
- is_active

### student_enrollments
Associates students with classes.

Fields:
- id
- student_id
- class_id
- academic_session_id
- enrollment_date
- status
- end_date

A student may have historical enrollments. Do not overwrite old enrollment history when a student transfers.

### subjects
Stores academic subjects.

Fields:
- id
- subject_name
- subject_code
- program_id
- semester_id
- is_active

### teacher_assignments
Associates teachers with classes and subjects.

Fields:
- id
- teacher_id
- class_id
- subject_id
- academic_session_id
- is_active

### timetable_entries
Stores scheduled periods.

Fields:
- id
- class_id
- subject_id
- teacher_id
- day_of_week
- start_time
- end_time
- room
- effective_from
- effective_until

### holidays
Stores holidays and non-working dates.

Fields:
- id
- holiday_name
- holiday_date
- description

### class_sessions
Stores actual class occurrences.

Fields:
- id
- class_id
- subject_id
- teacher_id
- timetable_entry_id
- session_date
- start_time
- end_time
- status
- created_at
- closed_at

Possible statuses:
- SCHEDULED
- ACTIVE
- COMPLETED
- CANCELLED
- NOT_CONDUCTED

A class session is the parent record for attendance.

### student_qr_identifiers
Stores student QR credentials.

Fields:
- id
- student_id
- credential_hash
- status
- created_at
- revoked_at
- rotated_at

Requirements:
- Credential must be unique.
- Store a secure hash rather than a reusable raw secret.
- Support revocation.
- Maintain credential history.
- Only one active credential per student unless the institution explicitly supports multiple devices.

### attendance_records
Stores attendance for each student and class session.

Fields:
- id
- student_id
- class_session_id
- status
- capture_method
- marked_by
- marked_at
- note
- updated_at

Possible statuses:
- PRESENT
- ABSENT
- LATE
- EXCUSED

Capture methods:
- QR
- MANUAL

Add a unique database constraint on:
(student_id, class_session_id)

### attendance_corrections
Stores correction history.

Fields:
- id
- attendance_record_id
- previous_status
- new_status
- reason
- changed_by
- changed_at

### audit_logs
Stores important system actions.

Fields:
- id
- actor_user_id
- action
- entity_type
- entity_id
- old_values
- new_values
- ip_address
- created_at

### notifications
Stores user notifications.

Fields:
- id
- user_id
- title
- message
- is_read
- created_at

## 3. Important Relationships

- User has one role.
- Student belongs to a user account.
- Teacher belongs to a user account.
- Student has enrollments.
- Enrollment belongs to a class and academic session.
- Teacher has assignments.
- Class has subjects through timetable and assignment relationships.
- Class session belongs to a class, subject and teacher.
- Attendance record belongs to a student and class session.
- QR identifier belongs to a student.
- Audit log belongs to an acting user where available.

## 4. Critical Constraints

1. One attendance record per student per session.
2. Unique QR credential hashes.
3. Unique active student enrollment according to academic policy.
4. Teacher assignments must reference valid classes and subjects.
5. Attendance must reference an existing class session.
6. Cancelled sessions must not generate student absences.
7. Student transfers must preserve old enrollment and attendance history.
8. QR rotation must not delete attendance records.

## 5. Migration Rules

Before applying migrations:
- Inspect existing table and column names.
- Compare the current database with this design.
- Reuse existing tables.
- Back up production data.
- Test migrations on a development database.
- Preserve existing attendance history.
- Make QR backfill operations idempotent.
