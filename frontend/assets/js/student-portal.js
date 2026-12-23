/**
 * Student Portal Module
 * Powers dashboard, timetable, attendance history, reports, and profile pages
 * through the unified frontend data-service boundary.
 */

import {
  exportStudentReport,
  getStudentAttendance,
  getStudentDashboard,
  getStudentProfile,
  getStudentQr,
  getStudentReports,
  getStudentTimetable,
  updateStudentProfile
} from "./data-service.js";
import { handleApiError } from "./api.js";
import { createStatCard, createStatusBadge, createProgressRing } from "./components/cards.js";
import { createDataTable } from "./components/data-table.js";
import { createFilterBar } from "./components/filters.js";
import { renderEmptyState, renderErrorState, renderLoadingState, showToast } from "./components/feedback.js";
import { validateRequiredFields, setFormPending } from "./forms.js";

function createEl(tag, className, text = null) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== null) el.textContent = text;
  return el;
}

async function initDashboard() {
  const welcomeName = document.getElementById("studentWelcomeName");
  const welcomeMeta = document.getElementById("studentWelcomeMeta");
  const statsHost = document.getElementById("studentStatsRow");
  const ringHost = document.getElementById("studentAttendanceOverview");
  const todayHost = document.getElementById("studentTodayTimetable");
  const activityHost = document.getElementById("studentRecentActivity");

  const load = async () => {
    renderLoadingState(ringHost, 3);
    renderLoadingState(todayHost, 3);
    renderLoadingState(activityHost, 3);

    try {
      const data = await getStudentDashboard();
      const profile = data.profile || {};
      const summary = data.summary || {};
      const todayTimetable = data.todayTimetable || [];
      const recentActivity = data.recentActivity || [];

      if (welcomeName) welcomeName.textContent = `Welcome back, ${profile.name || "Student"}`;
      if (welcomeMeta) {
        welcomeMeta.textContent = `${profile.programme || ""} • ${profile.semester || ""} • Batch ${profile.batch || ""}`.replace(/^[ •]+|[ •]+$/g, "");
      }

      if (statsHost) {
        const cards = [
          { label: "Overall Attendance", value: `${summary.overallPercentage ?? 0}%`, icon: "bi-percent", accent: "primary" },
          { label: "Classes Attended", value: summary.attendedClasses ?? 0, icon: "bi-check2-circle", accent: "present" },
          { label: "Classes Absent", value: summary.absentClasses ?? 0, icon: "bi-x-circle", accent: "absent" },
          { label: "Enrolled Subjects", value: summary.enrolledSubjects ?? 0, icon: "bi-book", accent: "purple" }
        ];
        const frag = document.createDocumentFragment();
        cards.forEach((c) => {
          const col = createEl("div", "col-12 col-sm-6 col-xl-3");
          col.appendChild(createStatCard(c));
          frag.appendChild(col);
        });
        statsHost.replaceChildren(frag);
      }

      if (ringHost) {
        ringHost.replaceChildren(
          createProgressRing({
            percentage: summary.overallPercentage ?? 0,
            caption: "Overall",
            breakdown: [
              { key: "present", label: "Present", count: summary.attendedClasses ?? 0 },
              { key: "absent", label: "Absent", count: summary.absentClasses ?? 0 },
              { key: "not-marked", label: "Not Marked", count: summary.notMarkedClasses ?? 0 }
            ]
          })
        );
      }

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
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Dashboard" });
      renderErrorState(todayHost, err.message, load);
      renderEmptyState(ringHost, "Summary unavailable.", "bi-exclamation-circle");
      renderEmptyState(activityHost, "Activity unavailable.", "bi-exclamation-circle");
    }
  };

  await load();
}

