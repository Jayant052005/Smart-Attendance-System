
# Backend Architecture

## 1. Architecture Overview

The backend follows a modular Flask REST API architecture.

The application uses PostgreSQL as its centralized database and SQLAlchemy as its ORM.

The backend is responsible for all business logic, authentication, authorization, data validation, QR generation and attendance processing.

## 2. Main Backend Modules

### Authentication Module
Responsibilities:
- User login and logout.
- Password verification.
- Session management.
- Role verification.
- Account activation and deactivation.

### Student Management Module
Responsibilities:
- Student registration.
- Student profile management.
- Automatic class classification.
- Student activation and deactivation.
- Student transfers.
- QR identity generation.

### Teacher Management Module
Responsibilities:
- Teacher registration.
- Teacher profile management.
- Teacher-to-class assignment.
- Teacher-to-subject assignment.

### Academic Management Module
Responsibilities:
- Department management.
- Course and programme management.
- Semester management.
- Section and class management.
- Academic session management.
- Subject management.
- Student enrollment.

### Timetable Module
Responsibilities:
- Weekly timetable.
- Teacher schedules.
- Class schedules.
- Holidays.
- Schedule exceptions.
- Cancelled classes.

### QR Attendance Module
Responsibilities:
- Generate student QR credentials.
- Retrieve authenticated student's QR code.
- Validate scanned QR credentials.
- Verify class membership.
- Verify teacher permissions.
- Record attendance.

### Manual Attendance Module
Responsibilities:
- Display student roster.
- Allow authorized teachers to record attendance manually.
- Validate attendance statuses.
- Save attendance records.
- Maintain correction history.

### Reporting Module
Responsibilities:
- Student-wise reports.
- Class-wise reports.
- Subject-wise reports.
- Teacher-wise reports.
- Monthly attendance reports.
- Semester attendance reports.
- PDF and Excel exports.

### Audit Module
Responsibilities:
- Track administrative changes.
- Track attendance corrections.
- Track QR credential rotation.
- Track attendance session creation and closure.
- Record security-relevant events.

## 3. Suggested Project Structure

smart-college-backend/
│
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── extensions.py
│   │
│   ├── models/
│   │   ├── user.py
│   │   ├── student.py
│   │   ├── teacher.py
│   │   ├── academic.py
│   │   ├── enrollment.py
│   │   ├── assignment.py
│   │   ├── timetable.py
│   │   ├── attendance.py
│   │   ├── qr_identifier.py
│   │   └── audit_log.py
│   │
│   ├── auth/
│   ├── students/
│   ├── teachers/
│   ├── academics/
│   ├── timetable/
│   ├── attendance/
│   ├── reports/
│   ├── admin/
│   └── audit/
│
├── migrations/
├── tests/
├── requirements.txt
├── .env.example
├── run.py
└── README.md

This is a suggested organization. Adapt it to the existing repository instead of duplicating modules.

## 4. Request Lifecycle

1. Client sends an HTTP request.
2. Flask receives the request.
3. Authentication middleware identifies the user.
4. Role and resource authorization are checked.
5. Request data is validated.
6. Business service executes the operation.
7. SQLAlchemy accesses PostgreSQL.
8. Database transaction commits or rolls back.
9. API returns a consistent response.

## 5. Configuration

Use environment variables for:
- Database connection.
- Secret key.
- Session configuration.
- Deployment environment.
- Institution timezone.
- Allowed origins.

Never commit actual passwords, database credentials or secret keys.

## 6. Database

PostgreSQL is the authoritative data store.

Use:
- Foreign keys.
- Unique constraints.
- Check constraints.
- Transactions.
- Indexes.
- Database migrations.

## 7. Error Handling

Use centralized error handlers.

Expected categories:
- Validation errors.
- Authentication errors.
- Authorization errors.
- Missing resources.
- Duplicate records.
- Database errors.
- Unexpected server errors.

Do not expose database credentials, SQL statements or internal stack traces in production responses.
