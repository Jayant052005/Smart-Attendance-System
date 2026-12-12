# Backend Testing Plan

## Environment

Use a dedicated PostgreSQL test database, isolated student/teacher/admin
accounts, representative timetable data and controlled test dates. Never
run destructive tests against production. Include `Asia/Kolkata`
timezone cases.

## Authentication

-   [ ] Valid login succeeds; invalid login returns generic failure.
-   [ ] Inactive account is rejected.
-   [ ] Logout invalidates session; expired session is rejected.
-   [ ] Password hashes are never returned.
-   [ ] Rate limiting and CSRF protections work.

## Authorization

-   [ ] Anonymous requests cannot access protected endpoints.
-   [ ] Student cannot access admin endpoints or another student's
    records.
-   [ ] Teacher cannot manage an unassigned session.
-   [ ] Client-supplied IDs cannot bypass ownership checks.
-   [ ] Admin-only writes reject other roles.

## Database integrity

-   [ ] Duplicate email/student ID/employee ID is rejected.
-   [ ] Invalid foreign keys and unsupported statuses are rejected.
-   [ ] Invalid time ranges are rejected.
-   [ ] Duplicate session/date is rejected.
-   [ ] Duplicate student/session attendance is rejected.
-   [ ] Not-conducted session requires a reason.
-   [ ] Migrations succeed from an empty database.

## Scheduling

-   [ ] Applicable timetable sessions are generated.
-   [ ] Weekends and configured holidays are skipped by default.
-   [ ] Authorized exceptions are applied.
-   [ ] Repeated generation does not duplicate sessions.
-   [ ] Local session date and timezone conversion are correct.
-   [ ] Approved timetable conflict policy is enforced.

## Attendance and QR

-   [ ] Assigned teacher can load roster; unassigned teacher is
    rejected.
-   [ ] Only actively enrolled students can be marked.
-   [ ] QR and manual methods use the same validation.
-   [ ] Duplicate scan and concurrent duplicate requests do not create
    duplicate rows.
-   [ ] Failed transaction leaves no partial state.
-   [ ] Not-conducted reason is required and session is excluded from
    denominator.
-   [ ] Correction stores old/new value, actor, timestamp and reason.
-   [ ] Unknown/revoked QR identifiers are rejected.
-   [ ] QR payload does not contain personal data and raw values are not
    logged.

## Reports

-   [ ] Student report returns only the authenticated student's data.
-   [ ] Date, subject and term filters work.
-   [ ] Cancelled/not-conducted sessions are excluded from denominator.
-   [ ] Unmarked records follow the approved policy.
-   [ ] Totals reconcile with underlying records.
-   [ ] Exports match filtered report data and require authorization.

## Audit and operations

-   [ ] Important changes create audit records.
-   [ ] Audit entries contain actor, action, entity, timestamp and
    reason where required.
-   [ ] Errors do not expose stack traces, SQL details or secrets.
-   [ ] Transaction rollback works.
-   [ ] Pagination and common query indexes are checked.
-   [ ] Backup can be restored.
-   [ ] Production debug mode is disabled.

## Acceptance

Backend is ready for frontend integration when authentication,
authorization, academic management, scheduling, QR/manual attendance,
cancellation, reports and audit tests pass; migrations work cleanly; and
the API contract is stable.

## Severity

Critical: unauthorized data exposure/modification, false attendance
confirmation or data loss. High: core workflow failure or materially
wrong reports. Medium: validation/filtering defects with workaround.
Low: non-blocking messages or minor consistency defects.
