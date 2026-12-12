# Backend Architecture

## Scope

Backend for the Smart College Attendance Management System: Student,
Teacher and Super Admin portals backed by one centralized PostgreSQL
database. This is backend planning, not a claim that the system is
already implemented.

## Technology

-   Python and Flask for the REST API.
-   PostgreSQL for relational storage.
-   SQLAlchemy for ORM and transactions.
-   Flask-Migrate/Alembic for versioned schema changes.
-   Flask-Login or secure server-side sessions for authentication.
-   Werkzeug password hashing.
-   `qrcode` and Pillow for QR image generation.
-   openpyxl and ReportLab for Excel/PDF exports.

## Suggested structure

``` text
backend/
  app/
    __init__.py
    config.py
    extensions.py
    models/
    routes/
    services/
    schemas/
    utils/
  migrations/
  tests/
  .env.example
  requirements.txt
  run.py
```

## Layers

1.  Routes: parse requests, validate request shape, call services,
    return HTTP responses.
2.  Services: attendance workflow, session generation, QR resolution,
    reporting and audit logic.
3.  Models: SQLAlchemy entities and database relationships.
4.  Schemas: request validation and response serialization.
5.  Configuration: environment-specific settings and extension
    initialization.

## Core modules

Authentication; students; teachers;
departments/programs/classes/subjects/terms; enrollments and teacher
assignments; timetable and holidays; class sessions; QR identifiers;
attendance; reports/exports; audit logs; notifications.

## Attendance flow

Authenticate teacher → load assigned session → verify assignment and
session eligibility → resolve QR or accept manual student selection →
verify active enrollment → insert attendance in a transaction → record
audit event when required → return server-confirmed result.

## Scheduling

Use `Asia/Kolkata` initially. Skip Saturday and Sunday by default, apply
configured holidays and timetable exceptions, and create one session per
timetable entry/date. Prevent duplicate session creation with a unique
database constraint. Attendance windows must be configurable and
confirmed by the institution.

## Authorization

Students access only their own data. Teachers manage only assigned
sessions and enrolled rosters. Admins manage institutional data
according to permissions. Enforce authorization in every protected API;
hiding frontend controls is not security.

## Configuration

Read database URLs, Flask secret keys and other credentials from
environment variables or a secret manager. Never commit real secrets.
Use HTTPS in deployment and disable Flask debug mode in production.

See `database-schema.md`, `database_schema.sql` and
`api-specification.md`.
