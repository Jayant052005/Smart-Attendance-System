
# Backend Implementation Tasks

## Phase 1: Existing Project Inspection

- [x] Inspect current Flask application.
- [x] Inspect PostgreSQL database.
- [x] Inspect SQLAlchemy models.
- [x] Inspect Flask routes and blueprints.
- [x] Inspect authentication and authorization.
- [x] Inspect current attendance implementation.
- [x] Locate the old QR workflow.
- [x] Identify existing QR identifier storage.
- [x] Prepare a migration plan.

## Phase 1B: Flask Foundation & Database Setup

- [x] Create Flask application factory and configuration.
- [x] Configure SQLAlchemy and Flask-Migrate.
- [x] Add `/api/v1` blueprints, centralized error handlers, and logging.
- [x] Add `.env.example` without real secrets.
- [x] Implement core SQLAlchemy models (`users`, `departments`, `programs`, `academic_terms`, `classes`, `students`, `teachers`, `subjects`, `student_enrollments`, `teacher_assignments`, `timetable_entries`, `holidays`, `timetable_exceptions`, `class_sessions`, `attendance_records`, `student_qr_identifiers`, `audit_logs`, `notifications`).
- [x] Add database constraints, indexes, and initial migration.

## Phase 2: Authentication and Authorization

- [x] Verify login, logout, and current-user (`/auth/me`) implementation.
- [x] Verify secure password hashing and session lifecycle.
- [x] Implement CSRF protection for cookie-authenticated writes.
- [x] Verify role-based access and record-level permission checks.
- [x] Add or correct teacher assignment authorization.
- [x] Add student ownership checks.
- [x] Add administrator permissions.
- [x] Implement login throttling and safe error responses.
- [x] Test unauthorized requests.

## Phase 3: Student Management

- [x] Implement student registration.
- [x] Implement automatic academic classification.
- [x] Implement student search and filters.
- [x] Implement student editing.
- [x] Implement student deactivation.
- [x] Implement student transfer.
- [x] Preserve historical enrollment records.

## Phase 4: QR Identity Generation

- [x] Reuse or update student_qr_identifiers.
- [x] Implement secure credential generation.
- [x] Generate credentials during student registration.
- [x] Store credential hashes.
- [x] Implement student-owned QR retrieval.
- [x] Implement QR revocation.
- [x] Implement QR rotation.
- [x] Backfill QR identities for existing students.
- [x] Test duplicate prevention.

## Phase 5: Academic Setup & Teacher Assignments

- [x] Implement department, program, semester/term, class, batch, and subject management.
- [x] Implement timetable, holiday, and schedule exception management with conflict validation.
- [x] Implement teacher registration.
- [x] Implement class assignments.
- [x] Implement subject assignments.
- [x] Implement assigned-class listing.
- [x] Enforce assignment checks in every relevant endpoint.

## Phase 6: Attendance Sessions

- [x] Reuse existing class_sessions.
- [x] Generate class sessions from timetable applying `Asia/Kolkata` timezone, weekends, holidays, and exceptions (preventing duplicates).
- [x] Implement session creation.
- [x] Validate teacher assignment.
- [x] Implement session activation.
- [x] Implement session closure.
- [x] Implement cancelled/not-conducted status.
- [x] Preserve session history.

## Phase 7: QR Attendance

- [x] Remove old teacher-generated QR attendance workflow.
- [x] Implement student QR scanning endpoint.
- [x] Resolve QR credential to student.
- [x] Verify student status.
- [x] Verify class membership.
- [x] Verify teacher authorization.
- [x] Verify active session.
- [x] Prevent duplicate scans.
- [x] Save attendance transactionally.
- [x] Return safe student display information.

## Phase 8: Manual Attendance

- [ ] Implement class roster endpoint.
- [ ] Implement manual attendance submission.
- [ ] Validate attendance status.
- [ ] Prevent duplicate records.
- [ ] Maintain correction history.

## Phase 9: Reports & Notifications

- [ ] Student daily/monthly/subject/semester attendance reports.
- [ ] Subject-wise report.
- [ ] Class-wise report.
- [ ] Teacher-wise report.
- [ ] Admin overview analytics.
- [ ] Monthly report.
- [ ] Semester report.
- [ ] Confirm attendance denominator and unmarked-student policy.
- [ ] Excel export.
- [ ] PDF export.
- [ ] Implement in-app notifications (`/api/v1/notifications`).

## Phase 10: Audit and Security

- [ ] Implement audit logs.
- [ ] Implement rate limiting.
- [ ] Add safe error handling.
- [ ] Protect QR credentials.
- [ ] Verify HTTPS deployment requirements.
- [ ] Test authorization bypass attempts.

## Phase 11: Final Verification & Release

- [ ] Verify clean database migrations.
- [ ] Add pagination and filtering across list endpoints.
- [ ] Publish/verify API contract alignment with frontend.
- [ ] Run unit tests.
- [ ] Run integration tests.
- [ ] Test all user roles.
- [ ] Test QR attendance.
- [ ] Test manual attendance.
- [ ] Test reporting.
- [ ] Verify historical data.
- [ ] Document backup/restore and disable debug mode for production.
- [ ] Update documentation.
