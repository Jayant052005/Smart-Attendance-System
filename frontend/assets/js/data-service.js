/**
 * Unified Frontend Data Service
 * Routes all data fetches, mutations, and exports through `api.js` in production.
 * Dynamically loads `mock-data.js` ONLY when `APP_CONFIG.useMockData` is enabled.
 */

import { APP_CONFIG } from "./config.js";
import { ApiError, apiDownloadFile, apiRequest, buildQueryString } from "./api.js";

let cachedMockModule = null;

async function getMockModule() {
  if (!APP_CONFIG.useMockData) {
    throw new Error("Mock data is disabled in production configuration.");
  }
  if (!cachedMockModule) {
    cachedMockModule = await import("./mock-data.js");
  }
  return cachedMockModule;
}

function downloadLocalCsv(filename, header, rows) {
  const csv = [header.join(","), ...rows.map((r) => r.join(","))].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

/* ==========================================================================
   Authentication & Current Session
   ========================================================================== */

export async function getCurrentUser(expectedRole) {
  if (APP_CONFIG.useMockData) {
    const { MOCK_USERS } = await getMockModule();
    return MOCK_USERS[expectedRole] || null;
  }
  const res = await apiRequest("/auth/me", { method: "GET" });
  return res?.user || res;
}

export async function logoutSession() {
  if (!APP_CONFIG.useMockData) {
    await apiRequest("/auth/logout", { method: "POST", body: JSON.stringify({}), redirectOn401: false });
  }
}

export async function getNotifications() {
  if (APP_CONFIG.useMockData) {
    return [
      { id: "N1", title: "Development mode notifications preview", timestamp: "Just now", read: false }
    ];
  }
  const res = await apiRequest("/notifications", { method: "GET" });
  return res?.items || [];
}

/* ==========================================================================
   Student Portal API
   ========================================================================== */

export async function getStudentDashboard() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_SUMMARIES, MOCK_STUDENT_DATA } = await getMockModule();
    return {
      profile: MOCK_STUDENT_DATA.profile,
      summary: MOCK_SUMMARIES.student,
      todayTimetable: MOCK_STUDENT_DATA.todayTimetable,
      recentActivity: MOCK_STUDENT_DATA.recentActivity
    };
  }
  return apiRequest("/student/dashboard", { method: "GET" });
}

export async function getStudentTimetable() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_STUDENT_DATA } = await getMockModule();
    return { weeklyTimetable: MOCK_STUDENT_DATA.weeklyTimetable };
  }
  return apiRequest("/student/timetable", { method: "GET" });
}

export async function getStudentAttendance(filters = {}) {
  if (APP_CONFIG.useMockData) {
    const { MOCK_STUDENT_DATA } = await getMockModule();
    const records = MOCK_STUDENT_DATA.attendanceRecords.filter((r) => {
      if (filters.dateFrom && r.date < filters.dateFrom) return false;
      if (filters.dateTo && r.date > filters.dateTo) return false;
      if (filters.month && r.month !== filters.month) return false;
      if (filters.semester && r.semester !== filters.semester) return false;
      if (filters.subject && r.subjectCode !== filters.subject) return false;
      return true;
    });
    return {
      semesters: MOCK_STUDENT_DATA.semesters,
      subjects: MOCK_STUDENT_DATA.subjects,
      records
    };
  }
  return apiRequest(`/student/attendance${buildQueryString(filters)}`, { method: "GET" });
}

export async function getStudentReports(filters = {}) {
  if (APP_CONFIG.useMockData) {
    const { MOCK_STUDENT_DATA } = await getMockModule();
    const subjectSummaries = MOCK_STUDENT_DATA.subjectSummaries.filter(
      (s) => !filters.subject || s.subjectCode === filters.subject
    );
    return {
      semesters: MOCK_STUDENT_DATA.semesters,
      subjects: MOCK_STUDENT_DATA.subjects,
      subjectSummaries
    };
  }
  return apiRequest(`/student/reports${buildQueryString(filters)}`, { method: "GET" });
}

