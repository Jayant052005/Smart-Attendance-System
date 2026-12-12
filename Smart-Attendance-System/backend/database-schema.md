# PostgreSQL Database Design

## Purpose

One centralized relational database serves the three portals. Attendance
is linked to a specific scheduled class-session occurrence, not merely
to a subject or date.

## SQL deliverable

`database_schema.sql` contains the initial PostgreSQL DDL, foreign keys,
constraints and indexes. Review and run it only against a disposable
development database first. For ongoing Flask development, use
SQLAlchemy models and Flask-Migrate/Alembic migrations as the
authoritative schema history.

## Tables

  Table                    Purpose
  ------------------------ -----------------------------------------------------
  users                    Login identity, password hash, role, account status
  departments, programs    Academic organization
  academic_terms           Semester/term and academic-year dates
  classes                  Cohort, batch or section
  students, teachers       Role-specific profile details
  subjects                 Subjects offered in a term/programme
  student_enrollments      Student membership in class and term
  teacher_assignments      Teacher-to-class-and-subject assignment
  timetable_entries        Weekly recurring schedule
  holidays                 College/public holidays
  timetable_exceptions     Cancelled, rescheduled or extra dates
  class_sessions           Actual dated occurrence of a timetable entry
  attendance_records       Student status for a class session
  student_qr_identifiers   Random, revocable QR identifiers
  audit_logs               Important changes and correction history
  notifications            In-app notifications

## Integrity rules

-   Unique user email, student institutional ID and teacher employee ID.
-   One attendance row per `(session_id, student_id)`.
-   One session per `(timetable_entry_id, session_date)`.
-   Foreign keys prevent orphaned academic and attendance records.
-   Check constraints validate supported roles, statuses and time
    ranges.
-   A `not_conducted` session requires a reason.
-   Use transactions for attendance mutations.

## Attendance calculation

The project overview requires cancelled/not-conducted sessions to be
excluded from the denominator. A starting formula is:

`attendance_percentage = present_count / eligible_conducted_session_count * 100`

Confirm how unmarked records, mid-term enrollment changes and any future
late status affect the denominator. Do not silently treat missing
records as absent.

## Timezone

Initial timezone is `Asia/Kolkata`. Store event timestamps as
`TIMESTAMPTZ`; store the institution-local session date as `DATE`.
Convert scheduled local date/time consistently. Do not rely on the
server machine timezone.

## QR privacy

QR payloads contain an opaque random identifier or signed token, never a
name, phone number, email or other personal details. Store a hash where
practical and support revocation/re-issue.

## Production review

The SQL is a starting point. Add/confirm timetable conflict rules,
cross-table class/subject/teacher consistency, enrollment policy,
retention, backups and institution-specific constraints before
production.
