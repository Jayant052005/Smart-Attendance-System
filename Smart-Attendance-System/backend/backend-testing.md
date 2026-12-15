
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

- [ ] Teacher sees assigned classes only.
- [ ] Teacher can start an assigned class session.
- [ ] Teacher cannot start an unassigned class session.
- [ ] Teacher cannot view another teacher's attendance.
- [ ] Changing a frontend class ID does not bypass permissions.
- [ ] Unauthorized requests return 403 or an appropriate non-disclosing response.

## 6. QR Attendance Tests

- [ ] Valid QR scan marks student Present.
- [ ] Invalid QR is rejected.
- [ ] Unknown QR is rejected.
- [ ] Revoked QR is rejected.
- [ ] Inactive student is rejected.
- [ ] Wrong-class student is rejected.
- [ ] Unauthorized teacher scan is rejected.
- [ ] Closed session rejects scans.
- [ ] Duplicate scan is rejected or reported as already recorded.
- [ ] Concurrent duplicate scans create only one record.

## 7. Manual Attendance Tests

- [ ] Teacher can retrieve authorized roster.
- [ ] Teacher can mark attendance manually.
- [ ] Invalid status is rejected.
- [ ] Duplicate record is prevented.
- [ ] Corrections require a reason.
- [ ] Correction history is retained.

## 8. Session Tests

- [ ] Session can be started by an authorized teacher.
- [ ] Session can be closed.
- [ ] Closed session rejects new attendance.
- [ ] Cancelled session is not treated as absence.
- [ ] Not-conducted session requires a reason.
- [ ] Session is associated with correct class, subject and teacher.

## 9. Reporting Tests

- [ ] Student report contains only personal records.
- [ ] Teacher report contains only assigned classes.
- [ ] Admin report can aggregate authorized institutional data.
- [ ] Cancelled sessions are excluded from absence calculations.
- [ ] Report totals match database records.
- [ ] Exported reports contain correct data.

## 10. Data Integrity Tests

- [ ] Foreign keys work.
- [ ] Unique constraints work.
- [ ] Transactions roll back on failure.
- [ ] Attendance history survives QR rotation.
- [ ] Attendance history survives student transfer.
- [ ] No duplicate attendance exists for a student/session.

## 11. Acceptance Criteria

The backend is accepted only when:
- QR generation is automatic.
- Student QR retrieval is private.
- Teacher-side scanning works.
- Teacher class-wise authorization is enforced.
- Attendance is recorded exactly once.
- Manual attendance remains available.
- Historical attendance is preserved.
- Existing portal functionality remains operational.