export async function exportStudentReport(filters = {}, previewRows = []) {
  if (APP_CONFIG.useMockData) {
    downloadLocalCsv(
      "student-attendance-report.csv",
      ["Code", "Subject", "Conducted", "Present", "Absent", "Cancelled", "Percentage"],
      previewRows.map((r) => [r.subjectCode, `"${r.subject}"`, r.conducted, r.present, r.absent, r.cancelled, `${r.percentage}%`])
    );
    return;
  }
  await apiDownloadFile(`/student/reports/export${buildQueryString({ format: "csv", ...filters })}`, "student-attendance-report.csv");
}

export async function getStudentProfile() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_STUDENT_DATA } = await getMockModule();
    return { profile: MOCK_STUDENT_DATA.profile };
  }
  return apiRequest("/student/profile", { method: "GET" });
}

export async function updateStudentProfile(payload) {
  if (APP_CONFIG.useMockData) return { profile: payload, devPreview: true };
  return apiRequest("/student/profile", { method: "PUT", body: JSON.stringify(payload) });
}

export async function getStudentQr() {
  if (APP_CONFIG.useMockData) {
    return { status: "none", qrCode: null, issuedAt: null, devPreview: true };
  }
  return apiRequest("/student/me/qr", { method: "GET" });
}

/* ==========================================================================
   Teacher Portal API
   ========================================================================== */

export async function getTeacherDashboard() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_TEACHER_DATA } = await getMockModule();
    return {
      profile: MOCK_TEACHER_DATA.profile,
      assignedSessions: MOCK_TEACHER_DATA.assignedSessions,
      recentActivity: MOCK_TEACHER_DATA.recentActivity,
      rosters: MOCK_TEACHER_DATA.rosters
    };
  }
  return apiRequest("/teacher/dashboard", { method: "GET" });
}

export async function getTeacherTimetable() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_TEACHER_DATA } = await getMockModule();
    return { weeklyTimetable: MOCK_TEACHER_DATA.weeklyTimetable };
  }
  return apiRequest("/teacher/timetable", { method: "GET" });
}

export async function getTeacherSessionsData() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_TEACHER_DATA } = await getMockModule();
    return {
      profile: MOCK_TEACHER_DATA.profile,
      assignedSessions: MOCK_TEACHER_DATA.assignedSessions,
      rosters: MOCK_TEACHER_DATA.rosters,
      corrections: MOCK_TEACHER_DATA.correctionLog
    };
  }
  return apiRequest("/teacher/sessions", { method: "GET" });
}

export async function submitTeacherQrScan(sessionId, token) {
  if (APP_CONFIG.useMockData) return { devPreview: true };
  return apiRequest(`/teacher/sessions/${encodeURIComponent(sessionId)}/scan`, {
    method: "POST",
    body: JSON.stringify({ token })
  });
}

export async function startTeacherSession(sessionId) {
  if (APP_CONFIG.useMockData) {
    return { item: { id: sessionId, status: "active", sessionState: "in-progress" }, devPreview: true };
  }
  return apiRequest(`/teacher/sessions/${encodeURIComponent(sessionId)}/activate`, { method: "POST" });
}

export async function submitTeacherAttendance(sessionId, records) {
  if (APP_CONFIG.useMockData) {
    return { sessionState: "submitted", submittedAt: "Preview confirmed (Dev Mode)", devPreview: true };
  }
  return apiRequest(`/teacher/sessions/${encodeURIComponent(sessionId)}/attendance`, {
    method: "POST",
    body: JSON.stringify({ records, finalize: true })
  });
}

export async function markSessionNotConducted(sessionId, reason) {
  if (APP_CONFIG.useMockData) {
    return { sessionState: "not-conducted", notConductedReason: reason, devPreview: true };
  }
  return apiRequest(`/teacher/sessions/${encodeURIComponent(sessionId)}/not-conducted`, {
    method: "POST",
    body: JSON.stringify({ reason })
  });
}

