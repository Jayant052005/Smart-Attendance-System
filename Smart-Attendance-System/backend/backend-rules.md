# Backend Development Rules

## Security

-   Store password hashes only; never plaintext passwords.
-   Use secure session cookies, HTTPS, appropriate cookie flags and CSRF
    protection where applicable.
-   Enforce role and record-level authorization on every protected
    endpoint.
-   Students access only their own records; teachers only assigned
    sessions; admin access is server-checked.
-   Never return password hashes or secrets.
-   Rate-limit login and sensitive operations.

## Database

-   Use PostgreSQL, SQLAlchemy and versioned migrations.
-   Use foreign keys, unique/check constraints, indexes and
    transactions.
-   Prevent duplicate attendance with `UNIQUE(session_id, student_id)`.
-   Prevent duplicate sessions with
    `UNIQUE(timetable_entry_id, session_date)`.
-   Avoid casual hard deletion of academic/attendance history; prefer
    deactivation where appropriate.
-   Use parameterized ORM/query operations; never concatenate untrusted
    SQL.
-   Define backup and restore procedures.

## Attendance

-   Attendance belongs to a class-session occurrence.
-   Verify teacher assignment and student enrollment before recording.
-   QR and manual flows use the same service validation.
-   Duplicate scans must not create duplicate records.
-   Not-conducted requires a reason and is excluded from
    absence/denominator calculations.
-   Corrections record old/new values, actor, timestamp and reason.
-   Confirm treatment of unmarked students before final report
    calculations.
-   Do not hardcode an unapproved attendance window.

## Scheduling and QR

-   Initial timezone: `Asia/Kolkata`; use timezone-aware timestamps.
-   Skip Saturday/Sunday by default and apply configured
    holidays/exceptions.
-   QR payload contains only opaque random identifier/signed token.
-   Support revocation; do not log raw QR secrets.

## API and operations

-   Version endpoints under `/api/v1`.
-   Return consistent errors and correct HTTP status codes.
-   Paginate large lists and validate filters.
-   Do not expose stack traces or SQL details.
-   Keep secrets in environment variables/secret manager; commit only
    `.env.example`.
-   Disable debug mode in production; deploy behind HTTPS.
-   Review authorization and data exposure in every change.
