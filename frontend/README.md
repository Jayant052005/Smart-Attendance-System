# Smart College Attendance Management System — Frontend

## Overview
Responsive HTML5, CSS3, ES6+ JavaScript, and Bootstrap 5 frontend for Student, Teacher, and Super Admin portals.

## Current Status
- **Phase 1 (Project Foundation):** Complete
  - Role-based folder structure (`student/`, `teacher/`, `admin/`, `assets/`)
  - Bootstrap 5.3.3 and Bootstrap Icons 1.11.3
  - Global CSS design tokens (`assets/css/styles.css`)
  - Shared shell, navigation, and badges (`assets/css/components.css`, `assets/js/components/shell.js`)
  - Responsive breakpoints (`assets/css/responsive.css`)
  - Development-only mock data layer (`assets/js/mock-data.js`) separated from the API boundary (`assets/js/api.js`)

## Running Locally
Serve the `frontend/` directory with any static HTTP server (required for ES modules):

```bash
cd frontend
python -m http.server 5500
```

Then open `http://localhost:5500` in your browser.

## Known Limitations
- Backend APIs are not connected yet; pages currently run in development mode with illustrative mock data.
- Individual portal features (Phases 2–5) are scaffolded and ready for implementation.