export async function submitAttendanceCorrection(sessionId, payload) {
  if (APP_CONFIG.useMockData) return { devPreview: true };
  return apiRequest(`/teacher/sessions/${encodeURIComponent(sessionId)}/corrections`, {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function getTeacherClassRosters() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_TEACHER_DATA } = await getMockModule();
    const assignedIds = new Set(MOCK_TEACHER_DATA.assignedClassIds || []);
    const authorizedClasses = (MOCK_TEACHER_DATA.classes || [])
      .filter((c) => assignedIds.has(c.value))
      .map((c) => {
        const students = MOCK_TEACHER_DATA.rosters?.[c.value] || [];
        const classReports = (MOCK_TEACHER_DATA.reportRecords || []).filter(
          (r) => r.classId === c.value && r.sessionState === "Conducted"
        );
        const avgAttendance = classReports.length
          ? Math.round(classReports.reduce((sum, r) => sum + (r.percentage || 0), 0) / classReports.length)
          : null;
        return {
          ...c,
          totalStudents: students.length,
          conductedSessions: classReports.length,
          avgAttendance
        };
      });

    const authorizedRosters = {};
    authorizedClasses.forEach((c) => {
      authorizedRosters[c.value] = MOCK_TEACHER_DATA.rosters?.[c.value] || [];
    });

    return { classes: authorizedClasses, rosters: authorizedRosters };
  }
  return apiRequest("/teachers/me/classes", { method: "GET" });
}

export async function getTeacherClassStudents(classId, subjectId = null) {
  if (APP_CONFIG.useMockData) {
    const { MOCK_TEACHER_DATA } = await getMockModule();
    const assignedIds = MOCK_TEACHER_DATA.assignedClassIds || [];
    if (!assignedIds.includes(classId)) {
      throw new ApiError("Access denied. You are not authorized to view students in this class.", 403);
    }
    const cls = MOCK_TEACHER_DATA.classes.find((c) => c.value === classId);
    return { classInfo: cls || null, students: MOCK_TEACHER_DATA.rosters?.[classId] || [] };
  }
  const qs = buildQueryString(subjectId ? { subjectId } : {});
  return apiRequest(`/teachers/me/classes/${encodeURIComponent(classId)}/students${qs}`, { method: "GET" });
}

export async function getTeacherStudentDetail(classId, studentId, subjectId = null) {
  if (APP_CONFIG.useMockData) {
    const { MOCK_TEACHER_DATA, MOCK_ADMIN_DATA } = await getMockModule();
    const assignedIds = MOCK_TEACHER_DATA.assignedClassIds || [];
    if (!assignedIds.includes(classId)) {
      throw new ApiError("Access denied. You are not authorized to view student records for this class.", 403);
    }
    const cls = MOCK_TEACHER_DATA.classes.find((c) => c.value === classId);
    const rosterEntry = (MOCK_TEACHER_DATA.rosters?.[classId] || []).find((s) => s.id === studentId);
    if (!rosterEntry) {
      throw new ApiError("Student record not found in this assigned class.", 404);
    }
    const adminStudent = (MOCK_ADMIN_DATA.students || []).find((s) => s.id === studentId) || {};
    const classReports = (MOCK_TEACHER_DATA.reportRecords || [])
      .filter((r) => r.classId === classId)
      .map((r) => ({
        date: r.date,
        subjectCode: r.subjectCode,
        subject: r.subject,
        sessionState: r.sessionState,
        status: r.sessionState === "Not Conducted" ? "not-conducted" : rosterEntry.status
      }));

    return {
      classInfo: cls,
      student: {
        ...rosterEntry,
        email: adminStudent.email || `${rosterEntry.rollNumber.toLowerCase()}@smartcollege.edu`,
        phone: adminStudent.phone || "On institutional file",
        department: cls?.department || "Computer Science",
        programme: cls?.programme || "B.Tech CSE",
        semesterLabel: cls?.semesterLabel || "Semester 4",
        section: cls?.section || "Section A"
      },
      attendanceHistory: classReports
    };
  }
  const qs = buildQueryString(subjectId ? { subjectId } : {});
  return apiRequest(
    `/teachers/me/classes/${encodeURIComponent(classId)}/students/${encodeURIComponent(studentId)}${qs}`,
    { method: "GET" }
  );
}

