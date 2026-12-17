# Smart College Attendance Management System — Frontend

## Overview
Responsive HTML5, CSS3, ES6+ JavaScript, and Bootstrap 5 frontend for the **Student**, **Teacher**, and **Super Admin** portals.

## Current Status
- **Phase 1 — Project Foundation:** Complete (`index.html`, role directories, Bootstrap 5.3.3, Bootstrap Icons 1.11.3, CSS design tokens, shared shell, responsive breakpoints, mock data layer)
- **Phase 2 — Shared UI Components:** Complete (stat cards, SVG progress ring, status badges, searchable/paginated data table, filter bar, forms/validation, confirmation modal, toasts, loading/empty/error states, Chart.js wrapper)
- **Phase 3 — Student Portal:** Complete (login, dashboard, weekly timetable, personal attendance history, subject-wise reports with print/CSV export, profile)
- **Phase 4 — Teacher Portal:** Complete (login, dashboard, assigned timetable, class roster, QR + manual attendance, class not-conducted form, permitted corrections, reports, profile)
- **Phase 5 — Super Admin Portal:** Complete (login, dashboard with trend chart, student/teacher/class/subject/timetable/holiday CRUD, institution reports, settings)
- **Phase 6 — API Integration Boundary:** Complete (`api-contract.md`, `config.js`, `api.js`, `data-service.js` with `401`/`403`/validation/network/5xx handling and automatic mock-data disabling on non-local hosts)
- **Phase 7 — Quality & Release:** Static audits & documentation complete; live browser, HTTPS camera, and product-owner review pending.

## Running Locally
Serve the `frontend/` directory with any static HTTP server (required for ES modules):

```bash
cd frontend
python -m http.server 5500
```

Then open `http://localhost:5500` in your browser.

### Switching Between Mock Mode and Live Backend API
Configuration lives in `assets/js/config.js` (`APP_CONFIG`):
- On `localhost` / `127.0.0.1` / `file:`, `useMockData` defaults to `true`.
- On non-local deployed hosts, `useMockData` automatically defaults to `false` and requests go to `APP_CONFIG.apiBaseUrl` (default `/api/v1`).
- You can override runtime settings before scripts load via `window.__SC_CONFIG__ = { useMockData: false, apiBaseUrl: "https://your-api.example/api/v1" }`.

## Known Limitations
- **Backend Dependency:** The `backend/` directory is not implemented yet; live persistence, authentication/session cookies, authoritative percentages, and server-side exports require the Flask/PostgreSQL backend defined in `api-contract.md`.
- **HTTPS Requirement for Camera:** Browser camera access (`navigator.mediaDevices.getUserMedia`) for Teacher QR scanning requires `localhost` or an HTTPS deployment.
- **Manual/Live QA Pending:** Cross-browser mobile/tablet viewport testing, live HTTPS camera permission testing, and product-owner sign-off remain open before production release.
