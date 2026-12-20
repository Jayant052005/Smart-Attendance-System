-- Smart College Attendance Management System
-- Initial PostgreSQL schema. Review before production.
-- Initial institution timezone: Asia/Kolkata.
-- Use SQLAlchemy models + Flask-Migrate/Alembic for ongoing schema evolution.

BEGIN;

CREATE TABLE users (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role VARCHAR(20) NOT NULL CHECK (role IN ('student','teacher','admin')),
  full_name VARCHAR(160) NOT NULL,
  phone VARCHAR(30),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  last_login_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE departments (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  program_id BIGINT,
  name VARCHAR(120) NOT NULL UNIQUE,
  code VARCHAR(30) UNIQUE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- Courses / Programs
CREATE TABLE programs (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  department_id BIGINT REFERENCES departments(id) ON DELETE RESTRICT,
  name VARCHAR(120) NOT NULL,
  code VARCHAR(30) NOT NULL UNIQUE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);

ALTER TABLE departments
  ADD CONSTRAINT fk_departments_program
  FOREIGN KEY (program_id) REFERENCES programs(id) ON DELETE RESTRICT;

CREATE OR REPLACE VIEW courses AS
  SELECT id, department_id, name, code, is_active FROM programs;

CREATE TABLE academic_terms (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  program_id BIGINT REFERENCES programs(id) ON DELETE RESTRICT,
  department_id BIGINT REFERENCES departments(id) ON DELETE RESTRICT,
  name VARCHAR(100) NOT NULL,
  academic_year VARCHAR(20) NOT NULL,
  semester_number SMALLINT,
  starts_on DATE NOT NULL,
  ends_on DATE NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  CHECK (ends_on >= starts_on),
  UNIQUE (program_id, department_id, name, academic_year)
);

CREATE TABLE classes (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  program_id BIGINT REFERENCES programs(id) ON DELETE RESTRICT,
  term_id BIGINT NOT NULL REFERENCES academic_terms(id) ON DELETE RESTRICT,
  name VARCHAR(160) NOT NULL,
  batch_label VARCHAR(80),
  section VARCHAR(30),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (term_id, name, section)
);

CREATE TABLE students (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id BIGINT NOT NULL UNIQUE REFERENCES users(id) ON DELETE RESTRICT,
  institutional_id VARCHAR(60) NOT NULL UNIQUE,
  date_of_birth DATE,
  admission_date DATE,
  profile_photo_url TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE teachers (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id BIGINT NOT NULL UNIQUE REFERENCES users(id) ON DELETE RESTRICT,
  employee_id VARCHAR(60) NOT NULL UNIQUE,
  department_id BIGINT REFERENCES departments(id) ON DELETE RESTRICT,
  designation VARCHAR(100),
  profile_photo_url TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE subjects (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  program_id BIGINT REFERENCES programs(id) ON DELETE RESTRICT,
  term_id BIGINT NOT NULL REFERENCES academic_terms(id) ON DELETE RESTRICT,
  name VARCHAR(150) NOT NULL,
  code VARCHAR(40) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE (term_id, code)
);

CREATE TABLE student_enrollments (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  student_id BIGINT NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
  class_id BIGINT NOT NULL REFERENCES classes(id) ON DELETE RESTRICT,
  term_id BIGINT NOT NULL REFERENCES academic_terms(id) ON DELETE RESTRICT,
  enrolled_on DATE NOT NULL DEFAULT CURRENT_DATE,
  ended_on DATE,
  status VARCHAR(20) NOT NULL DEFAULT 'active'
    CHECK (status IN ('active','completed','withdrawn')),
  CHECK (ended_on IS NULL OR ended_on >= enrolled_on),
  UNIQUE (student_id, class_id, term_id)
);

CREATE TABLE teacher_assignments (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  teacher_id BIGINT NOT NULL REFERENCES teachers(id) ON DELETE RESTRICT,
  class_id BIGINT NOT NULL REFERENCES classes(id) ON DELETE RESTRICT,
  subject_id BIGINT NOT NULL REFERENCES subjects(id) ON DELETE RESTRICT,
  term_id BIGINT NOT NULL REFERENCES academic_terms(id) ON DELETE RESTRICT,
  assigned_from DATE,
  assigned_until DATE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  CHECK (assigned_until IS NULL OR assigned_from IS NULL OR assigned_until >= assigned_from),
  UNIQUE (teacher_id, class_id, subject_id, term_id)
);

CREATE TABLE timetable_entries (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  class_id BIGINT NOT NULL REFERENCES classes(id) ON DELETE RESTRICT,
  subject_id BIGINT NOT NULL REFERENCES subjects(id) ON DELETE RESTRICT,
  teacher_id BIGINT NOT NULL REFERENCES teachers(id) ON DELETE RESTRICT,
  term_id BIGINT NOT NULL REFERENCES academic_terms(id) ON DELETE RESTRICT,
  day_of_week SMALLINT NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
  starts_at TIME NOT NULL,
  ends_at TIME NOT NULL,
  room VARCHAR(80),
  effective_from DATE NOT NULL,
  effective_until DATE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  CHECK (ends_at > starts_at),
  CHECK (effective_until IS NULL OR effective_until >= effective_from)
);

CREATE TABLE holidays (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  holiday_date DATE NOT NULL UNIQUE,
  name VARCHAR(160) NOT NULL,
  description TEXT,
  created_by BIGINT REFERENCES users(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE timetable_exceptions (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  timetable_entry_id BIGINT NOT NULL REFERENCES timetable_entries(id) ON DELETE RESTRICT,
  exception_date DATE NOT NULL,
  exception_type VARCHAR(20) NOT NULL
    CHECK (exception_type IN ('cancelled','rescheduled','extra_class')),
  replacement_date DATE,
  replacement_starts_at TIME,
  replacement_ends_at TIME,
  reason TEXT,
  created_by BIGINT REFERENCES users(id) ON DELETE SET NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (timetable_entry_id, exception_date),
  CHECK (
    exception_type <> 'rescheduled'
    OR (replacement_date IS NOT NULL AND replacement_starts_at IS NOT NULL
        AND replacement_ends_at IS NOT NULL AND replacement_ends_at > replacement_starts_at)
  )
);

CREATE TABLE class_sessions (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  timetable_entry_id BIGINT NOT NULL REFERENCES timetable_entries(id) ON DELETE RESTRICT,
  session_date DATE NOT NULL,
  starts_at TIMESTAMPTZ NOT NULL,
  ends_at TIMESTAMPTZ NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'scheduled'
    CHECK (status IN ('scheduled','conducted','not_conducted')),
  not_conducted_reason TEXT,
  opened_at TIMESTAMPTZ,
  submitted_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (timetable_entry_id, session_date),
  CHECK (ends_at > starts_at),
  CHECK (
    status <> 'not_conducted'
    OR (not_conducted_reason IS NOT NULL AND LENGTH(TRIM(not_conducted_reason)) > 0)
  )
);

CREATE TABLE attendance_records (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  session_id BIGINT NOT NULL REFERENCES class_sessions(id) ON DELETE RESTRICT,
  student_id BIGINT NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
  status VARCHAR(20) NOT NULL CHECK (status IN ('present','absent')),
  capture_method VARCHAR(20) NOT NULL CHECK (capture_method IN ('qr','manual')),
  note TEXT,
  recorded_by BIGINT NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (session_id, student_id)
);

-- Opaque random identifier only; never place student PII in the QR payload.
CREATE TABLE student_qr_identifiers (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  student_id BIGINT NOT NULL REFERENCES students(id) ON DELETE RESTRICT,
  identifier_hash TEXT NOT NULL UNIQUE,
  issued_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  revoked_at TIMESTAMPTZ,
  issued_by BIGINT REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE audit_logs (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  actor_user_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
  action VARCHAR(100) NOT NULL,
  entity_type VARCHAR(80) NOT NULL,
  entity_id BIGINT,
  old_values JSONB,
  new_values JSONB,
  reason TEXT,
  occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE notifications (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title VARCHAR(180) NOT NULL,
  message TEXT NOT NULL,
  read_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_enrollments_class_status ON student_enrollments(class_id, status);
CREATE INDEX idx_assignments_teacher_term ON teacher_assignments(teacher_id, term_id, is_active);
CREATE INDEX idx_timetable_class_day ON timetable_entries(class_id, day_of_week, is_active);
CREATE INDEX idx_timetable_teacher_day ON timetable_entries(teacher_id, day_of_week, is_active);
CREATE INDEX idx_sessions_date_status ON class_sessions(session_date, status);
CREATE INDEX idx_attendance_student ON attendance_records(student_id, recorded_at DESC);
CREATE INDEX idx_attendance_session ON attendance_records(session_id);
CREATE INDEX idx_audit_entity ON audit_logs(entity_type, entity_id, occurred_at DESC);
CREATE INDEX idx_notifications_user_unread ON notifications(user_id, read_at);

COMMIT;

-- Service-layer requirements:
-- * Verify teacher assignment and active student enrollment before recording.
-- * Use a transaction; UNIQUE(session_id, student_id) prevents duplicates.
-- * Not-conducted sessions are excluded from absence/denominator calculations.
-- * Corrections must write old value, new value, actor, timestamp and reason to audit_logs.
-- * Validate class/subject/teacher/term consistency and timetable conflicts.
-- * Enforce authorization in Flask, not only in the frontend.