export async function getTeacherReports(filters = {}) {
  if (APP_CONFIG.useMockData) {
    const { MOCK_TEACHER_DATA } = await getMockModule();
    const records = MOCK_TEACHER_DATA.reportRecords.filter((r) => {
      if (filters.dateFrom && r.date < filters.dateFrom) return false;
      if (filters.dateTo && r.date > filters.dateTo) return false;
      if (filters.month && r.month !== filters.month) return false;
      if (filters.semester && r.semester !== filters.semester) return false;
      if (filters.subject && r.subjectCode !== filters.subject) return false;
      return true;
    });
    return {
      semesters: MOCK_TEACHER_DATA.semesters,
      subjects: MOCK_TEACHER_DATA.subjects,
      records
    };
  }
  return apiRequest(`/teacher/reports${buildQueryString(filters)}`, { method: "GET" });
}

export async function exportTeacherReport(filters = {}, previewRows = []) {
  if (APP_CONFIG.useMockData) {
    downloadLocalCsv(
      "teacher-class-attendance-report.csv",
      ["Date", "Code", "Subject", "Batch", "Total", "Present", "Absent", "Session State", "Percentage"],
      previewRows.map((r) => [
        r.date,
        r.subjectCode,
        `"${r.subject}"`,
        r.classId,
        r.total,
        r.present,
        r.absent,
        r.sessionState,
        typeof r.percentage === "number" ? `${r.percentage}%` : "Excluded"
      ])
    );
    return;
  }
  await apiDownloadFile(`/teacher/reports/export${buildQueryString({ format: "csv", ...filters })}`, "teacher-class-attendance-report.csv");
}

export async function getTeacherProfile() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_TEACHER_DATA } = await getMockModule();
    return { profile: MOCK_TEACHER_DATA.profile };
  }
  return apiRequest("/teacher/profile", { method: "GET" });
}

export async function updateTeacherProfile(payload) {
  if (APP_CONFIG.useMockData) return { profile: payload, devPreview: true };
  return apiRequest("/teacher/profile", { method: "PUT", body: JSON.stringify(payload) });
}

/* ==========================================================================
   Super Admin Portal API
   ========================================================================== */

export async function getAdminDashboard(range = "7d") {
  if (APP_CONFIG.useMockData) {
    const { MOCK_SUMMARIES, MOCK_USERS, MOCK_ADMIN_DATA } = await getMockModule();
    return {
      user: MOCK_USERS.admin,
      summary: MOCK_SUMMARIES.admin,
      overviewBreakdown: MOCK_ADMIN_DATA.overviewBreakdown,
      trend: MOCK_ADMIN_DATA.trendByRange[range] || MOCK_ADMIN_DATA.trendByRange["7d"],
      recentActivity: MOCK_ADMIN_DATA.recentActivity
    };
  }
  return apiRequest(`/admin/dashboard${buildQueryString({ range })}`, { method: "GET" });
}

export async function getAdminStudents(filters = {}) {
  if (APP_CONFIG.useMockData) {
    const { MOCK_ADMIN_DATA } = await getMockModule();
    return {
      items: MOCK_ADMIN_DATA.students,
      classes: MOCK_ADMIN_DATA.classes,
      semesters: MOCK_ADMIN_DATA.semesters,
      departments: MOCK_ADMIN_DATA.departments || [],
      programmes: MOCK_ADMIN_DATA.programmes || [],
      sections: MOCK_ADMIN_DATA.sections || [],
      academicSessions: MOCK_ADMIN_DATA.academicSessions || []
    };
  }
  return apiRequest(`/admin/students${buildQueryString({ perPage: 500, ...filters })}`, { method: "GET" });
}

