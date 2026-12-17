
# Backend API Specification

Base path: /api

All endpoints must use the application's established authentication and response conventions.

## 1. Authentication

POST /auth/login

POST /auth/logout

GET /auth/me

GET /auth/session

Requirements:
- Verify password hashes.
- Establish authenticated sessions.
- Return the authenticated user's role.
- Reject inactive accounts.
- Protect logout and session operations appropriately.

## 2. Student APIs

POST /admin/students

Creates a student.

Backend responsibilities:
- Validate student details.
- Create user account where required.
- Create student profile.
- Assign the student to the appropriate class.
- Generate the student's QR identity.
- Commit related changes safely.

GET /admin/students

Returns students to authorized administrators.

Supports:
- Search.
- Department filter.
- Program filter.
- Semester filter.
- Section filter.
- Academic session filter.
- Pagination.

GET /admin/students/{student_id}

GET /admin/students/{student_id}/enrollments

PUT /admin/students/{student_id}

PATCH /admin/students/{student_id}/status

POST /admin/students/{student_id}/transfer

Student transfer must preserve historical enrollments and attendance.

## 3. Student QR APIs

GET /student/me/qr

Returns the authenticated student's own QR representation.

Example:

{
  "status": "active",
  "qrCode": "data:image/png;base64,..."
}

The endpoint must never accept an arbitrary student ID from the student as a way to retrieve another student's QR code.

POST /admin/students/{student_id}/qr/rotate

Revokes the previous credential and creates a replacement.

Must be restricted to authorized administrators and recorded in audit history.

## 4. Teacher APIs

POST /admin/teachers

GET /admin/teachers

GET /admin/teachers/{teacher_id}

PUT /admin/teachers/{teacher_id}

POST /admin/teachers/{teacher_id}/assignments

GET /teacher/me/assignments

GET /teacher/classes

All teacher class lists must be restricted to active assignments.

## 5. Attendance Session APIs

POST /teacher/attendance-sessions

Starts an attendance session.

Example request:

{
  "classId": "class_id",
  "subjectId": "subject_id"
}

The backend must verify:
- Teacher authentication.
- Teacher class assignment.
- Teacher subject assignment where applicable.
- Valid class and academic session.
- No conflicting session according to institutional policy.

GET /teacher/attendance-sessions/{session_id}

POST /teacher/attendance-sessions/{session_id}/close

GET /teacher/attendance-sessions/{session_id}/summary

## 6. QR Scan API

POST /teacher/attendance-sessions/{session_id}/scans

Example request:

{
  "qrCredential": "opaque-random-credential"
}

Do not accept studentId, teacherId or classId as authoritative identity information in the scan payload.

Backend must:
1. Authenticate teacher.
2. Load attendance session.
3. Verify session is active.
4. Verify teacher assignment.
5. Resolve QR credential.
6. Verify credential is active.
7. Verify student is active.
8. Verify student enrollment in session class.
9. Check duplicate attendance.
10. Insert attendance record transactionally.

Example success:

{
  "status": "success",
  "attendanceStatus": "PRESENT",
  "student": {
    "name": "Rahul Kumar",
    "rollNumber": "101"
  },
  "recordedAt": "2026-12-13T10:30:00Z"
}

Example duplicate:

{
  "code": "ATTENDANCE_ALREADY_RECORDED",
  "message": "Attendance already recorded for this session."
}

## 7. Manual Attendance APIs

GET /teacher/attendance-sessions/{session_id}/roster

PUT /teacher/attendance-sessions/{session_id}/manual-attendance

Manual attendance must follow the same teacher authorization and session validation rules as QR attendance.

## 8. Class Not Conducted

POST /teacher/attendance-sessions/{session_id}/not-conducted

Requires a reason.

A not-conducted session must not be counted as student absence.

## 9. Reports

GET /student/me/attendance

GET /student/me/attendance/summary

GET /teacher/classes/{class_id}/attendance

GET /admin/reports/attendance

GET /admin/reports/students

GET /admin/reports/classes

Teacher reports must always be restricted to assigned classes.

## 10. HTTP Status Codes

200 - Successful request

201 - Resource created

400 - Invalid request

401 - Authentication required

403 - Permission denied

404 - Resource not found

409 - Duplicate or conflicting operation

422 - Business validation failure

500 - Unexpected server error

## 11. API Rules

- Validate all request data.
- Use consistent JSON responses.
- Enforce authorization on the backend.
- Use database transactions for related operations.
- Never expose passwords or raw QR credentials.
- Add pagination to large lists.
- Avoid returning unnecessary personal information.
