/**
 * Student Portal Module
 * Powers dashboard, timetable, attendance history, reports, and profile pages.
 */

import { MOCK_CONFIG, MOCK_SUMMARIES, MOCK_STUDENT_DATA } from "./mock-data.js";
import { createStatCard, createStatusBadge, createProgressRing } from "./components/cards.js";
import { createDataTable } from "./components/data-table.js";
import { createFilterBar } from "./components/filters.js";
import { renderEmptyState, showToast } from "./components/feedback.js";
import { validateRequiredFields, setFormPending } from "./forms.js";
import { apiRequest } from "./api.js";

function createEl(tag, className, text = null) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== null) el.textContent = text;
  return el;
}

function initDashboard() {
  const { profile, todayTimetable, recentActivity } = MOCK_STUDENT_DATA;
  const summary = MOCK_SUMMARIES.student;

  const welcomeName = document.getElementById("studentWelcomeName");
  const welcomeMeta = document.getElementById("studentWelcomeMeta");
  if (welcomeName) welcomeName.textContent = `Welcome back, ${profile.name}`;
  if (welcomeMeta) {
    welcomeMeta.textContent = `${profile.programme} • ${profile.semester} • Batch ${profile.batch}`;
  }

  const statsHost = document.getElementById("studentStatsRow");
  if (statsHost) {
    const cards = [
      { label: "Overall Attendance", value: `${summary.overallPercentage}%`, icon: "bi-percent", accent: "primary" },
      { label: "Classes Attended", value: summary.attendedClasses, icon: "bi-check2-circle", accent: "present" },
      { label: "Classes Absent", value: summary.absentClasses, icon: "bi-x-circle", accent: "absent" },
      { label: "Enrolled Subjects", value: summary.enrolledSubjects, icon: "bi-book", accent: "purple" }
    ];
    const frag = document.createDocumentFragment();
    cards.forEach((c) => {
      const col = createEl("div", "col-12 col-sm-6 col-xl-3");
      col.appendChild(createStatCard(c));
      frag.appendChild(col);
    });
    statsHost.replaceChildren(frag);
  }

  const ringHost = document.getElementById("studentAttendanceOverview");
  if (ringHost) {
    ringHost.replaceChildren(
      createProgressRing({
        percentage: summary.overallPercentage,
        caption: "Overall",
        breakdown: [
          { key: "present", label: "Present", count: summary.attendedClasses },
          { key: "absent", label: "Absent", count: summary.absentClasses },
          { key: "not-marked", label: "Not Marked", count: summary.notMarkedClasses }
        ]
      })
    );
  }

  const todayHost = document.getElementById("studentTodayTimetable");
  if (todayHost) {
    if (!todayTimetable.length) {
      renderEmptyState(todayHost, "No classes scheduled for today.", "bi-calendar-check");
    } else {
      const frag = document.createDocumentFragment();
      todayTimetable.forEach((item) => {
        const row = createEl("div", "sc-list-item");
        const left = createEl("div");
        const title = createEl("div", "fw-semibold", `${item.subjectCode} — ${item.subject}`);
        const sub = createEl("div", "sc-label-muted", `${item.time} • ${item.room} • ${item.teacher}`);
        left.append(title, sub);
        if (item.note) {
          left.appendChild(createEl("div", "sc-label-muted fst-italic", `Note: ${item.note}`));
        }
        row.append(left, createStatusBadge(item.status));
        frag.appendChild(row);
      });
      todayHost.replaceChildren(frag);
    }
  }

  const activityHost = document.getElementById("studentRecentActivity");
  if (activityHost) {
    if (!recentActivity.length) {
      renderEmptyState(activityHost, "No recent activity.", "bi-clock-history");
    } else {
      const frag = document.createDocumentFragment();
      recentActivity.forEach((act) => {
        const row = createEl("div", "sc-list-item");
        const left = createEl("div");
        left.append(
          createEl("div", "fw-medium", act.title),
          createEl("div", "sc-label-muted", act.timestamp)
        );
        row.append(left, createStatusBadge(act.status));
        frag.appendChild(row);
      });
      activityHost.replaceChildren(frag);
    }
  }
}

function initTimetable() {
  const days = Object.keys(MOCK_STUDENT_DATA.weeklyTimetable);
  const pillsHost = document.getElementById("timetableDayPills");
  const listHost = document.getElementById("timetableDayList");
  const dayHeading = document.getElementById("timetableDayHeading");
  if (!pillsHost || !listHost) return;

  let selectedDay = "Monday";

  const renderDay = () => {
    if (dayHeading) dayHeading.textContent = `${selectedDay} Schedule`;
    pillsHost.querySelectorAll("button").forEach((btn) => {
      const active = btn.dataset.day === selectedDay;
      btn.className = `btn sc-touch-target ${active ? "btn-primary" : "btn-outline-secondary"}`;
      btn.setAttribute("aria-pressed", String(active));
    });

    const periods = MOCK_STUDENT_DATA.weeklyTimetable[selectedDay] || [];
    if (!periods.length) {
      const msg = selectedDay === "Saturday" || selectedDay === "Sunday"
        ? `No classes scheduled on ${selectedDay} (default non-teaching day).`
        : `No classes scheduled for ${selectedDay}.`;
      renderEmptyState(listHost, msg, "bi-calendar-x");
      return;
    }

    const frag = document.createDocumentFragment();
    periods.forEach((p) => {
      const row = createEl("div", "sc-list-item");
      const left = createEl("div");
      left.append(
        createEl("div", "fw-semibold", p.subject),
        createEl("div", "sc-label-muted", `${p.time} • ${p.teacher} • ${p.room}`)
      );
      const badge = p.status === "scheduled"
        ? createEl("span", "sc-badge sc-badge-not-marked", "Scheduled")
        : createStatusBadge(p.status);
      row.append(left, badge);
      frag.appendChild(row);
    });
    listHost.replaceChildren(frag);
  };

  days.forEach((day) => {
    const btn = createEl("button", "btn btn-outline-secondary sc-touch-target", day);
    btn.type = "button";
    btn.dataset.day = day;
    btn.addEventListener("click", () => {
      selectedDay = day;
      renderDay();
    });
    pillsHost.appendChild(btn);
  });

  renderDay();
}

