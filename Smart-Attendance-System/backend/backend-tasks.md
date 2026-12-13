
# Backend Implementation Tasks

## Phase 1: Existing Project Inspection

- [ ] Inspect current Flask application.
- [ ] Inspect PostgreSQL database.
- [ ] Inspect SQLAlchemy models.
- [ ] Inspect Flask routes and blueprints.
- [ ] Inspect authentication and authorization.
- [ ] Inspect current attendance implementation.
- [ ] Locate the old QR workflow.
- [ ] Identify existing QR identifier storage.
- [ ] Prepare a migration plan.

## Phase 2: Authentication and Authorization

- [ ] Verify login implementation.
- [ ] Verify secure password hashing.
- [ ] Verify role-based access.
- [ ] Add or correct teacher assignment authorization.
- [ ] Add student ownership checks.
- [ ] Add administrator permissions.
- [ ] Test unauthorized requests.

## Phase 3: Student Management

- [ ] Implement student registration.
- [ ] Implement automatic academic classification.
- [ ] Implement student search and filters.
- [ ] Implement student editing.
- [ ] Implement student deactivation.
- [ ] Implement student transfer.
- [ ] Preserve historical enrollment records.

## Phase 4: QR Identity Generation

- [ ] Reuse or update student_qr_identifiers.
- [ ] Implement secure credential generation.
- [ ] Generate credentials during student registration.
- [ ] Store credential hashes.
- [ ] Implement student-owned QR retrieval.
- [ ] Implement QR revocation.
- [ ] Implement QR rotation.
- [ ] Backfill QR identities for existing students.
- [ ] Test duplicate prevention.

## Phase 5: Teacher Assignments

- [ ] Implement teacher registration.
- [ ] Implement class assignments.
- [ ] Implement subject assignments.
- [ ] Implement assigned-class listing.
- [ ] Enforce assignment checks in every relevant endpoint.

## Phase 6: Attendance Sessions

- [ ] Reuse existing class_sessions.
- [ ] Implement session creation.
- [ ] Validate teacher assignment.
- [ ] Implement session activation.
- [ ] Implement session closure.
- [ ] Implement cancelled/not-conducted status.
- [ ] Preserve session history.

## Phase 7: QR Attendance

- [ ] Remove old teacher-generated QR attendance workflow.
- [ ] Implement student QR scanning endpoint.
- [ ] Resolve QR credential to student.
- [ ] Verify student status.
- [ ] Verify class membership.
- [ ] Verify teacher authorization.
- [ ] Verify active session.
- [ ] Prevent duplicate scans.
- [ ] Save attendance transactionally.
- [ ] Return safe student display information.

## Phase 8: Manual Attendance

- [ ] Implement class roster endpoint.
- [ ] Implement manual attendance submission.
- [ ] Validate attendance status.
- [ ] Prevent duplicate records.
- [ ] Maintain correction history.

## Phase 9: Reports

- [ ] Student attendance report.
- [ ] Subject-wise report.
- [ ] Class-wise report.
- [ ] Teacher-wise report.
- [ ] Monthly report.
- [ ] Semester report.
- [ ] Excel export.
- [ ] PDF export.

## Phase 10: Audit and Security

- [ ] Implement audit logs.
- [ ] Implement rate limiting.
- [ ] Add safe error handling.
- [ ] Protect QR credentials.
- [ ] Verify HTTPS deployment requirements.
- [ ] Test authorization bypass attempts.

## Phase 11: Final Verification

- [ ] Run database migrations.
- [ ] Run unit tests.
- [ ] Run integration tests.
- [ ] Test all user roles.
- [ ] Test QR attendance.
- [ ] Test manual attendance.
- [ ] Test reporting.
- [ ] Verify historical data.
- [ ] Update documentation.