async function initTimetable() {
  const pillsHost = document.getElementById("timetableDayPills");
  const listHost = document.getElementById("timetableDayList");
  const dayHeading = document.getElementById("timetableDayHeading");
  if (!pillsHost || !listHost) return;

  const load = async () => {
    renderLoadingState(listHost, 4);
    try {
      const data = await getStudentTimetable();
      const weeklyTimetable = data.weeklyTimetable || {};
      const weekdayOrder = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
      const days = Object.keys(weeklyTimetable).sort((a, b) => {
        const ia = weekdayOrder.indexOf(a);
        const ib = weekdayOrder.indexOf(b);
        return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
      });
      if (!days.length) {
        renderEmptyState(listHost, "No timetable configured.", "bi-calendar-x");
        return;
      }

      let selectedDay = days[0];

      const renderDay = () => {
        if (dayHeading) dayHeading.textContent = `${selectedDay} Schedule`;
        pillsHost.querySelectorAll("button").forEach((btn) => {
          const active = btn.dataset.day === selectedDay;
          btn.className = `btn sc-touch-target ${active ? "btn-primary" : "btn-outline-secondary"}`;
          btn.setAttribute("aria-pressed", String(active));
        });

        const periods = weeklyTimetable[selectedDay] || [];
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

      const pillFrag = document.createDocumentFragment();
      days.forEach((day) => {
        const btn = createEl("button", "btn btn-outline-secondary sc-touch-target", day);
        btn.type = "button";
        btn.dataset.day = day;
        btn.addEventListener("click", () => {
          selectedDay = day;
          renderDay();
        });
        pillFrag.appendChild(btn);
      });
      pillsHost.replaceChildren(pillFrag);
      renderDay();
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Timetable" });
      renderErrorState(listHost, err.message, load);
    }
  };

  await load();
}

async function initAttendance() {
  const filterHost = document.getElementById("studentAttendanceFilters");
  const tableHost = document.getElementById("studentAttendanceTable");
  if (!filterHost || !tableHost) return;

  let table = null;

  const load = async (filters = {}) => {
    if (!table) renderLoadingState(tableHost, 4);
    try {
      const data = await getStudentAttendance(filters);
      const records = data.records || [];
      if (!table) {
        table = createDataTable({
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
          rows: records,
          pageSize: 8,
          searchPlaceholder: "Search subject or teacher...",
          emptyMessage: "No personal attendance records match the selected filters."
        });

        createFilterBar({
          container: filterHost,
          semesters: data.semesters || [],
          subjects: data.subjects || [],
          onChange: (values) => load(values)
        });
      } else {
        table.updateRows(records);
      }
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Attendance" });
      renderErrorState(tableHost, err.message, () => load(filters));
      table = null;
    }
  };

  await load();
}

async function initReports() {
  const filterHost = document.getElementById("studentReportFilters");
  const tableHost = document.getElementById("studentReportTable");
  const printBtn = document.getElementById("printReportBtn");
  const downloadBtn = document.getElementById("downloadReportBtn");
  if (!filterHost || !tableHost) return;

  let summaryTable = null;
  let activeFilters = {};
  let currentRows = [];

  const load = async (filters = {}) => {
    activeFilters = filters;
    if (!summaryTable) renderLoadingState(tableHost, 4);
    try {
      const data = await getStudentReports(filters);
      currentRows = data.subjectSummaries || [];

      if (!summaryTable) {
        summaryTable = createDataTable({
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
          rows: currentRows,
          pageSize: 10,
          searchPlaceholder: "Search subject...",
          emptyMessage: "No report summary available for the selected filters."
        });

        createFilterBar({
          container: filterHost,
          semesters: data.semesters || [],
          subjects: data.subjects || [],
          onChange: (values) => load(values)
        });
      } else {
        summaryTable.updateRows(currentRows);
      }
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Reports" });
      renderErrorState(tableHost, err.message, () => load(filters));
      summaryTable = null;
    }
  };

  printBtn?.addEventListener("click", () => window.print());

  downloadBtn?.addEventListener("click", async () => {
    setFormPending(downloadBtn, true, "Exporting...");
    try {
      await exportStudentReport(activeFilters, currentRows);
      showToast({ message: "Report CSV downloaded.", type: "success" });
    } catch (err) {
      handleApiError(err, { title: "Export Failed" });
    } finally {
      setFormPending(downloadBtn, false);
    }
  });

  await load();
}

function setTextById(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val || "";
}

function getCachedStudentQr() {
  try {
    const raw = localStorage.getItem("sc_student_qr_v1");
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function renderStudentQrElements(qr, profile = {}) {
  const qrImg = document.getElementById("studentQrImage");
  const qrStatusBadge = document.getElementById("studentQrStatusBadge");
  const qrMessage = document.getElementById("studentQrMessage");
  const qrDownloadBtn = document.getElementById("downloadStudentQrBtn");
  const qrPrintBtn = document.getElementById("printStudentQrBtn");
  if (!qrImg || !qrStatusBadge || !qrMessage) return;

  const idLabel = profile.institutionalId || profile.rollNumber || profile.id || "—";
  if (profile.name) {
    setTextById("studentQrName", profile.name);
  }
  if (profile.id || idLabel !== "—") {
    setTextById("studentQrIdentity", `Student ID: ${profile.id || "—"} • Roll No: ${idLabel}`);
  }
  if (qr?.status === "active" && qr?.qrCode) {
    qrImg.src = qr.qrCode;
    qrImg.classList.remove("d-none");
    qrStatusBadge.className = "badge text-bg-success";
    qrStatusBadge.textContent = "Active";
    setTextById("studentQrIssuedAt", qr.issuedAt ? `Issued: ${new Date(qr.issuedAt).toLocaleString()}` : "");
    qrMessage.classList.add("d-none");
    if (qrDownloadBtn) {
      qrDownloadBtn.href = qr.qrCode;
      qrDownloadBtn.download = `qr-${String(idLabel).replace(/[^a-zA-Z0-9_-]/g, "_")}.png`;
      qrDownloadBtn.classList.remove("d-none");
    }
    if (qrPrintBtn) {
      qrPrintBtn.classList.remove("d-none");
      if (!qrPrintBtn.dataset.bound) {
        qrPrintBtn.dataset.bound = "1";
        qrPrintBtn.addEventListener("click", () => window.print());
      }
    }
  } else {
    qrImg.classList.add("d-none");
    qrDownloadBtn?.classList.add("d-none");
    qrPrintBtn?.classList.add("d-none");
    const isRevoked = qr?.status === "revoked";
    qrStatusBadge.className = `badge ${isRevoked ? "text-bg-danger" : "text-bg-secondary"}`;
    qrStatusBadge.textContent = isRevoked ? "Revoked" : "Not Issued";
    qrMessage.className = `alert ${isRevoked ? "alert-warning" : "alert-info"} mb-3`;
    qrMessage.textContent = isRevoked
      ? "Your QR credential has been revoked by an administrator."
      : "No active QR credential issued yet. Please contact an administrator.";
    qrMessage.classList.remove("d-none");
  }
}

function syncStudentQrFromResponse(qrRes, loadedProfile, cachedQr) {
  const qrImg = document.getElementById("studentQrImage");
  const qrStatusBadge = document.getElementById("studentQrStatusBadge");
  const qrMessage = document.getElementById("studentQrMessage");
  const qrDownloadBtn = document.getElementById("downloadStudentQrBtn");
  const qrPrintBtn = document.getElementById("printStudentQrBtn");
  if (!qrImg || !qrStatusBadge || !qrMessage) return;

  if (qrRes.status === "fulfilled") {
    const qr = qrRes.value || {};
    const cacheMatches = cachedQr
      && String(cachedQr.profile?.id || "") === String(loadedProfile.id || "")
      && cachedQr.qr?.status === qr.status
      && cachedQr.qr?.issuedAt === qr.issuedAt;
    if (!cacheMatches) {
      renderStudentQrElements(qr, loadedProfile);
    }
    try {
      if (qr.status === "active" && qr.qrCode) {
        localStorage.setItem("sc_student_qr_v1", JSON.stringify({ profile: loadedProfile, qr }));
      } else {
        localStorage.removeItem("sc_student_qr_v1");
      }
    } catch {
      // Ignore storage quota errors
    }
  } else if (!(cachedQr?.qr?.status === "active" && cachedQr?.qr?.qrCode)) {
    qrImg.classList.add("d-none");
    qrDownloadBtn?.classList.add("d-none");
    qrPrintBtn?.classList.add("d-none");
    qrStatusBadge.className = "badge text-bg-danger";
    qrStatusBadge.textContent = "Unavailable";
    qrMessage.className = "alert alert-danger mb-3";
    qrMessage.textContent = qrRes.reason?.message || "Unable to load your QR code.";
    qrMessage.classList.remove("d-none");
  }
}

async function initQrPage() {
  const cachedQr = getCachedStudentQr();
  if (cachedQr?.qr?.status === "active" && cachedQr?.qr?.qrCode) {
    renderStudentQrElements(cachedQr.qr, cachedQr.profile || {});
  }
  const [profileRes, qrRes] = await Promise.allSettled([getStudentProfile(), getStudentQr()]);
  const loadedProfile = profileRes.status === "fulfilled" ? (profileRes.value?.profile || {}) : {};
  syncStudentQrFromResponse(qrRes, loadedProfile, cachedQr);
}

async function initProfile() {
  const form = document.getElementById("studentProfileForm");
  if (!form) return;

  const setVal = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.value = val || "";
  };

  const cachedQr = getCachedStudentQr();
  if (cachedQr?.qr?.status === "active" && cachedQr?.qr?.qrCode) {
    renderStudentQrElements(cachedQr.qr, cachedQr.profile || {});
  }

  const [profileRes, qrRes] = await Promise.allSettled([getStudentProfile(), getStudentQr()]);

  let loadedProfile = {};
  if (profileRes.status === "fulfilled") {
    loadedProfile = profileRes.value?.profile || {};
    setVal("profileId", loadedProfile.id);
    setVal("profileRoll", loadedProfile.rollNumber);
    setVal("profileName", loadedProfile.name);
    setVal("profileProgramme", `${loadedProfile.programme || ""} (${loadedProfile.semester || ""}, ${loadedProfile.batch || ""})`);
    setVal("profileEmail", loadedProfile.email);
    setVal("profilePhone", loadedProfile.phone);
  } else {
    handleApiError(profileRes.reason, { title: "Unable to Load Profile" });
  }

  syncStudentQrFromResponse(qrRes, loadedProfile, cachedQr);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(form)) return;

    const submitBtn = form.querySelector('button[type="submit"]');
    setFormPending(submitBtn, true, "Updating...");

    try {
      const res = await updateStudentProfile({
        phone: document.getElementById("profilePhone").value.trim()
      });
      showToast({
        title: "Profile Updated",
        message: res?.devPreview
          ? "Preview updated in development mode (connect backend to persist)."
          : "Your contact details have been saved.",
        type: "success"
      });
    } catch (err) {
      handleApiError(err, {
        form,
        fieldMap: { email: "profileEmail", phone: "profilePhone" },
        title: "Update Failed"
      });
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
  if (page === "qr") initQrPage();
  if (page === "reports") initReports();
  if (page === "profile") initProfile();
});
