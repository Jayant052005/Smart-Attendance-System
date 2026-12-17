
# Backend Testing Strategy

## 1. Authentication Tests

- [x] Valid login succeeds.
- [x] Invalid password is rejected.
- [x] Inactive user cannot log in.
- [x] Logout invalidates the session.
- [x] Protected routes reject unauthenticated requests.
- [x] Role restrictions are enforced.

## 2. Student Management Tests

- [x] Super Admin can register students.
- [x] Invalid student data is rejected.
- [x] Duplicate roll numbers are handled according to institutional rules.
- [x] Student classification is correct.
- [x] Student transfer preserves historical enrollment.
- [x] Student deactivation preserves attendance history.

## 3. QR Generation Tests

- [x] New student receives a QR identity.
- [x] Different students receive different credentials.
- [x] QR credential is not predictable.
- [x] Raw credential is not stored in logs.
- [x] QR payload contains no personal details.
- [x] Existing students receive credentials through migration.
- [x] Repeated migration does not create duplicates.
- [x] Revoked QR credentials cannot be used.
- [x] QR rotation invalidates the old credential.

## 4. Student Portal Tests

- [x] Student can retrieve their own QR code.
- [x] Student cannot retrieve another student's QR code.
- [x] Student cannot submit attendance directly.
- [x] Student can view only personal attendance records.

## 5. Teacher Authorization Tests

- [x] Teacher sees assigned classes only.
- [x] Teacher can start an assigned class session.
- [x] Teacher cannot start an unassigned class session.
- [x] Teacher cannot view another teacher's attendance.
- [x] Changing a frontend class ID does not bypass permissions.
- [x] Unauthorized requests return 403 or an appropriate non-disclosing response.

## 6. QR Attendance Tests

- [x] Valid QR scan marks student Present.
- [x] Invalid QR is rejected.
- [x] Unknown QR is rejected.
- [x] Revoked QR is rejected.
- [x] Inactive student is rejected.
- [x] Wrong-class student is rejected.
- [x] Unauthorized teacher scan is rejected.
- [x] Closed session rejects scans.
- [x] Duplicate scan is rejected or reported as already recorded.
- [x] Concurrent duplicate scans create only one record.

## 7. Manual Attendance Tests

- [x] Teacher can retrieve authorized roster.
- [x] Teacher can mark attendance manually.
- [x] Invalid status is rejected.
- [x] Duplicate record is prevented.
- [x] Corrections require a reason.
- [x] Correction history is retained.

## 8. Session Tests

- [x] Session can be started by an authorized teacher.
- [x] Session can be closed.
- [x] Closed session rejects new attendance.
- [x] Cancelled session is not treated as absence.
- [x] Not-conducted session requires a reason.
- [x] Session is associated with correct class, subject and teacher.

## 9. Reporting Tests

- [x] Student report contains only personal records.
- [x] Teacher report contains only assigned classes.
- [x] Admin report can aggregate authorized institutional data.
- [x] Cancelled sessions are excluded from absence calculations.
- [x] Report totals match database records.
- [x] Exported reports contain correct data.

## 10. Data Integrity Tests

- [x] Foreign keys work.
- [x] Unique constraints work.
- [x] Transactions roll back on failure.
- [x] Attendance history survives QR rotation.
- [x] Attendance history survives student transfer.
- [x] No duplicate attendance exists for a student/session.

## 11. Acceptance Criteria

The backend is accepted only when:
- [x] QR generation is automatic.
- [x] Student QR retrieval is private.
- [x] Teacher-side scanning works.
- [x] Teacher class-wise authorization is enforced.
- [x] Attendance is recorded exactly once.
- [x] Manual attendance remains available.
- [x] Historical attendance is preserved.
- [x] Existing portal functionality remains operational.
