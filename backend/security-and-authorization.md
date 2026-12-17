
# Security and Authorization

## 1. Authentication

- Require authentication for protected endpoints.
- Hash passwords using a suitable password-hashing algorithm.
- Reject inactive accounts.
- Protect session cookies.
- Use HTTPS in production.
- Do not store passwords or secrets in source code.

## 2. Role-Based Access

### Super Admin

Can manage institutional data and view authorized institution-wide reports.

### Teacher

Can access only assigned classes, subjects and sessions.

### Student

Can access only their own profile, QR code, timetable and attendance.

## 3. Teacher Class Authorization

Every teacher request involving a class or attendance session must verify the teacher's assignment on the backend.

Do not rely on:
- Hidden frontend navigation.
- Disabled buttons.
- Client-side class filters.
- Frontend-supplied teacher IDs.
- Frontend-supplied roles.

## 4. QR Credential Security

- Generate credentials using a cryptographically secure random generator.
- Use high entropy.
- Never use roll numbers or sequential IDs as secrets.
- Avoid embedding personal information.
- Store hashes where feasible.
- Revoke compromised credentials.
- Support credential rotation.
- Never log raw QR values.

## 5. Attendance Integrity

- Only teachers can submit QR attendance.
- Only active sessions accept attendance.
- Only assigned teachers can submit scans.
- Student enrollment must match the session class.
- Database constraints must prevent duplicate attendance.
- Use transactions for attendance insertion.

## 6. API Protection

- Validate request bodies.
- Validate path parameters.
- Apply rate limiting to authentication and scan endpoints.
- Use safe error messages.
- Prevent unauthorized data disclosure.
- Apply appropriate CORS configuration.
- Protect against common injection and request-forgery risks according to the application's session strategy.

## 7. Audit Logging

Audit:
- Login security events.
- Student registration and transfer.
- Teacher assignment changes.
- QR generation and rotation.
- Attendance session creation and closure.
- Attendance corrections.
- Class cancellation.

Do not store passwords, session secrets or raw QR credentials in audit logs.

## 8. Privacy

Return only the data required by the current role and task.

Students must not see another student's attendance.

Teachers must not see unassigned classes.

Administrative reports must follow institutional permissions.

## 9. Security Acceptance

The system must reject:
- Unauthenticated attendance requests.
- Student-side attendance submission.
- Unauthorized teacher scans.
- Wrong-class scans.
- Invalid QR credentials.
- Revoked credentials.
- Duplicate attendance.
- Attendance submitted to closed sessions.