export async function exportAdminStudents(filters = {}, previewRows = []) {
  if (APP_CONFIG.useMockData) {
    downloadLocalCsv(
      "students-directory.csv",
      ["Student ID", "Roll No", "Full Name", "Email", "Phone", "Department", "Program", "Semester", "Section", "Class ID", "Session", "Admission Date", "Status"],
      previewRows.map((s) => [
        s.id,
        s.rollNumber,
        `"${s.name}"`,
        s.email,
        `"${s.phone || ""}"`,
        `"${s.department || ""}"`,
        `"${s.program || ""}"`,
        `"${s.semesterLabel || s.semester || ""}"`,
        `"${s.section || ""}"`,
        s.classId,
        `"${s.academicSession || ""}"`,
        s.admissionDate || "",
        s.status
      ])
    );
    return;
  }
  await apiDownloadFile(`/admin/students/export${buildQueryString({ format: "csv", ...filters })}`, "students-directory.csv");
}

export async function saveAdminStudent(id, payload) {
  if (APP_CONFIG.useMockData) return { item: { id: id || `STU-${Date.now()}`, ...payload }, devPreview: true };
  return apiRequest(id ? `/admin/students/${encodeURIComponent(id)}` : "/admin/students", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(payload)
  });
}

export async function setAdminStudentStatus(id, status) {
  if (APP_CONFIG.useMockData) return { item: { id, status }, devPreview: true };
  return apiRequest(`/admin/students/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify({ status })
  });
}

export async function getAdminTeachers() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_ADMIN_DATA } = await getMockModule();
    return { items: MOCK_ADMIN_DATA.teachers };
  }
  return apiRequest("/admin/teachers", { method: "GET" });
}

export async function saveAdminTeacher(id, payload) {
  if (APP_CONFIG.useMockData) return { item: { id: id || `TCH-${Date.now()}`, ...payload }, devPreview: true };
  return apiRequest(id ? `/admin/teachers/${encodeURIComponent(id)}` : "/admin/teachers", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(payload)
  });
}

export async function setAdminTeacherStatus(id, status) {
  if (APP_CONFIG.useMockData) return { item: { id, status }, devPreview: true };
  return apiRequest(`/admin/teachers/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify({ status })
  });
}

export async function getAdminClassesAndAssignments() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_ADMIN_DATA } = await getMockModule();
    return {
      classes: MOCK_ADMIN_DATA.classes,
      semesters: MOCK_ADMIN_DATA.semesters,
      teachers: MOCK_ADMIN_DATA.teachers,
      subjects: MOCK_ADMIN_DATA.subjects,
      assignments: MOCK_ADMIN_DATA.assignments
    };
  }
  return apiRequest("/admin/classes-overview", { method: "GET" });
}

export async function saveAdminClass(id, payload) {
  if (APP_CONFIG.useMockData) return { item: { id: id || payload.batch, status: "Active", ...payload }, devPreview: true };
  return apiRequest(id ? `/admin/classes/${encodeURIComponent(id)}` : "/admin/classes", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(payload)
  });
}

export async function getAdminClassStudents(classId) {
  if (APP_CONFIG.useMockData) {
    const { MOCK_ADMIN_DATA } = await getMockModule();
    return {
      classInfo: MOCK_ADMIN_DATA.classes.find((c) => String(c.id) === String(classId)) || null,
      items: MOCK_ADMIN_DATA.students.filter((s) => String(s.classId) === String(classId))
    };
  }
  return apiRequest(`/admin/classes/${encodeURIComponent(classId)}/students?perPage=500`, { method: "GET" });
}

