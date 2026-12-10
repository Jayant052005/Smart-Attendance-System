# Frontend Implementation Tasks

## Phase 1 — Project foundation
- [ ] Create the frontend folder structure.
- [ ] Add Bootstrap 5 and the agreed icon library.
- [ ] Create global CSS variables for colour, spacing, typography, radius and shadows.
- [ ] Build shared header, navigation, page container and footer/bottom-navigation components.
- [ ] Create responsive breakpoints and common utility classes.
- [ ] Add a development-only mock data layer, clearly separated from API data.

## Phase 2 — Shared UI components
- [ ] Summary statistic card.
- [ ] Attendance progress ring.
- [ ] Present/Absent/Not Marked/Cancelled badges.
- [ ] Searchable data table with pagination.
- [ ] Form controls and inline validation.
- [ ] Confirmation modal.
- [ ] Toast/alert component.
- [ ] Loading, empty and error states.
- [ ] Date, month, semester and subject filter controls.
- [ ] Chart container and responsive chart defaults.

## Phase 3 — Student portal
- [ ] Student login UI.
- [ ] Student dashboard and welcome panel.
- [ ] Attendance summary cards.
- [ ] Attendance overview and status legend.
- [ ] Today's timetable card/list.
- [ ] Recent activity list.
- [ ] Weekly timetable screen.
- [ ] Personal attendance history.
- [ ] Daily/monthly/subject-wise/semester-wise report filters.
- [ ] Print/download report controls.
- [ ] Student profile screen.
- [ ] Mobile bottom navigation.

## Phase 4 — Teacher portal
- [ ] Teacher login UI.
- [ ] Teacher dashboard and class overview.
- [ ] Assigned periods/timetable view.
- [ ] Student roster with search and pagination.
- [ ] Attendance draft status controls.
- [ ] QR scanner screen and camera permission states.
- [ ] Duplicate-scan feedback UI.
- [ ] Manual attendance workflow.
- [ ] Live draft counts for present, absent and not marked.
- [ ] Submit attendance confirmation and result state.
- [ ] Not-conducted form with required reason.
- [ ] Permitted correction UI with reason field.
- [ ] Teacher reports and profile screen.

## Phase 5 — Super Admin portal
- [ ] Admin login UI.
- [ ] Admin dashboard summary cards.
- [ ] Attendance overview and trend chart.
- [ ] Recent activity panel.
- [ ] Student list/add/edit/deactivate screens.
- [ ] Teacher list/add/edit/deactivate screens.
- [ ] Class and batch management.
- [ ] Subject and semester management.
- [ ] Teacher/class/subject assignment screens.
- [ ] Weekly timetable management.
- [ ] Weekend, holiday and exception management.
- [ ] Institution-wide reports and filters.
- [ ] Settings screen.

## Phase 6 — API integration (frontend boundary only)
- [ ] Agree endpoint paths and request/response contracts with backend developers.
- [ ] Implement a reusable fetch/API client.
- [ ] Implement current-user/session UI handling.
- [ ] Connect dashboard summary data.
- [ ] Connect timetable and roster data.
- [ ] Connect attendance scan/manual submission actions.
- [ ] Connect not-conducted and correction actions.
- [ ] Connect management CRUD forms.
- [ ] Connect report filters and export endpoints.
- [ ] Handle 401, 403, validation, network and server errors.
- [ ] Remove or disable mock data in production configuration.

## Phase 7 — Quality and release
- [ ] Complete the testing checklist in `testing.md`.
- [ ] Check all pages at mobile, tablet and desktop widths.
- [ ] Check keyboard and screen-reader basics.
- [ ] Check browser camera permissions on supported HTTPS deployment.
- [ ] Verify all links, buttons, filters and forms.
- [ ] Verify no secrets or sensitive sample data are committed.
- [ ] Update README with run instructions and known limitations.
- [ ] Obtain product-owner review of all three portals.

## Suggested delivery order
1. Shared foundation and components.
2. Student dashboard and reports.
3. Teacher attendance workflow.
4. Admin dashboard and management screens.
5. API integration and cross-role testing.
