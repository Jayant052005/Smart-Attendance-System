# Frontend Implementation Tasks

## Phase 1 — Project foundation
- [x] Create the frontend folder structure.
- [x] Add Bootstrap 5 and the agreed icon library.
- [x] Create global CSS variables for colour, spacing, typography, radius and shadows.
- [x] Build shared header, navigation, page container and footer/bottom-navigation components.
- [x] Create responsive breakpoints and common utility classes.
- [x] Add a development-only mock data layer, clearly separated from API data.

## Phase 2 — Shared UI components
- [x] Summary statistic card.
- [x] Attendance progress ring.
- [x] Present/Absent/Not Marked/Cancelled badges.
- [x] Searchable data table with pagination.
- [x] Form controls and inline validation.
- [x] Confirmation modal.
- [x] Toast/alert component.
- [x] Loading, empty and error states.
- [x] Date, month, semester and subject filter controls.
- [x] Chart container and responsive chart defaults.

## Phase 3 — Student portal
- [x] Student login UI.
- [x] Student dashboard and welcome panel.
- [x] Attendance summary cards.
- [x] Attendance overview and status legend.
- [x] Today's timetable card/list.
- [x] Recent activity list.
- [x] Weekly timetable screen.
- [x] Personal attendance history.
- [x] Daily/monthly/subject-wise/semester-wise report filters.
- [x] Print/download report controls.
- [x] Student profile screen.
- [x] Mobile bottom navigation.

## Phase 4 — Teacher portal
- [x] Teacher login UI.
- [x] Teacher dashboard and class overview.
- [x] Assigned periods/timetable view.
- [x] Student roster with search and pagination.
- [x] Attendance draft status controls.
- [x] QR scanner screen and camera permission states.
- [x] Duplicate-scan feedback UI.
- [x] Manual attendance workflow.
- [x] Live draft counts for present, absent and not marked.
- [x] Submit attendance confirmation and result state.
- [x] Not-conducted form with required reason.
- [x] Permitted correction UI with reason field.
- [x] Teacher reports and profile screen.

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
