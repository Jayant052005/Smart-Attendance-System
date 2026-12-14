
# Smart College Attendance Management System
## Backend Documentation

### 1. Project Overview

The Smart College Attendance Management System is a centralized attendance platform for colleges.

It provides three role-based portals:

- Super Admin
- Teacher
- Student

The backend manages authentication, student registration, academic classification, teacher assignments, timetable management, QR identity generation, attendance sessions, attendance records, reports, and audit logs.

### 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | REST API framework |
| PostgreSQL | Relational database |
| SQLAlchemy | ORM and database access |
| Flask-Migrate | Database migrations |
| Flask-Login / secure sessions | Authentication |
| Werkzeug | Password hashing |
| qrcode | QR code generation |
| Pillow | QR image processing |
| openpyxl | Excel reports |
| ReportLab | PDF reports |

### 3. User Roles

#### Super Admin
- Manage students and teachers.
- Manage departments, courses, semesters and sections.
- Assign students to classes.
- Assign teachers to classes and subjects.
- Manage timetable and holidays.
- View institution-wide attendance reports.
- Revoke or regenerate student QR credentials.

#### Teacher
- View only assigned classes.
- View students belonging to assigned classes.
- Start and close attendance sessions.
- Scan student QR codes.
- Mark attendance manually when permitted.
- View class-wise attendance reports.
- Submit class-not-conducted information.

#### Student
- View personal profile.
- View personal QR code.
- View timetable.
- View personal attendance records.
- View subject-wise attendance reports.

### 4. QR Attendance Workflow

1. Super Admin registers a student.
2. Backend automatically generates a unique QR identity.
3. QR identity is stored in the database.
4. Student opens My QR Code in the Student Portal.
5. Teacher selects an assigned class and subject.
6. Teacher starts an attendance session.
7. Teacher scans the student's QR code.
8. Backend verifies the QR credential, student, class, teacher and session.
9. Backend records attendance.
10. Teacher dashboard displays the updated attendance.

### 5. Important Architecture Rules

- QR generation must happen on the backend.
- Student QR codes identify students, not attendance sessions.
- Students cannot submit their own attendance.
- Teachers can access only assigned classes.
- Backend authorization is mandatory.
- Attendance must be associated with a class session.
- Duplicate attendance must be prevented.
- Historical attendance must never be deleted during student transfers or QR rotation.

### 6. Development Instruction

Before modifying the application, inspect the existing source code, database schema, routes, models and authentication system.

Reuse existing functionality wherever possible.

Do not create duplicate attendance tables, duplicate student records or parallel QR systems.


### 7. Running Migrations, Server & Tests

```powershell
# Apply clean schema migrations
$env:FLASK_APP = "run.py"
.\.venv\Scripts\python.exe -m flask db upgrade head

# Backfill student QR identities idempotently
.\.venv\Scripts\python.exe -m flask backfill-qr

# Run full test suite
.\.venv\Scripts\python.exe -m pytest tests -v
```

### 8. Pagination, Filtering & Attendance Policy

- **List Endpoints:** Support `page` (default `1`), `perPage` (default `50`, max `200`, `20` default on `/admin/students` and `/admin/teachers`), `q` search text, and `status` filtering, returning `items`, `total`, `page`, `perPage`, and `totalPages`.
- **Attendance Denominator:** Percentages are computed as `(present / conducted) * 100` where `conducted` counts only `class_sessions.status = 'conducted'`. Sessions marked `cancelled` or `not_conducted` are excluded from denominators and absences. Unmarked students on conducted sessions are counted in `conducted` (not marked present).

### 9. Production Deployment & HTTPS Requirements

Set `FLASK_ENV=production` (`ProductionConfig` sets `DEBUG = False`, `TESTING = False`, `SESSION_COOKIE_SECURE = True`, `REQUIRE_HTTPS = True`):

- Never enable Flask `DEBUG` in production.
- Provide strong non-placeholder `SECRET_KEY` and `QR_HMAC_SECRET` (>= 32 characters).
- Configure explicit HTTPS `CORS_ORIGINS` (no `*` or `http://` origins).
- Serve behind TLS (reverse proxy forwarding `X-Forwarded-Proto: https`) so `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Secure`/`HttpOnly` cookies are enforced.

### 10. Database Backup & Restore (PostgreSQL)

Create a compressed logical backup before upgrades or migrations:

```bash
pg_dump --format=custom --no-owner --no-acl --dbname="$DATABASE_URL" --file="smart_attendance_$(date +%Y%m%d_%H%M%S).dump"
```

Restore into a clean target database and verify schema head:

```bash
pg_restore --clean --if-exists --no-owner --no-acl --dbname="$DATABASE_URL" smart_attendance_YYYYMMDD_HHMMSS.dump
FLASK_APP=run.py flask db upgrade head
```