export async function setAdminClassStatus(id, status) {
  if (APP_CONFIG.useMockData) return { item: { id, status }, devPreview: true };
  return apiRequest(`/admin/classes/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify({ status })
  });
}

export async function createAdminAssignment(payload) {
  if (APP_CONFIG.useMockData) return { item: { id: `ASN-${Date.now()}`, status: "Active", ...payload }, devPreview: true };
  return apiRequest("/admin/assignments", { method: "POST", body: JSON.stringify(payload) });
}

export async function deleteAdminAssignment(id) {
  if (APP_CONFIG.useMockData) return { ok: true, devPreview: true };
  return apiRequest(`/admin/assignments/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export async function getAdminSubjectsAndSemesters() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_ADMIN_DATA } = await getMockModule();
    return {
      departments: (MOCK_ADMIN_DATA.departments || []).map((name, i) => ({ id: i + 1, name, code: name.slice(0, 4).toUpperCase(), status: "Active" })),
      programs: (MOCK_ADMIN_DATA.programmes || []).map((name, i) => ({ id: i + 1, name, code: name.slice(0, 6).toUpperCase(), status: "Active" })),
      subjects: MOCK_ADMIN_DATA.subjects,
      semesters: MOCK_ADMIN_DATA.semesters
    };
  }
  return apiRequest("/admin/academic-catalog", { method: "GET" });
}

export async function saveAdminDepartment(id, payload) {
  if (APP_CONFIG.useMockData) return { item: { id: id || Date.now(), status: "Active", ...payload }, devPreview: true };
  return apiRequest(id ? `/admin/departments/${encodeURIComponent(id)}` : "/admin/departments", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(payload)
  });
}

export async function setAdminDepartmentStatus(id, status) {
  if (APP_CONFIG.useMockData) return { item: { id, status }, devPreview: true };
  return apiRequest(`/admin/departments/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify({ status })
  });
}

export async function saveAdminProgram(id, payload) {
  if (APP_CONFIG.useMockData) return { item: { id: id || Date.now(), status: "Active", ...payload }, devPreview: true };
  return apiRequest(id ? `/admin/programs/${encodeURIComponent(id)}` : "/admin/programs", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(payload)
  });
}

export async function setAdminProgramStatus(id, status) {
  if (APP_CONFIG.useMockData) return { item: { id, status }, devPreview: true };
  return apiRequest(`/admin/programs/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify({ status })
  });
}

export async function saveAdminSubject(id, payload) {
  if (APP_CONFIG.useMockData) return { item: { id: id || `SUB-${Date.now()}`, status: "Active", ...payload }, devPreview: true };
  return apiRequest(id ? `/admin/subjects/${encodeURIComponent(id)}` : "/admin/subjects", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(payload)
  });
}

export async function setAdminSubjectStatus(id, status) {
  if (APP_CONFIG.useMockData) return { item: { id, status }, devPreview: true };
  return apiRequest(`/admin/subjects/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify({ status })
  });
}

export async function saveAdminSemester(id, payload) {
  if (APP_CONFIG.useMockData) return { item: { id: id || payload.code.toLowerCase(), ...payload }, devPreview: true };
  return apiRequest(id ? `/admin/semesters/${encodeURIComponent(id)}` : "/admin/semesters", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(payload)
  });
}

export async function setAdminSemesterStatus(id, status) {
  if (APP_CONFIG.useMockData) return { item: { id, status }, devPreview: true };
  return apiRequest(`/admin/semesters/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify({ status })
  });
}

export async function getAdminTimetable() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_ADMIN_DATA } = await getMockModule();
    return {
      items: MOCK_ADMIN_DATA.timetableSlots,
      classes: MOCK_ADMIN_DATA.classes,
      subjects: MOCK_ADMIN_DATA.subjects,
      teachers: MOCK_ADMIN_DATA.teachers
    };
  }
  return apiRequest("/admin/timetable", { method: "GET" });
}

export async function saveAdminTimetableSlot(id, payload) {
  if (APP_CONFIG.useMockData) return { item: { id: id || `TT-${Date.now()}`, ...payload }, devPreview: true };
  return apiRequest(id ? `/admin/timetable/${encodeURIComponent(id)}` : "/admin/timetable", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(payload)
  });
}