function filterAttendanceRows(rows, filters) {
  return rows.filter((r) => {
    if (filters.dateFrom && r.date < filters.dateFrom) return false;
    if (filters.dateTo && r.date > filters.dateTo) return false;
    if (filters.month && r.month !== filters.month) return false;
    if (filters.semester && r.semester !== filters.semester) return false;
    if (filters.subject && r.subjectCode !== filters.subject) return false;
    return true;
  });
}

function initAttendance() {
  const filterHost = document.getElementById("studentAttendanceFilters");
  const tableHost = document.getElementById("studentAttendanceTable");
  if (!filterHost || !tableHost) return;

  const table = createDataTable({
    container: tableHost,
    columns: [
      { key: "date", label: "Date" },
      { key: "period", label: "Time" },
      { key: "subject", label: "Subject" },
      { key: "teacher", label: "Teacher" },
      {
        key: "status",
        label: "Status",
        render: (row) => createStatusBadge(row.status)
      }
    ],
    rows: MOCK_STUDENT_DATA.attendanceRecords,
    pageSize: 8,
    searchPlaceholder: "Search subject or teacher...",
    emptyMessage: "No personal attendance records match the selected filters."
  });

  createFilterBar({
    container: filterHost,
    semesters: MOCK_STUDENT_DATA.semesters,
    subjects: MOCK_STUDENT_DATA.subjects,
    onChange: (values) => {
      table.updateRows(filterAttendanceRows(MOCK_STUDENT_DATA.attendanceRecords, values));
    }
  });
}

function initReports() {
  const filterHost = document.getElementById("studentReportFilters");
  const tableHost = document.getElementById("studentReportTable");
  const printBtn = document.getElementById("printReportBtn");
  const downloadBtn = document.getElementById("downloadReportBtn");
  if (!filterHost || !tableHost) return;

  const summaryTable = createDataTable({
    container: tableHost,
    columns: [
      { key: "subjectCode", label: "Code" },
      { key: "subject", label: "Subject" },
      { key: "conducted", label: "Conducted" },
      { key: "present", label: "Present" },
      { key: "absent", label: "Absent" },
      { key: "cancelled", label: "Cancelled (Excluded)" },
      {
        key: "percentage",
        label: "Attendance %",
        render: (row) => `${row.percentage}%`
      }
    ],
    rows: MOCK_STUDENT_DATA.subjectSummaries,
    pageSize: 10,
    searchPlaceholder: "Search subject...",
    emptyMessage: "No report summary available for the selected filters."
  });

  createFilterBar({
    container: filterHost,
    semesters: MOCK_STUDENT_DATA.semesters,
    subjects: MOCK_STUDENT_DATA.subjects,
    onChange: (values) => {
      const filtered = MOCK_STUDENT_DATA.subjectSummaries.filter((s) =>
        !values.subject || s.subjectCode === values.subject
      );
      summaryTable.updateRows(filtered);
    }
  });

  printBtn?.addEventListener("click", () => window.print());

  downloadBtn?.addEventListener("click", () => {
    const header = ["Code", "Subject", "Conducted", "Present", "Absent", "Cancelled", "Percentage"];
    const lines = MOCK_STUDENT_DATA.subjectSummaries.map((r) =>
      [r.subjectCode, `"${r.subject}"`, r.conducted, r.present, r.absent, r.cancelled, `${r.percentage}%`].join(",")
    );
    const csv = [header.join(","), ...lines].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "student-attendance-report.csv";
    a.click();
    URL.revokeObjectURL(url);
    showToast({ message: "Report CSV downloaded.", type: "success" });
  });
}

function initProfile() {
  const { profile } = MOCK_STUDENT_DATA;
  const form = document.getElementById("studentProfileForm");
  if (!form) return;

  const setVal = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.value = val || "";
  };

  setVal("profileId", profile.id);
  setVal("profileRoll", profile.rollNumber);
  setVal("profileName", profile.name);
  setVal("profileProgramme", `${profile.programme} (${profile.semester}, ${profile.batch})`);
  setVal("profileEmail", profile.email);
  setVal("profilePhone", profile.phone);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(form)) return;

    const submitBtn = form.querySelector('button[type="submit"]');
    setFormPending(submitBtn, true, "Updating...");

    try {
      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/student/profile", {
          method: "PUT",
          body: JSON.stringify({
            email: document.getElementById("profileEmail").value.trim(),
            phone: document.getElementById("profilePhone").value.trim()
          })
        });
      }
      showToast({
        title: "Profile Updated",
        message: MOCK_CONFIG.enabled
          ? "Preview updated in development mode (connect backend to persist)."
          : "Your contact details have been saved.",
        type: "success"
      });
    } catch (err) {
      showToast({ title: "Update Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(submitBtn, false);
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  const { role, page } = document.body.dataset;
  if (role !== "student") return;

  if (page === "dashboard") initDashboard();
  if (page === "timetable") initTimetable();
  if (page === "attendance") initAttendance();
  if (page === "reports") initReports();
  if (page === "profile") initProfile();
});
