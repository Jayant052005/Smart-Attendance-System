# UI/UX Design Specification — Smart College Attendance Management System

## 1. Design direction
Create a trustworthy, modern academic dashboard. Follow the supplied references: navy-blue institutional header, pale blue page background, white cards, rounded corners, clear typography, compact information hierarchy and colour-coded attendance statuses.

The design should be polished but practical. Avoid excessive gradients, decorative effects or dense charts that reduce readability.

## 2. Design tokens
Suggested starting tokens; confirm final brand values with the institution.

| Token | Suggested value | Usage |
|---|---|---|
| Navy | `#102B63` | Header, section bars, primary navigation |
| Primary blue | `#1769E8` | Primary actions, links, active navigation |
| Page background | `#F1F6FF` | Main page background |
| Surface | `#FFFFFF` | Cards, tables, dialogs |
| Text primary | `#10204A` | Headings and important values |
| Text secondary | `#64748B` | Supporting labels |
| Present | `#10B981` | Present status and positive indicators |
| Absent | `#EF4444` | Absent status and error indicators |
| Not marked | `#CBD5E1` | Pending/unmarked status |
| Purple accent | `#6D4BD1` | Secondary analytics/action cards |
| Teal accent | `#0F9F83` | Timetable or secondary actions |
| Orange accent | `#F59E0B` | Profile or cautionary action cards |
| Border | `#DCE6F5` | Card and table borders |

## 3. Typography
- Use a readable sans-serif stack such as `Inter, system-ui, -apple-system, "Segoe UI", sans-serif`.
- Page title: 24–30px desktop; 20–24px mobile.
- Section title: 18–22px.
- Card metric: 26–34px.
- Body text: 14–16px.
- Supporting labels: 12–14px.
- Use font weight and spacing—not colour alone—to establish hierarchy.

## 4. Shape, spacing and elevation
- Main card radius: 16–22px.
- Small controls: 8–12px radius.
- Card padding: 16–24px desktop; 12–16px mobile.
- Use a consistent 4/8px spacing rhythm.
- Use subtle shadows and 1px borders; ensure cards remain distinct in high-contrast settings.
- Keep touch targets approximately 44px or larger.

## 5. Shared shell
### Header
- College mark and “Smart College” identity.
- Portal subtitle or role context.
- Notification affordance with unread count when available.
- Profile/avatar menu.
- On narrow screens, collapse navigation into a menu.

### Navigation
- Student and Teacher: Dashboard, Timetable, Reports, Settings/Profile.
- Super Admin: Dashboard, Manage, Analytics/Reports, Settings.
- Highlight the active destination with both colour and a visible indicator.
- Mobile may use a bottom navigation bar as shown in the references; ensure it does not cover page content.

## 6. Student portal screens
### Dashboard
1. Welcome card: student name, programme, semester and batch.
2. Metric row: overall attendance, attended classes, absent classes and enrolled subjects.
3. Quick-action cards: QR attendance, View Reports, My Timetable, Update Profile.
4. Attendance overview: percentage ring plus Present, Absent and Not Marked totals.
5. Today's timetable: subject, room, time and session status.
6. Recent activity: attendance marked and class cancellation events.

### Timetable
- Week/day selector.
- Date and class-period list.
- Subject, teacher, time and room.
- Empty state for non-teaching days or no scheduled classes.

### Attendance and reports
- Filters for date range, month, semester and subject.
- Summary cards and attendance table.
- Clearly distinguish conducted sessions from cancelled sessions.
- Print/download controls where supported.

## 7. Teacher portal screens
### Dashboard
1. Welcome card with teacher name.
2. Summary cards: total students, present, absent and attendance percentage.
3. Class overview: class/semester selector, subject and current period.
4. Prominent Scan QR and Mark Manually actions.
5. Student list: search, roll number, status, selection and pagination.
6. Attendance overview and quick actions.
7. Recent activity.

### Take attendance
- Show selected class, subject, period, date and session state.
- QR scanner panel with camera permission and camera-unavailable states.
- Manual roster with search and Present/Absent/Not Marked states.
- Live counts and clear submission action.
- Show duplicate-scan feedback without adding a duplicate row.
- Provide a separate “Class not conducted” action with a required reason field.
- Display confirmation before final submission or correction.

## 8. Super Admin portal screens
### Dashboard
- Summary cards: students, teachers, overall attendance and classes.
- Attendance overview with date-range selector, totals and trend chart.
- Quick-action grid: Manage Students, Manage Teachers, View Reports, System Settings, Classes & Subjects, Timetable & Holidays.
- Recent activities list.

### Management screens
- Students: searchable table, add/edit form, status and class assignment.
- Teachers: searchable table, add/edit form and subject/class assignment.
- Classes: programme, semester, batch and active status.
- Subjects: subject name/code and semester association.
- Timetable: class, subject, teacher, day, start/end time and optional room.
- Holidays: weekends, public/college holidays and timetable exceptions.
- Reports: class-wise, subject-wise, teacher-wise and student-wise filters.

## 9. Status and feedback patterns
- Present: green label/icon and text.
- Absent: red label/icon and text.
- Not Marked: neutral grey label/icon and text.
- Cancelled / Not Conducted: separate neutral or amber label; never style it as Absent.
- Success/error messages must include plain-language explanations.
- Confirm destructive actions and unsaved navigation where appropriate.

## 10. Responsive behaviour
- Mobile: stack metric cards, use compact cards, keep primary actions visible and convert wide tables to scrollable tables or labelled row cards.
- Tablet: use two-column card layouts where practical.
- Desktop: use a wider content grid and full data tables.
- Charts must resize without clipping labels.
- Forms should become single-column on small screens.

## 11. Accessibility
- Use semantic headings, landmarks, buttons, labels and table headers.
- Every input has a programmatic label.
- Provide keyboard focus indicators and keyboard-operable menus/dialogs.
- Do not communicate attendance state by colour alone; include text and/or icons.
- Provide alt text for meaningful images and hide decorative icons from assistive technology.
- Maintain sufficient text/background contrast and support zoom/reflow.

## 12. Content rules
- Use consistent terms: “Present”, “Absent”, “Not Marked”, “Cancelled” and “Not Conducted”.
- Display dates in a consistent institutional format and times in the configured local timezone.
- Avoid showing another student's personal attendance details in the Student portal.
- Treat names, percentages, dates and counts in the screenshots as illustrative examples, not production data.
