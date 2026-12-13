
# Backend Rules and Development Standards

## 1. General Rules

- Follow modular Flask architecture.
- Keep business logic out of route handlers where practical.
- Use SQLAlchemy models and services.
- Use Flask-Migrate for schema changes.
- Keep configuration separate from source code.
- Use environment variables for secrets.
- Never commit passwords or API keys.

## 2. Authentication Rules

- Passwords must be hashed.
- Never store plain-text passwords.
- Reject inactive accounts.
- Protect private endpoints.
- Implement logout and session invalidation.
- Do not trust a role supplied by the frontend.

## 3. Authorization Rules

Super Admin:
- Manage institutional records.
- Manage students and teachers.
- Manage assignments.
- View authorized institution-wide reports.

Teacher:
- Access assigned classes only.
- Access assigned subjects only.
- Start and close authorized sessions.
- Scan student QR codes only in authorized sessions.
- View only permitted class attendance.

Student:
- View their own profile.
- View their own QR code.
- View their own attendance.
- Cannot submit attendance through the student portal.

## 4. QR Rules

- Generate QR credentials on the backend.
- Use secure random values.
- Never use roll numbers as QR secrets.
- Never encode private student details.
- Do not expose raw credentials in logs.
- Revoke compromised credentials.
- Do not allow students to choose their own QR credential.

## 5. Attendance Rules

- Attendance must reference a class session.
- Only active sessions accept scans.
- Teacher assignment must be verified.
- Student class membership must be verified.
- Duplicate attendance is prohibited.
- Database constraints must enforce uniqueness.
- Attendance changes must be auditable.

## 6. Academic Rules

- Student classification must use valid academic relationships.
- Class and section assignments must be validated.
- Teacher assignments must reference valid classes and subjects.
- Historical enrollment records must be retained.
- Academic session changes must not silently alter old attendance.

## 7. Transaction Rules

Use database transactions for:
- Student creation and QR generation.
- Student transfer.
- Attendance recording.
- QR credential rotation.
- Attendance correction.

Rollback the transaction if a critical operation fails.

## 8. Reporting Rules

- Reports must use authoritative database data.
- Cancelled sessions must not count as absences.
- Not-conducted sessions must not count as absences.
- Teacher reports must enforce assignment permissions.
- Student reports must be limited to the authenticated student.

## 9. Audit Rules

Record:
- Student creation and updates.
- Student transfers.
- Teacher assignment changes.
- QR generation and rotation.
- Attendance session creation and closure.
- Attendance corrections.
- Class cancellation.

Never log passwords, session secrets or raw QR credentials.
