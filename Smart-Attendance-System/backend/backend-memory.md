# Backend Project Memory

## Project identity

Smart College Attendance Management System; centralized web platform;
Student, Teacher and Administrator roles; initial timezone
`Asia/Kolkata`.

## Requirements from project overview

-   Admin manages classes/batches, students, teachers, subjects,
    semesters, assignments, timetable, weekends, holidays and
    exceptions.
-   Teachers view assigned periods and record attendance by QR or
    manually.
-   Teachers may mark a class not conducted and provide a reason.
-   Students view their own daily, monthly, subject-wise and
    semester-wise reports.
-   Attendance belongs to a specific scheduled class session.
-   Prevent duplicate student/session attendance.
-   Exclude cancelled/not-conducted sessions from absence calculations.
-   Saturday/Sunday are non-teaching days by default.
-   QR codes use random, non-sensitive, revocable identifiers.
-   Corrections retain old value, new value, editor, timestamp and
    reason.
-   Backend authorization is authoritative.

## Technical decisions

Python, Flask, PostgreSQL, SQLAlchemy, Flask-Migrate/Alembic, secure
password hashing and authenticated sessions. Separate route, service,
model and validation layers. Use transactions and database constraints
for attendance integrity.

## Database entities

Users, departments, programs, academic terms, classes, students,
teachers, subjects, student enrollments, teacher assignments, timetable
entries, holidays, timetable exceptions, class sessions, attendance
records, student QR identifiers, audit logs and notifications.

## Open decisions

Confirm password reset/account provisioning; single-college versus
multi-institution deployment; attendance window; unmarked-student
policy; late-arrival policy; mid-term enrollment calculation; timetable
overlap policy; data retention/backups; report definitions; notification
triggers.

## Scope boundary

These documents define backend and SQL planning. They do not claim that
APIs or database have already been deployed.
