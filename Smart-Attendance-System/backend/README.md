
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
