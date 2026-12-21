# Frontend–Backend API Contract (v1)

Base URL: `/api/v1` (configurable via `window.__SC_CONFIG__.apiBaseUrl`).
Authentication: HTTP-only session cookie (`credentials: "include"`). No tokens are stored in `localStorage`.
Timezone: `Asia/Kolkata` (ISO-8601 dates `YYYY-MM-DD`, timestamps formatted or ISO with offset).

---

## Standard Error Format
```json
{
  "message": "Plain-language summary of the error",
  "code": "VALIDATION_ERROR",
  "fieldErrors": {
    "email": "Please enter a valid institutional email."
  }
}
```
- `401 Unauthorized`: Session missing or expired → redirect to `<role>/login.html?reason=session-expired`.
- `403 Forbidden`: Authenticated user lacks permission → render access-denied message.
- `400 / 422`: Validation failure → map `fieldErrors` to inline inputs and preserve user input.
- `5xx` / Network / Timeout: Display recoverable error and retry control; never confirm mutation.

---

## 1. Authentication & Session
| Endpoint | Method | Request | Response |
|---|---|---|---|
| `/auth/login` | `POST` | `{ role, userId, password }` | `{ user: { id, name, role, ... } }` |
| `/auth/logout` | `POST` | `{}` | `{ ok: true }` |
| `/auth/me` | `GET` | — | `{ user: { id, name, role, unreadNotifications, ... } }` |
| `/notifications` | `GET` | — | `{ items: [{ id, title, timestamp, read }] }` |

---

## 2. Student Portal
| Endpoint | Method | Query / Body | Response |
|---|---|---|---|
| `/student/dashboard` | `GET` | — | `{ profile, summary, todayTimetable, recentActivity }` |
| `/student/timetable` | `GET` | — | `{ weeklyTimetable: { Monday: [...], ... } }` |
| `/student/attendance` | `GET` | `dateFrom, dateTo, month, semester, subject` | `{ semesters, subjects, records }` |
| `/student/reports` | `GET` | `dateFrom, dateTo, month, semester, subject` | `{ semesters, subjects, subjectSummaries }` |
| `/student/reports/export` | `GET` | `format=csv, dateFrom, dateTo, month, semester, subject` | `text/csv` file download |
| `/student/profile` | `GET` | — | `{ profile }` |
| `/student/profile` | `PUT` | `{ email, phone }` | `{ profile }` |

---

## 3. Teacher Portal
| Endpoint | Method | Query / Body | Response |
|---|---|---|---|
| `/teacher/dashboard` | `GET` | `sessionId?` | `{ profile, assignedSessions, recentActivity, rosters }` |
| `/teacher/timetable` | `GET` | — | `{ weeklyTimetable }` |
| `/teacher/sessions/:sessionId` | `GET` | — | `{ session, roster, corrections }` |
| `/teacher/sessions/:sessionId/scan` | `POST` | `{ token }` (opaque revocable QR ID) | `{ matched, duplicate, studentId, rollNumber, studentName }` |
| `/teacher/sessions/:sessionId/attendance` | `POST` | `{ records: [{ studentId, status }] }` | `{ sessionState: "submitted", submittedAt }` |
| `/teacher/sessions/:sessionId/not-conducted` | `POST` | `{ reason }` | `{ sessionState: "not-conducted", notConductedReason }` |
| `/teacher/sessions/:sessionId/corrections` | `POST` | `{ studentId, status, reason }` | `{ correction: { timestamp, studentRoll, studentName, oldStatus, newStatus, editor, reason } }` |
| `/teacher/classes/:classId/students` | `GET` | — | `{ classes, students }` |
| `/teacher/reports` | `GET` | `dateFrom, dateTo, month, semester, subject` | `{ semesters, subjects, records }` |
| `/teacher/reports/export` | `GET` | `format=csv, ...` | `text/csv` file download |
| `/teacher/profile` | `GET` | — | `{ profile }` |
| `/teacher/profile` | `PUT` | `{ email, phone }` | `{ profile }` |

---

## 4. Super Admin Portal
| Endpoint | Method | Query / Body | Response |
|---|---|---|---|
| `/admin/dashboard` | `GET` | `range=7d\|30d\|semester` | `{ summary, overviewBreakdown, trend, recentActivity }` |
| `/admin/students` | `GET` / `POST` | `{ rollNumber, name, email, classId, status }` | `{ items, classes }` / `{ item }` |
| `/admin/students/:id` | `PUT` / `PATCH` | `{ ... }` or `{ status }` | `{ item }` |
| `/admin/teachers` | `GET` / `POST` | `{ employeeCode, name, email, department, designation, status }` | `{ items }` / `{ item }` |
| `/admin/teachers/:id` | `PUT` / `PATCH` | `{ ... }` or `{ status }` | `{ item }` |
| `/admin/classes` | `GET` / `POST` | `{ programme, semester, batch, capacity }` | `{ items, semesters }` / `{ item }` |
| `/admin/classes/:id` | `PUT` / `PATCH` | `{ ... }` or `{ status }` | `{ item }` |
| `/admin/assignments` | `GET` / `POST` | `{ teacherId, classId, subjectCode }` | `{ items, teachers, classes, subjects }` / `{ item }` |
| `/admin/assignments/:id` | `DELETE` | — | `{ ok: true }` |
| `/admin/subjects` | `GET` / `POST` | `{ code, name, semester, credits }` | `{ items, semesters }` / `{ item }` |
| `/admin/subjects/:id` | `PUT` / `PATCH` | `{ ... }` or `{ status }` | `{ item }` |
| `/admin/semesters` | `GET` / `POST` | `{ code, name, academicYear, status }` | `{ items }` / `{ item }` |
| `/admin/semesters/:id` | `PUT` / `PATCH` | `{ ... }` or `{ status }` | `{ item }` |
| `/admin/timetable` | `GET` / `POST` | `{ classId, subjectCode, teacherId, day, startTime, endTime, room }` | `{ items, classes, subjects, teachers }` / `{ item }` |
| `/admin/timetable/:id` | `PUT` / `DELETE` | `{ ... }` / — | `{ item }` / `{ ok: true }` |
| `/admin/weekend-policy` | `GET` / `PUT` | `{ saturdayOff, sundayOff }` | `{ saturdayOff, sundayOff }` |
| `/admin/holidays` | `GET` / `POST` | `{ date, title, type, scope, note }` | `{ items }` / `{ item }` |
| `/admin/holidays/:id` | `PUT` / `DELETE` | `{ ... }` / — | `{ item }` / `{ ok: true }` |
| `/admin/reports` | `GET` | `classId, teacherId, studentClassId, dateFrom, dateTo, month, semester, subject` | `{ classes, teachers, students, semesters, subjects, records }` |
| `/admin/reports/export` | `GET` | `format=csv, ...` | `text/csv` file download |
| `/admin/settings` | `GET` / `PUT` | `{ institutionName, timezone, academicYear, minAttendancePct, qrRotationSeconds, allowLateCorrectionHours, adminEmail }` | `{ settings }` |
