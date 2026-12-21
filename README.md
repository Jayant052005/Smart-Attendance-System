# Smart College Attendance Management System

A centralized, role-based web platform for managing college attendance across **Super Admin**, **Teacher**, and **Student** portals.

---

## Demo Video

- **[Watch Project Demo Video (MP4)](docs/demo.mp4)** — Walkthrough of the Portal Entry, Student Portal, Teacher Portal, and Super Admin Portal.

<video src="docs/demo.mp4" controls width="100%"></video>

---

## Project Structure

```text
Smart Attendance System/
├── backend/     # Flask REST API, SQLAlchemy models, Alembic migrations, and pytest suite
└── frontend/    # Responsive HTML5, CSS3, ES6+ JavaScript, and Bootstrap 5 portals
```

---

## Tech Stack

- **Backend:** Python 3.14, Flask 3, SQLAlchemy 2, Flask-Migrate (Alembic), Flask-Login, Flask-CORS, Werkzeug, PostgreSQL (`psycopg` / SQLite for local dev), `qrcode`, `Pillow`, `openpyxl`, `ReportLab`, `pytest`
- **Frontend:** HTML5, CSS3, ES6+ JavaScript (no framework), Bootstrap 5.3.3, Bootstrap Icons 1.11.3, Chart.js, Browser Camera / QR scanning APIs

---

## Quick Start (Run Both Backend & Frontend)

### 1. Backend (Flask API — Port `5000`)

```powershell
cd "c:\vs_code\PROJECTS\my_project\Smart Attendance System\backend"

# (First-time setup only, if .venv does not exist)
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt

# Apply database migrations
.\.venv\Scripts\flask.exe --app run.py db upgrade

# Start the Flask server
.\.venv\Scripts\python.exe run.py
```

- **API Base URL:** `http://127.0.0.1:5000/api/v1`
- **Health Check:** `http://127.0.0.1:5000/api/v1/health`
- **Environment Variables:** Copy `backend/.env.example` to `backend/.env` for PostgreSQL `DATABASE_URL`, `SECRET_KEY`, `TIMEZONE=Asia/Kolkata`, and `CORS_ORIGINS`. If `DATABASE_URL` is omitted in development, it uses `backend/instance/smart_attendance_dev.db`.

### 2. Frontend (Static Server — Port `5500`)

Open a second terminal:

```powershell
cd "c:\vs_code\PROJECTS\my_project\Smart Attendance System\frontend"
python -m http.server 5500
```

- **Portal Entry Page:** `http://localhost:5500/index.html`
- **Mode Switching:** Configured in `frontend/assets/js/config.js` (`APP_CONFIG.useMockData`). Localhost defaults to mock data for UI preview; set `useMockData: false` and `apiBaseUrl: "http://127.0.0.1:5000/api/v1"` via `window.__SC_CONFIG__` to connect to the live backend.

---

## Core Portals & Workflows

- **Super Admin:** Manage departments, programs, academic terms, classes/sections, subjects, students (with order-independent classification & transfers), teachers, assignments, timetables, holidays/exceptions, institutional reports, and QR revocation/rotation.
- **Teacher:** View assigned classes and periods, start/close attendance sessions, scan student QR credentials continuously, mark manual attendance, submit *Class Not Conducted* reasons, record permitted corrections, and view class reports.
- **Student:** View personal profile, personal QR code, daily/weekly timetable, personal attendance history, and subject-wise/semester-wise reports (with Print/CSV export).

---

## Running Tests

```powershell
cd "c:\vs_code\PROJECTS\my_project\Smart Attendance System\backend"
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Detailed Documentation

- **Backend Documentation:** [backend/README.md](backend/README.md) | [backend/api-specification.md](backend/api-specification.md) | [backend/database-schema.md](backend/database-schema.md)
- **Frontend Documentation:** [frontend/README.md](frontend/README.md) | [frontend/api-contract.md](frontend/api-contract.md) | [frontend/architecture.md](frontend/architecture.md)




Run:
for backend:
cd "c:\vs_code\PROJECTS\my_project\Smart Attendance System\backend"
.\.venv\Scripts\python.exe run.py

for frontend:
cd "c:\vs_code\PROJECTS\my_project\Smart Attendance System\frontend"
python -m http.server 5500


Poweshell me run karna hoga:
cd "c:\vs_code\PROJECTS\my_project\Smart Attendance System\backend"
.\.venv\Scripts\python.exe -c "from app import create_app; from app.extensions import db; app = create_app(); app.app_context().push(); db.create_all(); print('TABLES_CREATED')"
.\.venv\Scripts\python.exe -m flask --app run.py seed-dev

