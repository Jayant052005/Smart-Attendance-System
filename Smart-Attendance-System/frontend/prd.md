# Frontend Product Requirements Document (PRD)

## 1. Product summary
The Smart College Attendance Management System frontend is a responsive web interface for students, teachers and administrators. It provides role-specific dashboards and workflows for viewing, recording and managing college attendance.

This PRD covers the frontend only. The backend and centralized institutional database are separate implementation responsibilities.

## 2. Problem statement
Manual roll calls consume teaching time, paper registers are difficult to consolidate, attendance records can be duplicated or incorrect, students lack convenient access to their records, and timetable changes or cancelled classes can lead to misleading absence calculations.

The frontend should make the digital workflow clear, fast and understandable for each user role.

## 3. Goals
- Provide three distinct, role-appropriate portals.
- Make attendance summaries easy to understand.
- Make teacher attendance capture efficient on mobile and desktop browsers.
- Give students convenient access to their own timetable and reports.
- Give administrators clear management screens for academic setup.
- Maintain consistent status labels and feedback throughout the UI.
- Provide responsive and accessible interfaces.

## 4. Non-goals
- Implement backend services, database tables or business-rule enforcement.
- Implement password storage, authentication verification or role authorization.
- Generate or validate QR tokens on the server.
- Generate attendance sessions from the timetable.
- Persist audit history or calculate authoritative report totals.
- Build native Android/iOS applications.
- Implement optional MyClassBoard integration.

## 5. Personas and permissions represented in UI
### Student
Can view their own profile, timetable, attendance history and personal reports. The UI must not expose other students' records.

### Teacher
Can view assigned classes/subjects/periods, open permitted attendance workflows, scan QR codes, mark attendance manually, view class counts and submit a not-conducted reason. The backend decides which sessions the teacher may manage.

### Super Admin
Can access institutional management and reporting screens according to backend permissions.

The frontend may adapt navigation based on the authenticated role, but backend authorization is authoritative.

## 6. Functional requirements

### FR-01: Entry and role-aware navigation
- Provide role-appropriate sign-in entry points or a common sign-in screen with role-aware routing.
- Show the correct dashboard after the backend confirms the user session.
- Provide logout UI that calls the approved backend session endpoint.
- Handle expired sessions and unauthorized responses.

### FR-02: Student dashboard
- Display welcome/profile summary.
- Display overall attendance, attended classes, absent classes and enrolled subjects.
- Display attendance overview with Present, Absent and Not Marked totals.
- Display today's timetable and recent activity.
- Provide shortcuts to timetable, reports and profile.

### FR-03: Student timetable
- Show date/day, subject, teacher, time and optional room.
- Show a useful empty state on weekends, holidays or days without scheduled periods.
- Clearly identify cancelled sessions.

### FR-04: Student attendance and reports
- Show personal attendance records.
- Filter by date range, month, subject and semester.
- Display daily, monthly, subject-wise and semester-wise summaries.
- Offer print/download actions when supported by the backend.
- Do not count cancelled/not-conducted sessions as absences in displayed authoritative summaries.

### FR-05: Teacher dashboard
- Show assigned class/subject/period information.
- Show total students, present, absent and attendance percentage when supplied.
- Provide clear QR and manual attendance entry points.
- Show the student roster and attendance status.

### FR-06: QR attendance interface
- Request camera access only after the teacher initiates scanning.
- Explain camera permission requirements.
- Provide camera denied, unsupported, unavailable and scan-failed states.
- Show the scanned student's roster match and duplicate-scan feedback.
- Do not expose personal information in the QR payload or log sensitive QR contents in the UI.
- Backend confirms whether a scan is valid and whether attendance was recorded.

### FR-07: Manual attendance
- Display a searchable student list for the selected session.
- Allow the teacher to choose statuses supported by the backend.
- Display live draft counts.
- Prevent accidental repeated submission in the UI.
- Clearly distinguish draft state from server-confirmed attendance.

### FR-08: Class not conducted
- Provide a separate not-conducted action.
- Require a reason or explanatory note before submitting.
- Display the confirmed session state after the backend response.
- Do not display the session as student absence.

### FR-09: Super Admin dashboard
- Display total students, total teachers, overall attendance and total classes.
- Display attendance totals and a trend chart.
- Provide quick links to management, reports, settings and timetable/holiday pages.
- Display recent activities supplied by the backend.

### FR-10: Super Admin management
- Provide searchable/list views and add/edit forms for students and teachers.
- Provide class, subject and semester management views.
- Provide teacher-to-class/subject assignment screens.
- Provide timetable and holiday management forms.
- Include loading, validation, empty, success and error states.

### FR-11: Reports
- Provide class-wise, subject-wise, teacher-wise and student-wise report filters for administrators.
- Provide date/period selectors where supported.
- Provide export/print controls only when an export capability is available.

### FR-12: Responsive interface
- Support modern mobile and desktop browsers.
- Adapt navigation, cards, forms, tables and charts to viewport width.
- Ensure primary actions remain reachable on mobile.

## 7. Non-functional requirements
- Usable on common modern browsers.
- Accessible keyboard navigation, labels and focus states.
- Responsive layouts with no unintended horizontal page overflow.
- Clear feedback for loading, errors and empty data.
- Avoid unnecessary client-side exposure of personal data.
- Keep API and UI code separated for maintainability.
- Do not embed secrets or credentials in frontend source.

## 8. Key user journeys
### Student
Sign in → Dashboard → Open Attendance/Reports → Apply subject/date filter → Review records → Print/download if available.

### Teacher
Sign in → Dashboard → Select assigned period → Start attendance → Scan QR or mark manually → Review counts → Submit → See server confirmation.

Alternative: Teacher → Assigned period → Mark Not Conducted → Enter reason → Confirm → See updated session state.

### Super Admin
Sign in → Dashboard → Open management module → Search/add/edit record → Submit → Review server confirmation. For scheduling: open Timetable → choose class/subject/teacher/day/time → submit → review saved schedule.

## 9. Success criteria
- Each role can reach its core task from its dashboard without confusing navigation.
- Teacher can access QR and manual attendance workflows on a supported mobile browser.
- Student can identify personal attendance totals and filter records.
- Admin can locate management and reporting modules.
- Cancelled sessions are visually distinct from absences.
- Layout remains usable at mobile, tablet and desktop widths.
- All interactive controls have meaningful loading, success, error and empty states.

## 10. Dependencies and open questions
- Backend API contract, authentication/session strategy and error format.
- Final logo, college branding and typography.
- Exact data fields for student, teacher, class and subject forms.
- Camera/browser support policy and scanner library choice.
- Export mechanism and file formats.
- Notification data and interaction behaviour.
- Whether multiple campuses/departments are included in the first release.
