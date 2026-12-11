# Frontend Architecture — Smart College Attendance Management System

## 1. Purpose
This document describes the frontend architecture only. The application provides three role-specific experiences—Student, Teacher and Super Admin—using a shared design system and a consistent navigation model.

## 2. Frontend technology
- **HTML5:** semantic page structure.
- **CSS3:** theme, layout, responsive behaviour and custom components.
- **JavaScript (ES6+):** interactions, client-side validation, charts, filters and API communication.
- **Bootstrap 5:** responsive grid, utilities, forms, tables, modals and navigation.
- **Chart.js (optional):** attendance charts and analytics.
- **HTML5 QR scanner library / browser camera APIs (integration point):** teacher-side QR scanning. Camera access requires browser permission and a secure context (HTTPS, except localhost).

Use the stack described in the project overview. Do not introduce a frontend framework unless the project owner explicitly changes the stack.

## 3. Application structure
The frontend is divided into shared UI and role-specific modules.

```text
smart-college-frontend/
├── index.html
├── student/
│   ├── login.html
│   ├── dashboard.html
│   ├── timetable.html
│   ├── attendance.html
│   ├── reports.html
│   └── profile.html
├── teacher/
│   ├── login.html
│   ├── dashboard.html
│   ├── timetable.html
│   ├── take-attendance.html
│   ├── students.html
│   ├── reports.html
│   └── profile.html
├── admin/
│   ├── login.html
│   ├── dashboard.html
│   ├── students.html
│   ├── teachers.html
│   ├── classes.html
│   ├── subjects.html
│   ├── timetable.html
│   ├── holidays.html
│   ├── reports.html
│   └── settings.html
├── assets/
│   ├── css/
│   │   ├── styles.css
│   │   ├── components.css
│   │   └── responsive.css
│   ├── js/
│   │   ├── app.js
│   │   ├── api.js
│   │   ├── auth-ui.js
│   │   ├── charts.js
│   │   ├── forms.js
│   │   └── components/
│   └── images/
└── README.md
```

This is a suggested organization; the team may adapt filenames while preserving the separation of shared and role-specific code.

## 4. Layout architecture
- **Desktop:** persistent sidebar or top navigation, page header, content area and optional contextual panel.
- **Mobile:** compact top bar, collapsible navigation and touch-friendly actions. The reference screens use a mobile-first dashboard with bottom navigation.
- **Shared shell:** logo/brand, page title, notification affordance, profile menu, navigation and content container.
- **Role-specific shell:** navigation items and page actions are selected according to the current role.

## 5. Shared components
- Brand header and logo area
- Sidebar / mobile navigation / bottom navigation
- Profile menu and notification indicator
- Summary statistic card
- Attendance progress ring
- Status badge: Present, Absent, Not Marked, Cancelled
- Data table with search, pagination and empty state
- Date range and subject filters
- Form field, validation message and confirmation modal
- Toast/alert message
- Loading skeleton and error state

## 6. Role modules

### Student
Dashboard, timetable, personal attendance history, subject-wise and semester-wise reports, profile and report print/download controls.

### Teacher
Dashboard, assigned periods, class roster, QR scanner screen, manual attendance screen, live present/absent/not-marked counts, cancellation form and permitted correction interface.

### Super Admin
Dashboard, student management, teacher management, class/batch management, subject and semester management, teacher assignments, timetable, holidays, institution-wide reports and settings.

## 7. Frontend data flow
1. A user opens a role-specific page.
2. The frontend displays a loading state while requesting data from the backend API.
3. The API response is validated and mapped to UI components.
4. User actions are validated in the browser for usability.
5. The frontend sends the requested action to the backend.
6. The UI reflects confirmed server results and displays success or error feedback.

The frontend must not treat client-side checks as authorization. The backend remains responsible for authentication, role permissions, data validation and record integrity.

## 8. API integration boundary
Create a single API utility module (`assets/js/api.js`) for HTTP requests. Keep endpoint paths configurable and document them with the backend team. Expected resource groups include:
- Authentication and current-user profile
- Students, teachers, classes, subjects and semesters
- Teacher/class/subject assignments
- Timetable, holidays and schedule exceptions
- Class sessions and attendance records
- Attendance summaries and report exports
- Notifications and audit-history views

Do not hardcode credentials, API keys or passwords in frontend files. Do not store sensitive authentication tokens in local storage. Follow the backend team's approved session/cookie strategy.

## 9. State and UI behaviour
- Keep filters, selected dates, pagination and modal visibility in page-level JavaScript state.
- Re-fetch or update visible data after successful mutations.
- Show loading, empty, success and failure states.
- Prevent accidental double submission by disabling the submit control while a request is pending.
- Never fabricate successful attendance results before the server confirms them.

## 10. Responsive breakpoints
Use Bootstrap breakpoints as a baseline:
- Small screens: single-column cards, horizontally scrollable tables or compact row cards.
- Medium screens: two-column dashboard cards where space permits.
- Large screens: sidebar plus multi-column dashboard and data tables.

## 11. Non-goals
No backend routes, database schema implementation, server-side role enforcement, QR token generation, report-generation engine or production authentication logic is implemented by this frontend specification.
