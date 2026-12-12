# Backend Implementation Tasks

## Phase 1 --- Foundation

-   [ ] Create Flask application factory and configuration.
-   [ ] Configure SQLAlchemy and Flask-Migrate.
-   [ ] Add API blueprints, error handlers and logging.
-   [ ] Add `.env.example` without real secrets.

## Phase 2 --- Database

-   [ ] Implement users and roles.
-   [ ] Implement departments, programs, terms and classes.
-   [ ] Implement student and teacher profiles.
-   [ ] Implement subjects, enrollments and teacher assignments.
-   [ ] Implement timetable, holidays and exceptions.
-   [ ] Implement class sessions and attendance records.
-   [ ] Implement QR identifiers, audit logs and notifications.
-   [ ] Add constraints, indexes and first migration.

## Phase 3 --- Authentication and authorization

-   [ ] Login, logout and current-user endpoints.
-   [ ] Secure password hashing and session lifecycle.
-   [ ] CSRF protection for cookie-authenticated writes.
-   [ ] Role and record-level permission checks.
-   [ ] Login throttling and safe error responses.

## Phase 4 --- Academic APIs

-   [ ] Student and teacher CRUD/deactivation.
-   [ ] Class, batch, subject and term management.
-   [ ] Student enrollment management.
-   [ ] Teacher assignment management.
-   [ ] Timetable, holiday and exception management.
-   [ ] Validate academic relationships and schedule conflicts.

## Phase 5 --- Attendance

-   [ ] Generate class sessions from timetable.
-   [ ] Apply timezone, weekends, holidays and exceptions.
-   [ ] Prevent duplicate session generation.
-   [ ] Assigned-session and roster endpoints.
-   [ ] Manual attendance service.
-   [ ] QR issuance, hashing, revocation and resolution.
-   [ ] Enrollment and teacher-assignment validation.
-   [ ] Duplicate attendance prevention.
-   [ ] Session submission/finalization.
-   [ ] Not-conducted workflow.
-   [ ] Correction workflow and audit trail.

## Phase 6 --- Reports

-   [ ] Student daily/monthly/subject/semester reports.
-   [ ] Class-, subject- and teacher-wise reports.
-   [ ] Admin overview analytics.
-   [ ] Confirm denominator and unmarked policy.
-   [ ] Excel/PDF export endpoints.
-   [ ] In-app notifications.

## Phase 7 --- Integration and release

-   [ ] Publish API contract to frontend team.
-   [ ] Add pagination and filtering.
-   [ ] Complete unit/integration/security tests.
-   [ ] Verify clean database migrations.
-   [ ] Document backup/restore.
-   [ ] Configure production secrets, HTTPS and logging.
-   [ ] Disable debug mode and review privacy.

## Suggested priority

Database/authentication → academic setup → timetable/session generation
→ attendance → dashboards/reports → audit, exports and hardening.