export async function deleteAdminTimetableSlot(id) {
  if (APP_CONFIG.useMockData) return { ok: true, devPreview: true };
  return apiRequest(`/admin/timetable/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export async function getAdminHolidays() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_ADMIN_DATA } = await getMockModule();
    return { weekendSettings: MOCK_ADMIN_DATA.weekendSettings, items: MOCK_ADMIN_DATA.holidays };
  }
  return apiRequest("/admin/holidays", { method: "GET" });
}

export async function saveAdminWeekendPolicy(payload) {
  if (APP_CONFIG.useMockData) return { ...payload, devPreview: true };
  return apiRequest("/admin/weekend-policy", { method: "PUT", body: JSON.stringify(payload) });
}

export async function saveAdminHoliday(id, payload) {
  if (APP_CONFIG.useMockData) return { item: { id: id || `HOL-${Date.now()}`, ...payload }, devPreview: true };
  return apiRequest(id ? `/admin/holidays/${encodeURIComponent(id)}` : "/admin/holidays", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(payload)
  });
}

export async function deleteAdminHoliday(id) {
  if (APP_CONFIG.useMockData) return { ok: true, devPreview: true };
  return apiRequest(`/admin/holidays/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export async function getAdminReports(filters = {}) {
  if (APP_CONFIG.useMockData) {
    const { MOCK_ADMIN_DATA } = await getMockModule();
    const records = MOCK_ADMIN_DATA.reportRecords.filter((r) => {
      if (filters.classId && r.classId !== filters.classId) return false;
      if (filters.studentClassId && r.classId !== filters.studentClassId) return false;
      if (filters.teacherId && r.teacherId !== filters.teacherId) return false;
      if (filters.dateFrom && r.date < filters.dateFrom) return false;
      if (filters.dateTo && r.date > filters.dateTo) return false;
      if (filters.month && r.month !== filters.month) return false;
      if (filters.semester && r.semester !== filters.semester) return false;
      if (filters.subject && r.subjectCode !== filters.subject) return false;
      return true;
    });
    return {
      classes: MOCK_ADMIN_DATA.classes,
      teachers: MOCK_ADMIN_DATA.teachers,
      students: MOCK_ADMIN_DATA.students,
      semesters: MOCK_ADMIN_DATA.semesters.map((s) => ({ value: s.id, label: s.name })),
      subjects: MOCK_ADMIN_DATA.subjects.map((s) => ({ value: s.code, label: `${s.code} — ${s.name}` })),
      records
    };
  }
  return apiRequest(`/admin/reports${buildQueryString(filters)}`, { method: "GET" });
}

export async function exportAdminReport(filters = {}, previewRows = []) {
  if (APP_CONFIG.useMockData) {
    downloadLocalCsv(
      "institution-attendance-report.csv",
      ["Date", "Class", "Code", "Subject", "Teacher", "Present", "Absent", "Session State", "Percentage"],
      previewRows.map((r) => [
        r.date,
        r.classId,
        r.subjectCode,
        `"${r.subject}"`,
        `"${r.teacherName}"`,
        r.present,
        r.absent,
        r.sessionState,
        typeof r.percentage === "number" ? `${r.percentage}%` : "Excluded"
      ])
    );
    return;
  }
  await apiDownloadFile(`/admin/reports/export${buildQueryString({ format: "csv", ...filters })}`, "institution-attendance-report.csv");
}

export async function getAdminSettings() {
  if (APP_CONFIG.useMockData) {
    const { MOCK_ADMIN_DATA } = await getMockModule();
    return { settings: { ...MOCK_ADMIN_DATA.settings } };
  }
  return apiRequest("/admin/settings", { method: "GET" });
}

export async function saveAdminSettings(payload) {
  if (APP_CONFIG.useMockData) return { settings: payload, devPreview: true };
  return apiRequest("/admin/settings", { method: "PUT", body: JSON.stringify(payload) });
}
