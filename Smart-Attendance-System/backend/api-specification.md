# Backend REST API Specification

## Conventions

-   Base path: `/api/v1`
-   JSON request/response unless downloading a report.
-   HTTPS outside local development.
-   Secure server-side session/cookie strategy agreed with frontend
    team.
-   Enforce role and record-level permissions on every protected
    endpoint.
-   Use ISO 8601 timestamps and institution-local academic dates
    (`Asia/Kolkata` initially).

## Response examples

Success:

``` json
{"data": {}, "message": "Request completed"}
```

List:

``` json
{"data": [], "pagination": {"page": 1, "per_page": 20, "total": 0}}
```

Error:

``` json
{"error": {"code": "VALIDATION_ERROR", "message": "Please correct the fields", "details": {}}}
```

Use suitable status codes: 200, 201, 204, 400, 401, 403, 404, 409, 422
and 500.

## Authentication

  Method   Endpoint                  Purpose
  -------- ------------------------- -------------------------------
  POST     `/auth/login`             Authenticate
  POST     `/auth/logout`            End session
  GET      `/auth/me`                Current safe profile and role
  POST     `/auth/change-password`   Change own password

Never return password hashes. Rate-limit login and use generic
credential failure messages.

## Student

  Method   Endpoint                            Purpose
  -------- ----------------------------------- -----------------------------------
  GET      `/students/me`                      Own profile
  GET      `/students/me/timetable`            Own timetable
  GET      `/students/me/attendance`           Own attendance records
  GET      `/students/me/attendance/summary`   Own summary
  GET      `/students/me/reports`              Own reports
  GET      `/students/me/qr`                   Own QR representation, if enabled

Student identity comes from the authenticated session, not a
client-supplied student ID. Suggested filters: `from`, `to`, `month`,
`term_id`, `subject_id`, `page`, `per_page`.

## Teacher

  ------------------------------------------------------------------------------------------------------
  Method                  Endpoint                                               Purpose
  ----------------------- ------------------------------------------------------ -----------------------
  GET                     `/teachers/me`                                         Own profile

  GET                     `/teachers/me/timetable`                               Assigned timetable

  GET                     `/teachers/me/sessions/today`                          Today's assigned
                                                                                 sessions

  GET                     `/sessions/{id}`                                       Authorized session
                                                                                 detail

  GET                     `/sessions/{id}/roster`                                Enrolled roster

  POST                    `/sessions/{id}/attendance/scan`                       Resolve QR and mark
                                                                                 present

  PUT                     `/sessions/{id}/attendance/{student_id}`               Manual status

  POST                    `/sessions/{id}/attendance/submit`                     Submit/finalize

  POST                    `/sessions/{id}/not-conducted`                         Record reason

  POST                    `/sessions/{id}/attendance/{student_id}/corrections`   Correct with reason
  ------------------------------------------------------------------------------------------------------

QR request example:

``` json
{"qr_identifier": "opaque-random-value"}
```

Not-conducted request:

``` json
{"reason": "College event"}
```

Manual status request:

``` json
{"status": "present", "note": ""}
```

Resolve QR server-side; do not trust a student ID supplied by the
browser.

## Admin

  Method         Endpoint                            Purpose
  -------------- ----------------------------------- ---------------------
  GET/POST       `/admin/students`                   List/create
  GET/PATCH      `/admin/students/{id}`              Read/update
  POST           `/admin/students/{id}/deactivate`   Deactivate
  GET/POST       `/admin/teachers`                   List/create
  GET/PATCH      `/admin/teachers/{id}`              Read/update
  GET/POST       `/admin/classes`                    List/create
  GET/PATCH      `/admin/classes/{id}`               Read/update
  GET/POST       `/admin/subjects`                   List/create
  GET/POST       `/admin/terms`                      List/create
  GET/POST       `/admin/assignments`                Teacher assignments
  GET/POST       `/admin/timetable`                  Timetable entries
  PATCH/DELETE   `/admin/timetable/{id}`             Update/deactivate
  GET/POST       `/admin/holidays`                   Holidays
  GET/POST       `/admin/timetable-exceptions`       Schedule exceptions

All writes require admin authorization and server-side validation.

## Reports, audit and notifications

-   `GET /reports/admin/overview`
-   `GET /reports/classes/{class_id}`
-   `GET /reports/subjects/{subject_id}`
-   `GET /reports/teachers/{teacher_id}`
-   `GET /reports/students/{student_id}` (admin permission required)
-   `GET /reports/export`
-   `GET /notifications`
-   `PATCH /notifications/{id}/read`
-   `GET /admin/audit-logs`

## Required business rules

Verify teacher assignment and student enrollment. Prevent duplicate
session/student records. Require a reason for not-conducted sessions.
Exclude cancelled/not-conducted sessions from absence calculations.
Record correction history. Use database transactions. This is a proposed
contract; agree exact fields, authentication, CSRF, pagination and
errors with the frontend team before implementation.
