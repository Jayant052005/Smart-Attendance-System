/**
 * Teacher Portal Module
 * Powers dashboard, assigned timetable, QR/manual attendance capture,
 * not-conducted workflow, permitted corrections, roster, reports, and profile
 * through the unified frontend data-service boundary.
 */

import {
  exportTeacherReport,
  getTeacherClassRosters,
  getTeacherClassStudents,
  getTeacherDashboard,
  getTeacherProfile,
  getTeacherReports,
  getTeacherSessionsData,
  getTeacherStudentDetail,
  getTeacherTimetable,
  markSessionNotConducted,
  startTeacherSession,
  submitAttendanceCorrection,
  submitTeacherAttendance,
  submitTeacherQrScan,
  updateTeacherProfile
} from "./data-service.js";
import { handleApiError } from "./api.js";
import { createStatCard, createStatusBadge, createProgressRing } from "./components/cards.js";
import { createDataTable } from "./components/data-table.js";
import { createFilterBar } from "./components/filters.js";
import { renderEmptyState, renderErrorState, renderLoadingState, showConfirmModal, showToast } from "./components/feedback.js";
import { validateRequiredFields, validateFieldFormats, clearFieldErrors, setFormPending } from "./forms.js";

const SESSION_BADGE_MAP = {
  submitted: { label: "Submitted", className: "sc-badge-present", icon: "bi-check-circle-fill" },
  "in-progress": { label: "Draft In Progress", className: "sc-badge-not-marked", icon: "bi-pencil" },
  pending: { label: "Pending", className: "sc-badge-not-marked", icon: "bi-clock" },
  "not-conducted": { label: "Not Conducted", className: "sc-badge-cancelled", icon: "bi-slash-circle" },
  scheduled: { label: "Scheduled", className: "sc-badge-not-marked", icon: "bi-calendar-event" }
};

function createEl(tag, className = "", text = null) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== null) el.textContent = text;
  return el;
}

function createSessionBadge(state) {
  const meta = SESSION_BADGE_MAP[state] || SESSION_BADGE_MAP.pending;
  const badge = createEl("span", `sc-badge ${meta.className}`);
  const icon = createEl("i", `bi ${meta.icon}`);
  icon.setAttribute("aria-hidden", "true");
  badge.append(icon, document.createTextNode(meta.label));
  return badge;
}

function computeRosterCounts(roster, sessionState) {
  if (sessionState === "not-conducted") {
    return { total: roster.length, present: 0, absent: 0, notMarked: 0, percentage: null };
  }
  let present = 0;
  let absent = 0;
  let notMarked = 0;
  roster.forEach((student) => {
    if (student.status === "present") present += 1;
    else if (student.status === "absent") absent += 1;
    else notMarked += 1;
  });
  const marked = present + absent;
  const percentage = marked > 0 && roster.length > 0 ? Math.round((present / roster.length) * 100) : null;
  return { total: roster.length, present, absent, notMarked, percentage };
}

function getSessionRosterCopy(rostersMap, session) {
  const base =
    rostersMap?.[session.id]
    || rostersMap?.[String(session.id)]
    || rostersMap?.[session.classId]
    || rostersMap?.[String(session.classId)]
    || [];
  return base.map((student) => {
    const batch = student.batch || student.className || session.className || "";
    if (session.sessionState === "pending" || !student.status || student.status === "active") {
      return { ...student, batch, status: "not-marked" };
    }
    return { ...student, batch };
  });
}

/* ==========================================================================
   Teacher Dashboard
   ========================================================================== */

async function initDashboard() {
  const welcomeName = document.getElementById("teacherWelcomeName");
  const welcomeMeta = document.getElementById("teacherWelcomeMeta");
  const sessionSelect = document.getElementById("teacherSessionSelect");
  const classMeta = document.getElementById("teacherClassMeta");
  const sessionBadgeWrap = document.getElementById("teacherSessionBadge");
  const statsHost = document.getElementById("teacherStatsRow");
  const ringHost = document.getElementById("teacherAttendanceOverview");
  const rosterHost = document.getElementById("teacherDashboardRoster");
  const activityHost = document.getElementById("teacherRecentActivity");
  const scanLink = document.getElementById("teacherScanQrLink");
  const manualLink = document.getElementById("teacherManualLink");
  const openClassRosterLink = document.getElementById("teacherOpenClassRosterLink");

  const load = async () => {
    renderLoadingState(ringHost, 3);
    renderLoadingState(rosterHost, 4);
    renderLoadingState(activityHost, 3);

    try {
      const data = await getTeacherDashboard();
      const profile = data.profile || {};
      const assignedSessions = data.assignedSessions || [];
      const assignedClasses = data.assignedClasses || [];
      const holidayToday = data.holidayToday || null;
      const recentActivity = data.recentActivity || [];
      const rostersMap = data.rosters || {};

      if (welcomeName) welcomeName.textContent = `Welcome back, ${profile.name || "Teacher"}`;
      if (welcomeMeta) welcomeMeta.textContent = `${profile.designation || ""} • ${profile.department || ""}`.replace(/^[ •]+|[ •]+$/g, "");

      if (sessionSelect) {
        const opts = assignedSessions.map((s) => {
          const clsLabel = s.className || s.classId;
          const dateLabel = s.date ? `${s.date} • ` : "";
          const opt = createEl("option", "", `${dateLabel}${s.period} • ${s.subjectCode} (${clsLabel})`);
          opt.value = s.id;
          return opt;
        });
        sessionSelect.replaceChildren(...opts);
      }

      let rosterTable = null;

      const renderSession = async (sessionId) => {
        const session = assignedSessions.find((s) => String(s.id) === String(sessionId)) || assignedSessions[0];
        if (!session) {
          renderEmptyState(
            ringHost,
            holidayToday
              ? `Today (${holidayToday.date}) is marked as a holiday: ${holidayToday.name}. Remove it in Admin → Holidays to run today's classes.`
              : "No assigned sessions found for today.",
            "bi-calendar-x"
          );
          if (assignedClasses.length && rosterHost) {
            const firstCls = assignedClasses[0];
            if (classMeta) {
              classMeta.textContent = `${firstCls.name || firstCls.batch} • ${firstCls.programme || ""}${firstCls.department ? ` / ${firstCls.department}` : ""} (${firstCls.studentCount ?? 0} students)`;
            }
            if (openClassRosterLink) openClassRosterLink.href = `students.html?class=${encodeURIComponent(firstCls.id)}`;
            try {
              const clsStudents = await getTeacherClassStudents(firstCls.id);
              const rows = (clsStudents.students || clsStudents.items || []).map((r) => ({
                ...r,
                batch: r.batch || r.className || firstCls.name || "",
                displayStatus: ["present", "absent", "late", "not-marked", "not-conducted"].includes(String(r.status || "").toLowerCase())
                  ? r.status
                  : "not-marked"
              }));
              rosterTable = createDataTable({
                container: rosterHost,
                columns: [
                  { key: "rollNumber", label: "Roll No" },
                  { key: "name", label: "Student Name" },
                  { key: "batch", label: "Batch" },
                  { key: "displayStatus", label: "Session Status", render: (row) => createStatusBadge(row.displayStatus) }
                ],
                rows,
                pageSize: 6,
                searchPlaceholder: "Search roll number or student...",
                emptyMessage: "No students enrolled in this class."
              });
            } catch {
              renderEmptyState(rosterHost, "No class roster available.", "bi-people");
            }
          } else {
            renderEmptyState(rosterHost, "No class roster available.", "bi-people");
          }
          return;
        }

        const roster = getSessionRosterCopy(rostersMap, session);
        const counts = computeRosterCounts(roster, session.sessionState);

        if (classMeta) {
          classMeta.textContent = `${session.subjectCode} — ${session.subject} • ${session.className} • ${session.time} • ${session.room}`;
        }
        if (sessionBadgeWrap) {
          sessionBadgeWrap.replaceChildren(createSessionBadge(session.sessionState));
        }
        if (scanLink) scanLink.href = `take-attendance.html?session=${encodeURIComponent(session.id)}&mode=qr`;
        if (manualLink) manualLink.href = `take-attendance.html?session=${encodeURIComponent(session.id)}&mode=manual`;
        if (openClassRosterLink) openClassRosterLink.href = `students.html?class=${encodeURIComponent(session.classId)}`;

        if (statsHost) {
          const cards = [
            { label: "Total Students", value: counts.total, icon: "bi-people", accent: "primary" },
            { label: "Present", value: counts.present, icon: "bi-check2-circle", accent: "present" },
            { label: "Absent", value: counts.absent, icon: "bi-x-circle", accent: "absent" },
            {
              label: "Attendance %",
              value: counts.percentage !== null ? `${counts.percentage}%` : "N/A",
              icon: "bi-percent",
              accent: "purple",
              subtitle: session.sessionState === "not-conducted" ? "Excluded (Not Conducted)" : ""
            }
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
          if (session.sessionState === "not-conducted") {
            renderEmptyState(
              ringHost,
              `Session marked Not Conducted (${session.notConductedReason || "Excluded from absence count"}).`,
              "bi-slash-circle"
            );
          } else {
            ringHost.replaceChildren(
              createProgressRing({
                percentage: counts.percentage ?? 0,
                caption: session.period,
                breakdown: [
                  { key: "present", label: "Present", count: counts.present },
                  { key: "absent", label: "Absent", count: counts.absent },
                  { key: "not-marked", label: "Not Marked", count: counts.notMarked }
                ]
              })
            );
          }
        }

        if (rosterHost) {
          const rows = roster.map((r) => ({
            ...r,
            displayStatus: session.sessionState === "not-conducted" ? "not-conducted" : r.status
          }));
          if (!rosterTable) {
            rosterTable = createDataTable({
              container: rosterHost,
              columns: [
                { key: "rollNumber", label: "Roll No" },
                { key: "name", label: "Student Name" },
                { key: "batch", label: "Batch" },
                {
                  key: "displayStatus",
                  label: "Session Status",
                  render: (row) => createStatusBadge(row.displayStatus)
                }
              ],
              rows,
              pageSize: 6,
              searchPlaceholder: "Search roll number or student...",
              emptyMessage: "No students enrolled in this class."
            });
          } else {
            rosterTable.updateRows(rows);
          }
        }
      };

      sessionSelect?.addEventListener("change", (e) => renderSession(e.target.value));
      renderSession(assignedSessions[0]?.id);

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
      handleApiError(err, { title: "Unable to Load Teacher Dashboard" });
      renderErrorState(rosterHost, err.message, load);
      renderEmptyState(ringHost, "Overview unavailable.", "bi-exclamation-circle");
      renderEmptyState(activityHost, "Activity unavailable.", "bi-exclamation-circle");
    }
  };

  await load();
}

/* ==========================================================================
   Teacher Assigned Timetable
   ========================================================================== */

async function initTimetable() {
  const pillsHost = document.getElementById("teacherTimetableDayPills");
  const listHost = document.getElementById("teacherTimetableDayList");
  const dayHeading = document.getElementById("teacherTimetableDayHeading");
  if (!pillsHost || !listHost) return;

  const load = async () => {
    renderLoadingState(listHost, 4);
    try {
      const data = await getTeacherTimetable();
      const weeklyTimetable = data.weeklyTimetable || {};
      const weekdayOrder = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
      const days = Object.keys(weeklyTimetable).sort((a, b) => {
        const ia = weekdayOrder.indexOf(a);
        const ib = weekdayOrder.indexOf(b);
        return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
      });
      if (!days.length) {
        renderEmptyState(listHost, "No assigned timetable available.", "bi-calendar-x");
        return;
      }

      let selectedDay = days[0];

      const renderDay = () => {
        if (dayHeading) dayHeading.textContent = `${selectedDay} Assigned Periods`;
        pillsHost.querySelectorAll("button").forEach((btn) => {
          const active = btn.dataset.day === selectedDay;
          btn.className = `btn sc-touch-target ${active ? "btn-primary" : "btn-outline-secondary"}`;
          btn.setAttribute("aria-pressed", String(active));
        });

        const periods = weeklyTimetable[selectedDay] || [];
        if (!periods.length) {
          const msg = selectedDay === "Saturday" || selectedDay === "Sunday"
            ? `No classes scheduled on ${selectedDay} (default non-teaching day).`
            : `No assigned periods for ${selectedDay}.`;
          renderEmptyState(listHost, msg, "bi-calendar-x");
          return;
        }

        const frag = document.createDocumentFragment();
        periods.forEach((p) => {
          const row = createEl("div", "sc-list-item");
          const left = createEl("div");
          const subjName = p.subject || p.subjectName || "";
          const timeStr = p.time || (p.startsAt && p.endsAt ? `${p.startsAt} - ${p.endsAt}` : "");
          const roomStr = p.room || "Room TBD";
          left.append(
            createEl("div", "fw-semibold", `${p.subjectCode || ""}${subjName ? ` — ${subjName}` : ""}`),
            createEl("div", "sc-label-muted", [timeStr, p.className, roomStr].filter(Boolean).join(" • "))
          );

          const right = createEl("div", "d-flex flex-wrap align-items-center gap-2");
          right.appendChild(createSessionBadge(p.status));

          if (p.sessionId) {
            const action = createEl("a", "btn btn-sm btn-outline-primary sc-touch-target d-inline-flex align-items-center", "Take Attendance");
            action.href = `take-attendance.html?session=${encodeURIComponent(p.sessionId)}`;
            right.appendChild(action);
          }

          row.append(left, right);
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

/* ==========================================================================
   Take Attendance (QR Scanner + Manual + Not Conducted + Permitted Correction)
   ========================================================================== */

async function initTakeAttendance() {
  const params = new URLSearchParams(window.location.search);
  const requestedSessionId = params.get("session");
  const requestedMode = params.get("mode");

  const sessionSelect = document.getElementById("attendanceSessionSelect");
  const sessionTitle = document.getElementById("sessionTitle");
  const sessionDetailsMeta = document.getElementById("sessionDetailsMeta");
  const sessionStateBadgeWrap = document.getElementById("sessionStateBadgeWrap");
  const submissionBanner = document.getElementById("submissionResultBanner");
  const liveDraftCounts = document.getElementById("liveDraftCounts");
  const markRemainingAbsentBtn = document.getElementById("markRemainingAbsentBtn");
  const submitAttendanceBtn = document.getElementById("submitAttendanceBtn");

  const cameraStatusAlert = document.getElementById("cameraStatusAlert");
  const qrVideo = document.getElementById("qrVideo");
  const qrReticle = document.getElementById("qrReticle");
  const qrOverlay = document.getElementById("qrOverlay");
  const qrOverlayTitle = document.getElementById("qrOverlayTitle");
  const qrOverlayMessage = document.getElementById("qrOverlayMessage");
  const startCameraBtn = document.getElementById("startCameraBtn");
  const captureScanBtn = document.getElementById("captureScanBtn");
  const stopCameraBtn = document.getElementById("stopCameraBtn");
  const qrScanFeedback = document.getElementById("qrScanFeedback");
  const qrTokenForm = document.getElementById("qrTokenForm");
  const qrSampleTokenGroup = document.getElementById("qrSampleTokenGroup");
  const qrSampleTokenSelect = document.getElementById("qrSampleTokenSelect");
  const qrTokenInput = document.getElementById("qrTokenInput");
  const qrStatusFilterGroup = document.getElementById("qrStatusFilterGroup");
  const qrRosterList = document.getElementById("qrRosterList");

  const manualRosterHost = document.getElementById("manualRosterTable");
  const notConductedForm = document.getElementById("notConductedForm");
  const notConductedReason = document.getElementById("notConductedReason");
  const notConductedSubmitBtn = document.getElementById("notConductedSubmitBtn");
  const correctionForm = document.getElementById("correctionForm");
  const correctionStudentSelect = document.getElementById("correctionStudentSelect");
  const correctionNewStatus = document.getElementById("correctionNewStatus");
  const correctionReason = document.getElementById("correctionReason");
  const correctionSubmitBtn = document.getElementById("correctionSubmitBtn");
  const correctionHistoryList = document.getElementById("correctionHistoryList");

  let sessionsData;
  try {
    renderLoadingState(manualRosterHost, 4);
    sessionsData = await getTeacherSessionsData();
  } catch (err) {
    handleApiError(err, { title: "Unable to Load Sessions" });
    renderErrorState(manualRosterHost, err.message, () => window.location.reload());
    return;
  }

  const teacherProfile = sessionsData.profile || {};
  const holidayToday = sessionsData.holidayToday || null;
  const sessions = (sessionsData.assignedSessions || []).map((s) => ({ ...s }));
  const rostersMap = sessionsData.rosters || {};
  const sessionRosters = new Map();
  sessions.forEach((s) => sessionRosters.set(String(s.id), getSessionRosterCopy(rostersMap, s)));

  if (holidayToday && submissionBanner) {
    submissionBanner.className = "alert alert-warning mt-3 mb-0";
    submissionBanner.textContent = `Today (${holidayToday.date}) is marked as a holiday: ${holidayToday.name}. Today's scheduled periods are skipped unless the holiday is removed in Admin → Holidays.`;
    submissionBanner.classList.remove("d-none");
  }

  if (!sessions.length) {
    renderEmptyState(manualRosterHost, "No assigned sessions available for attendance.", "bi-calendar-x");
    return;
  }

  let currentSessionId = sessions.some((s) => String(s.id) === String(requestedSessionId))
    ? String(requestedSessionId)
    : String(sessions[0].id);
  let manualTable = null;
  let activeStream = null;
  let scanFrameId = null;
  let lastScanCooldown = { token: "", at: 0 };
  const corrections = [...(sessionsData.corrections || [])];

  if (sessionSelect) {
    const opts = sessions.map((s) => {
      const clsLabel = s.className || s.classId;
      const dateLabel = s.date ? `${s.date} • ` : "";
      const opt = createEl("option", "", `${dateLabel}${s.period} • ${s.subjectCode} (${clsLabel})`);
      opt.value = s.id;
      return opt;
    });
    sessionSelect.replaceChildren(...opts);
    sessionSelect.value = currentSessionId;
  }

  if (requestedMode === "manual") {
    const manualTabEl = document.getElementById("tab-manual");
    if (manualTabEl && window.bootstrap?.Tab) {
      window.bootstrap.Tab.getOrCreateInstance(manualTabEl).show();
    }
  }

  const getCurrentSession = () => sessions.find((s) => String(s.id) === String(currentSessionId));
  const getCurrentRoster = () => sessionRosters.get(String(currentSessionId)) || [];

  const stopCamera = (resetOverlay = true) => {
    if (scanFrameId) {
      cancelAnimationFrame(scanFrameId);
      scanFrameId = null;
    }
    if (activeStream) {
      activeStream.getTracks().forEach((track) => track.stop());
      activeStream = null;
    }
    if (qrVideo) {
      qrVideo.srcObject = null;
      qrVideo.classList.add("d-none");
    }
    qrReticle?.classList.add("d-none");
    qrOverlay?.classList.remove("d-none");
    startCameraBtn?.classList.remove("d-none");
    captureScanBtn?.classList.add("d-none");
    stopCameraBtn?.classList.add("d-none");

    if (resetOverlay) {
      if (qrOverlayTitle) qrOverlayTitle.textContent = "Camera Idle";
      if (qrOverlayMessage) {
        qrOverlayMessage.textContent = "Press \"Start Camera Scan\" to request camera access and scan student QR badges.";
      }
      if (cameraStatusAlert) {
        cameraStatusAlert.className = "alert alert-info mb-3";
        cameraStatusAlert.textContent = "Camera permission is requested only when you start scanning. Requires HTTPS (or localhost) in supported browsers.";
      }
    }
  };

  const showScanFeedback = (message, alertVariant) => {
    if (!qrScanFeedback) return;
    qrScanFeedback.className = `alert alert-${alertVariant} mb-3`;
    qrScanFeedback.textContent = message;
  };

  let currentQrStatusFilter = "all";

  const renderQrRosterStatus = () => {
    const session = getCurrentSession();
    const roster = getCurrentRoster();
    if (!session || !qrRosterList) return;

    const counts = computeRosterCounts(roster, session.sessionState);
    if (qrStatusFilterGroup) {
      const labelMap = {
        all: `All (${counts.total})`,
        present: `Present (${counts.present})`,
        absent: `Absent (${counts.absent})`,
        "not-marked": `Not Marked (${counts.notMarked})`
      };
      const variantMap = {
        all: "primary",
        present: "success",
        absent: "danger",
        "not-marked": "secondary"
      };
      qrStatusFilterGroup.querySelectorAll("button[data-qr-filter]").forEach((btn) => {
        const key = btn.dataset.qrFilter || "all";
        const active = key === currentQrStatusFilter;
        const v = variantMap[key] || "secondary";
        btn.textContent = labelMap[key] || key;
        btn.className = `btn btn-sm sc-touch-target btn-${active ? v : `outline-${v}`}`;
        btn.setAttribute("aria-pressed", String(active));
      });
    }

    const filtered = roster.filter((s) => {
      if (currentQrStatusFilter === "all") return true;
      if (currentQrStatusFilter === "present") return s.status === "present" || s.status === "late";
      if (currentQrStatusFilter === "absent") return s.status === "absent";
      if (currentQrStatusFilter === "not-marked") return s.status === "not-marked";
      return true;
    });

    if (!filtered.length) {
      const msgMap = {
        all: "No students in this session roster.",
        present: "No students marked Present yet.",
        absent: "No students marked Absent.",
        "not-marked": "All students have been marked."
      };
      renderEmptyState(qrRosterList, msgMap[currentQrStatusFilter] || "No matching students.", "bi-people");
      return;
    }

    const frag = document.createDocumentFragment();
    filtered.forEach((student) => {
      const row = createEl("div", "sc-list-item");
      const left = createEl("div");
      left.append(
        createEl("div", "fw-semibold", `${student.rollNumber} — ${student.name}`),
        createEl("div", "sc-label-muted", `Student ID: ${student.institutionalId || student.id}`)
      );
      row.append(left, createStatusBadge(student.status));
      frag.appendChild(row);
    });
    qrRosterList.replaceChildren(frag);
  };

  qrStatusFilterGroup?.querySelectorAll("button[data-qr-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentQrStatusFilter = btn.dataset.qrFilter || "all";
      renderQrRosterStatus();
    });
  });

  const renderLiveCounts = () => {
    const session = getCurrentSession();
    const roster = getCurrentRoster();
    if (!session || !liveDraftCounts) return;

    const counts = computeRosterCounts(roster, session.sessionState);
    const pills = [
      { key: "all", label: "Total", value: counts.total, badgeClass: "" },
      { key: "present", label: "Present", value: counts.present, badgeClass: "sc-badge-present" },
      { key: "absent", label: "Absent", value: counts.absent, badgeClass: "sc-badge-absent" },
      { key: "not-marked", label: "Not Marked", value: counts.notMarked, badgeClass: "sc-badge-not-marked" }
    ];

    const frag = document.createDocumentFragment();
    pills.forEach((p) => {
      const btn = createEl("button", `sc-count-pill border-0 ${p.badgeClass}`.trim(), `${p.label}: ${p.value}`);
      btn.type = "button";
      btn.addEventListener("click", () => {
        currentQrStatusFilter = p.key;
        renderQrRosterStatus();
        const qrTabEl = document.getElementById("tab-qr");
        if (qrTabEl && window.bootstrap?.Tab) {
          window.bootstrap.Tab.getOrCreateInstance(qrTabEl).show();
        }
        qrStatusFilterGroup?.scrollIntoView({ behavior: "smooth", block: "nearest" });
      });
      frag.appendChild(btn);
    });
    liveDraftCounts.replaceChildren(frag);
    renderQrRosterStatus();

    const lockCapture = session.sessionState === "not-conducted" || session.sessionState === "submitted";
    if (submitAttendanceBtn) submitAttendanceBtn.disabled = lockCapture;
    if (markRemainingAbsentBtn) markRemainingAbsentBtn.disabled = lockCapture || counts.notMarked === 0;
  };

  const syncSessionActionLocks = () => {
    const session = getCurrentSession();
    const isNotConducted = session?.sessionState === "not-conducted";
    const lockCapture = isNotConducted || session?.sessionState === "submitted";
    const qrSubmitBtn = qrTokenForm?.querySelector('button[type="submit"]');

    [
      startCameraBtn,
      qrSampleTokenSelect,
      qrTokenInput,
      qrSubmitBtn,
      notConductedReason,
      notConductedSubmitBtn
    ].forEach((el) => {
      if (el) el.disabled = lockCapture;
    });

    [
      correctionStudentSelect,
      correctionNewStatus,
      correctionReason,
      correctionSubmitBtn
    ].forEach((el) => {
      if (el) el.disabled = isNotConducted;
    });
  };

  const renderSessionHeader = () => {
    const session = getCurrentSession();
    if (!session) return;

    if (sessionTitle) sessionTitle.textContent = `${session.subjectCode} — ${session.subject}`;
    if (sessionDetailsMeta) {
      sessionDetailsMeta.textContent = `${session.className} • ${session.period} (${session.time}) • ${session.room} • Date: ${session.date}`;
    }

    if (sessionStateBadgeWrap) {
      const stateText = session.sessionState === "submitted"
        ? "Confirmed"
        : session.sessionState === "not-conducted"
          ? "Not Conducted"
          : "Draft (Unsaved)";
      const note = createEl("span", "sc-label-muted", stateText);
      const nodes = [note, createSessionBadge(session.sessionState)];
      if (session.status === "scheduled" || session.sessionState === "pending") {
        const startBtn = createEl("button", "btn btn-sm btn-outline-primary sc-touch-target", "Start Session");
        startBtn.type = "button";
        startBtn.addEventListener("click", async () => {
          setFormPending(startBtn, true, "Starting...");
          try {
            await startTeacherSession(session.id);
            session.status = "active";
            session.sessionState = "in-progress";
            renderSessionHeader();
            showToast({ title: "Session Started", message: "You can now mark attendance.", type: "success" });
          } catch (err) {
            handleApiError(err, { title: "Unable to Start Session" });
          } finally {
            setFormPending(startBtn, false);
          }
        });
        nodes.push(startBtn);
      }
      sessionStateBadgeWrap.replaceChildren(...nodes);
    }

    if (submissionBanner) {
      if (session.sessionState === "not-conducted") {
        submissionBanner.className = "alert alert-warning mt-3 mb-0";
        submissionBanner.textContent = `This session is marked Not Conducted (${session.notConductedReason}). It is excluded from student absence records.`;
      } else if (session.sessionState === "submitted") {
        submissionBanner.className = "alert alert-success mt-3 mb-0";
        submissionBanner.textContent = session.submittedAt
          ? `Session attendance confirmed — ${session.submittedAt}. Use the Corrections tab for any permitted edits.`
          : "Session attendance confirmed. Use the Corrections tab for any permitted edits.";
      } else {
        submissionBanner.className = "alert mt-3 mb-0 d-none";
        submissionBanner.textContent = "";
      }
    }
  };

  const populateTokenAndCorrectionSelectors = () => {
    const roster = getCurrentRoster();
    if (qrSampleTokenSelect) {
      const opts = [createEl("option", "", "Choose a student token...")];
      opts[0].value = "";
      roster.forEach((student) => {
        if (student.qrToken) {
          const opt = createEl("option", "", `${student.rollNumber} — ${student.qrToken}`);
          opt.value = student.qrToken;
          opts.push(opt);
        }
      });
      qrSampleTokenSelect.replaceChildren(...opts);
      if (qrSampleTokenGroup) {
        qrSampleTokenGroup.classList.toggle("d-none", opts.length <= 1);
      }
    }

    if (correctionStudentSelect) {
      const opts = [createEl("option", "", "Select a student...")];
      opts[0].value = "";
      roster.forEach((student) => {
        const opt = createEl("option", "", `${student.rollNumber} — ${student.name} (Current: ${student.status})`);
        opt.value = student.id;
        opts.push(opt);
      });
      correctionStudentSelect.replaceChildren(...opts);
    }
  };

  const renderCorrectionHistory = () => {
    if (!correctionHistoryList) return;
    if (!corrections.length) {
      renderEmptyState(correctionHistoryList, "No corrections recorded yet.", "bi-journal-check");
      return;
    }
    const frag = document.createDocumentFragment();
    corrections.forEach((c) => {
      const item = createEl("div", "sc-list-item");
      const left = createEl("div");
      left.append(
        createEl("div", "fw-semibold", `${c.studentRoll} (${c.studentName}): ${c.oldStatus} → ${c.newStatus}`),
        createEl("div", "sc-label-muted", `Reason: ${c.reason}`),
        createEl("div", "sc-label-muted", `${c.editor} • ${c.timestamp}`)
      );
      item.append(left, createStatusBadge(c.newStatus.toLowerCase()));
      frag.appendChild(item);
    });
    correctionHistoryList.replaceChildren(frag);
  };

  const buildStatusControls = (student) => {
    const session = getCurrentSession();
    const disabled = session?.sessionState === "not-conducted" || session?.sessionState === "submitted";
    const group = createEl("div", "sc-status-toggle-group");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", `Attendance status for ${student.name}`);

    const options = [
      { key: "present", label: "Present", icon: "bi-check-circle" },
      { key: "absent", label: "Absent", icon: "bi-x-circle" },
      { key: "not-marked", label: "Not Marked", icon: "bi-dash-circle" }
    ];

    options.forEach((opt) => {
      const btn = createEl("button", "sc-status-btn");
      btn.type = "button";
      btn.dataset.status = opt.key;
      const isActive = student.status === opt.key;
      btn.dataset.active = String(isActive);
      btn.setAttribute("aria-pressed", String(isActive));
      btn.disabled = disabled;

      const icon = createEl("i", `bi ${opt.icon}`);
      icon.setAttribute("aria-hidden", "true");
      btn.append(icon, document.createTextNode(opt.label));

      btn.addEventListener("click", () => {
        student.status = opt.key;
        if (session && session.sessionState === "pending") {
          session.sessionState = "in-progress";
          renderSessionHeader();
        }
        group.querySelectorAll(".sc-status-btn").forEach((sibling) => {
          const active = sibling.dataset.status === opt.key;
          sibling.dataset.active = String(active);
          sibling.setAttribute("aria-pressed", String(active));
        });
        renderLiveCounts();
        populateTokenAndCorrectionSelectors();
      });

      group.appendChild(btn);
    });

    return group;
  };

  const renderManualRoster = () => {
    const roster = getCurrentRoster();
    if (!manualRosterHost) return;
    if (!manualTable) {
      manualTable = createDataTable({
        container: manualRosterHost,
        columns: [
          { key: "rollNumber", label: "Roll No" },
          { key: "name", label: "Student Name" },
          { key: "batch", label: "Batch" },
          {
            key: "status",
            label: "Mark Status",
            render: (row) => buildStatusControls(row)
          }
        ],
        rows: roster,
        pageSize: 8,
        searchPlaceholder: "Search roll number or student name...",
        emptyMessage: "No students assigned to this session."
      });
    } else {
      manualTable.updateRows(roster);
    }
  };

  const processQrToken = async (rawToken) => {
    const session = getCurrentSession();
    const roster = getCurrentRoster();
    if (!session) return;

    if (session.sessionState === "not-conducted") {
      showScanFeedback("This session is marked Not Conducted. Scanning is disabled.", "warning");
      return;
    }
    if (session.sessionState === "submitted") {
      showScanFeedback("This session is already confirmed. Use the Corrections tab for permitted edits.", "info");
      return;
    }

    const token = String(rawToken || "").trim();
    if (!token) return;

    let apiResult = null;
    try {
      if (session.status === "scheduled" || session.sessionState === "pending") {
        await startTeacherSession(session.id);
        session.status = "active";
        session.sessionState = "in-progress";
      }
      apiResult = await submitTeacherQrScan(session.id, token);
    } catch (err) {
      handleApiError(err, { title: "QR Verification Failed" });
      showScanFeedback(err.message || "Unable to verify QR scan.", "danger");
      return;
    }

    if (!apiResult?.devPreview) {
      if (qrTokenInput && apiResult?.studentName) {
        qrTokenInput.value = apiResult.studentName;
        qrTokenInput.dataset.rawToken = token;
      }
      if (apiResult?.duplicate) {
        showScanFeedback(`Duplicate Scan: ${apiResult.rollNumber} — ${apiResult.studentName} is already marked Present.`, "warning");
        showToast({ title: "Duplicate Scan Ignored", message: `${apiResult.rollNumber} is already marked Present.`, type: "warning" });
        return;
      }
      const match = roster.find((s) => s.id === apiResult?.studentId);
      if (match) match.status = "present";
      if (session.sessionState === "pending") {
        session.sessionState = "in-progress";
        renderSessionHeader();
      }
      renderLiveCounts();
      renderManualRoster();
      populateTokenAndCorrectionSelectors();
      showScanFeedback(`Matched ${apiResult.rollNumber} — ${apiResult.studentName}. Marked Present.`, "success");
      showToast({ title: "QR Match", message: `${apiResult.rollNumber} — ${apiResult.studentName} marked Present.`, type: "success" });
      return;
    }

    const match = roster.find((s) => s.qrToken.toUpperCase() === token.toUpperCase());
    if (!match) {
      showScanFeedback("Unrecognized QR identifier for this session. Please verify the student badge.", "danger");
      return;
    }
    if (qrTokenInput && match.name) {
      qrTokenInput.value = match.name;
      qrTokenInput.dataset.rawToken = token;
    }

    if (match.status === "present") {
      showScanFeedback(
        `Duplicate Scan: ${match.rollNumber} — ${match.name} is already marked Present. No duplicate entry added.`,
        "warning"
      );
      showToast({ title: "Duplicate Scan Ignored", message: `${match.rollNumber} is already marked Present.`, type: "warning" });
      return;
    }

    match.status = "present";
    if (session.sessionState === "pending") {
      session.sessionState = "in-progress";
      renderSessionHeader();
    }
    renderLiveCounts();
    renderManualRoster();
    populateTokenAndCorrectionSelectors();
    showScanFeedback(`Matched ${match.rollNumber} — ${match.name}. Marked Present in draft.`, "success");
    showToast({ title: "QR Match", message: `${match.rollNumber} — ${match.name} marked Present.`, type: "success" });
  };

  const qrScanCanvas = document.createElement("canvas");
  const qrScanCtx = qrScanCanvas.getContext("2d", { willReadFrequently: true });
  const barcodeDetector = typeof window.BarcodeDetector === "function"
    ? new window.BarcodeDetector({ formats: ["qr_code"] })
    : null;

  const decodeQrFrame = async () => {
    if (!activeStream || !qrVideo || qrVideo.readyState < 2 || !qrVideo.videoWidth || !qrVideo.videoHeight) {
      return "";
    }
    if (barcodeDetector) {
      try {
        const codes = await barcodeDetector.detect(qrVideo);
        if (codes.length > 0 && codes[0].rawValue) {
          return codes[0].rawValue.trim();
        }
      } catch {
        // Fall through to jsQR canvas decoding
      }
    }
    if (typeof window.jsQR === "function" && qrScanCtx) {
      const vw = qrVideo.videoWidth;
      const vh = qrVideo.videoHeight;
      if (qrScanCanvas.width !== vw || qrScanCanvas.height !== vh) {
        qrScanCanvas.width = vw;
        qrScanCanvas.height = vh;
      }
      qrScanCtx.drawImage(qrVideo, 0, 0, vw, vh);
      const imageData = qrScanCtx.getImageData(0, 0, vw, vh);
      const decoded = window.jsQR(imageData.data, vw, vh, { inversionAttempts: "attemptBoth" });
      if (decoded?.data) {
        return decoded.data.trim();
      }
    }
    return "";
  };

  const startLiveBarcodeLoop = () => {
    const hasDecoder = Boolean(barcodeDetector || typeof window.jsQR === "function");
    if (!hasDecoder || !qrVideo) {
      if (cameraStatusAlert) {
        cameraStatusAlert.className = "alert alert-info mb-3";
        cameraStatusAlert.textContent = "Camera stream is active. Automatic QR decoding is unavailable in this browser; enter the token manually or use Manual Roster.";
      }
      return;
    }

    let lastDetectAt = 0;
    const tick = async (ts) => {
      if (!activeStream) return;
      if (ts - lastDetectAt >= 150) {
        lastDetectAt = ts;
        try {
          const val = await decodeQrFrame();
          if (val) {
            const now = Date.now();
            if (val !== lastScanCooldown.token || now - lastScanCooldown.at > 2500) {
              lastScanCooldown = { token: val, at: now };
              await processQrToken(val);
            }
          }
        } catch {
          // Ignore transient frame decode errors
        }
      }
      scanFrameId = requestAnimationFrame(tick);
    };
    scanFrameId = requestAnimationFrame(tick);
  };

  startCameraBtn?.addEventListener("click", async () => {
    const isSecure = window.isSecureContext || location.hostname === "localhost" || location.hostname === "127.0.0.1";
    if (!isSecure || !navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== "function") {
      if (qrOverlayTitle) qrOverlayTitle.textContent = "Camera Unsupported or Insecure Context";
      if (qrOverlayMessage) {
        qrOverlayMessage.textContent = "Camera access requires a supported modern browser over HTTPS (or localhost). Use Manual Roster or Token Verification.";
      }
      if (cameraStatusAlert) {
        cameraStatusAlert.className = "alert alert-warning mb-3";
        cameraStatusAlert.textContent = "Camera API is unavailable in this browser or context. You can still verify tokens or mark attendance manually.";
      }
      return;
    }

    if (qrOverlayTitle) qrOverlayTitle.textContent = "Requesting Camera Permission...";
    if (qrOverlayMessage) qrOverlayMessage.textContent = "Please allow camera access in your browser prompt.";

    try {
      activeStream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: "environment" },
          width: { ideal: 1280 },
          height: { ideal: 720 }
        },
        audio: false
      });

      if (qrVideo) {
        qrVideo.srcObject = activeStream;
        await qrVideo.play();
        qrVideo.classList.remove("d-none");
      }
      qrReticle?.classList.remove("d-none");
      qrOverlay?.classList.add("d-none");
      startCameraBtn.classList.add("d-none");
      captureScanBtn?.classList.remove("d-none");
      stopCameraBtn?.classList.remove("d-none");

      if (cameraStatusAlert) {
        cameraStatusAlert.className = "alert alert-success mb-3";
        cameraStatusAlert.textContent = "Camera active. Point at a student QR code for automatic scan, or tap Capture & Scan.";
      }
      startLiveBarcodeLoop();
    } catch (err) {
      stopCamera(false);
      const isDenied = err?.name === "NotAllowedError" || err?.name === "PermissionDeniedError";
      const isUnavailable = err?.name === "NotFoundError" || err?.name === "DevicesNotFoundError" || err?.name === "NotReadableError";

      if (isDenied) {
        if (qrOverlayTitle) qrOverlayTitle.textContent = "Camera Permission Denied";
        if (qrOverlayMessage) {
          qrOverlayMessage.textContent = "Camera access was blocked. Enable camera permission in browser settings or use Manual Roster.";
        }
        if (cameraStatusAlert) {
          cameraStatusAlert.className = "alert alert-danger mb-3";
          cameraStatusAlert.textContent = "Camera permission denied. Please grant camera access or switch to Manual Roster.";
        }
      } else if (isUnavailable) {
        if (qrOverlayTitle) qrOverlayTitle.textContent = "No Camera Available";
        if (qrOverlayMessage) {
          qrOverlayMessage.textContent = "No usable camera device was detected or the camera is in use by another app.";
        }
        if (cameraStatusAlert) {
          cameraStatusAlert.className = "alert alert-warning mb-3";
          cameraStatusAlert.textContent = "Camera device unavailable. Use Manual Roster or Token Verification.";
        }
      } else {
        if (qrOverlayTitle) qrOverlayTitle.textContent = "Unable to Start Camera";
        if (qrOverlayMessage) qrOverlayMessage.textContent = "An unexpected camera error occurred. Try again or use Manual Roster.";
        if (cameraStatusAlert) {
          cameraStatusAlert.className = "alert alert-danger mb-3";
          cameraStatusAlert.textContent = "Unable to access camera. Please try again or mark attendance manually.";
        }
      }
    }
  });

  captureScanBtn?.addEventListener("click", async () => {
    const val = await decodeQrFrame();
    if (!val) {
      showScanFeedback("No QR code detected in frame. Center the QR code inside the camera view and try again.", "warning");
      return;
    }
    lastScanCooldown = { token: val, at: Date.now() };
    await processQrToken(val);
  });

  stopCameraBtn?.addEventListener("click", () => stopCamera(true));
  window.addEventListener("beforeunload", () => stopCamera(false));

  qrSampleTokenSelect?.addEventListener("change", (e) => {
    if (qrTokenInput && e.target.value) {
      qrTokenInput.value = e.target.value;
      delete qrTokenInput.dataset.rawToken;
      clearFieldErrors(qrTokenForm);
    }
  });

  qrTokenInput?.addEventListener("input", () => {
    delete qrTokenInput.dataset.rawToken;
  });

  qrTokenForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(qrTokenForm)) return;
    await processQrToken(qrTokenInput.dataset.rawToken || qrTokenInput.value);
  });

  markRemainingAbsentBtn?.addEventListener("click", () => {
    const roster = getCurrentRoster();
    let updated = 0;
    roster.forEach((s) => {
      if (s.status === "not-marked") {
        s.status = "absent";
        updated += 1;
      }
    });
    if (updated > 0) {
      const session = getCurrentSession();
      if (session && session.sessionState === "pending") {
        session.sessionState = "in-progress";
        renderSessionHeader();
      }
      renderLiveCounts();
      renderManualRoster();
      populateTokenAndCorrectionSelectors();
      showToast({ message: `Marked ${updated} unmarked student(s) as Absent in draft.`, type: "info" });
    }
  });

  submitAttendanceBtn?.addEventListener("click", async () => {
    const session = getCurrentSession();
    const roster = getCurrentRoster();
    if (!session || session.sessionState === "not-conducted" || session.sessionState === "submitted") return;

    const counts = computeRosterCounts(roster, session.sessionState);
    const hasUnmarked = counts.notMarked > 0;
    const confirmed = await showConfirmModal({
      title: hasUnmarked ? "Mark Remaining Absent & Submit" : "Submit Session Attendance",
      message: hasUnmarked
        ? `${counts.notMarked} student(s) are still Not Marked for ${session.subjectCode} (${session.period}). Mark them Absent and submit? (Present: ${counts.present}, Absent after marking: ${counts.absent + counts.notMarked})`
        : `Confirm submission for ${session.subjectCode} (${session.period})? Present: ${counts.present}, Absent: ${counts.absent}.`,
      confirmText: hasUnmarked ? "Mark Absent & Submit" : "Confirm & Submit",
      variant: "primary"
    });
    if (!confirmed) return;

    if (hasUnmarked) {
      roster.forEach((r) => {
        if (r.status === "not-marked") r.status = "absent";
      });
    }

    setFormPending(submitAttendanceBtn, true, "Submitting...");
    try {
      if (session.status === "scheduled" || session.sessionState === "pending") {
        await startTeacherSession(session.id);
        session.status = "active";
        session.sessionState = "in-progress";
      }
      const res = await submitTeacherAttendance(
        session.id,
        roster.map((r) => ({ studentId: r.id, status: r.status }))
      );
      session.sessionState = res?.sessionState || "submitted";
      session.submittedAt = res?.submittedAt || "Confirmed by server";
      stopCamera(true);
      renderSessionHeader();
      renderManualRoster();
      showToast({
        title: "Attendance Submitted",
        message: res?.devPreview
          ? "Preview confirmed in development mode (connect backend API to persist)."
          : "Attendance records saved and confirmed by server.",
        type: "success"
      });
    } catch (err) {
      handleApiError(err, { title: "Submission Failed" });
    } finally {
      setFormPending(submitAttendanceBtn, false);
      syncSessionActionLocks();
      renderLiveCounts();
    }
  });

  notConductedForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const session = getCurrentSession();
    if (!session || session.sessionState === "not-conducted" || session.sessionState === "submitted") return;
    if (!validateRequiredFields(notConductedForm)) return;

    const reason = notConductedReason.value.trim();
    const confirmed = await showConfirmModal({
      title: "Confirm Class Not Conducted",
      message: `Mark ${session.subjectCode} (${session.period}) as Not Conducted? Reason: "${reason}". This excludes the session from student absences.`,
      confirmText: "Mark Not Conducted",
      variant: "danger"
    });
    if (!confirmed) return;

    setFormPending(notConductedSubmitBtn, true, "Saving...");
    try {
      const res = await markSessionNotConducted(session.id, reason);
      session.sessionState = res?.sessionState || "not-conducted";
      session.notConductedReason = res?.notConductedReason || reason;
      stopCamera(true);
      renderSessionHeader();
      renderManualRoster();
      showToast({
        title: "Session Marked Not Conducted",
        message: res?.devPreview
          ? "Preview updated in development mode. Cancelled session excluded from absences."
          : "Session marked Not Conducted.",
        type: "warning"
      });
    } catch (err) {
      handleApiError(err, {
        form: notConductedForm,
        fieldMap: { reason: "notConductedReason" },
        title: "Action Failed"
      });
    } finally {
      setFormPending(notConductedSubmitBtn, false);
      syncSessionActionLocks();
      renderLiveCounts();
    }
  });

  correctionForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const session = getCurrentSession();
    if (session?.sessionState === "not-conducted") return;
    if (!validateRequiredFields(correctionForm)) return;

    const roster = getCurrentRoster();
    const student = roster.find((s) => s.id === correctionStudentSelect.value);
    const nextStatus = correctionNewStatus.value;
    const reason = correctionReason.value.trim();
    if (!student) return;

    const oldLabel = student.status === "present" ? "Present" : student.status === "absent" ? "Absent" : "Not Marked";
    const newLabel = nextStatus === "present" ? "Present" : "Absent";

    const confirmed = await showConfirmModal({
      title: "Confirm Permitted Correction",
      message: `Update ${student.rollNumber} (${student.name}) from ${oldLabel} to ${newLabel}? Reason: "${reason}"`,
      confirmText: "Apply Correction",
      variant: "primary"
    });
    if (!confirmed) return;

    setFormPending(correctionSubmitBtn, true, "Applying...");
    try {
      const res = await submitAttendanceCorrection(session.id, {
        studentId: student.id,
        status: nextStatus,
        reason
      });
      student.status = nextStatus;
      corrections.unshift(
        res?.correction || {
          timestamp: res?.devPreview ? "Just now (Dev Preview)" : new Date().toLocaleString(),
          sessionId: session.id,
          studentRoll: student.rollNumber,
          studentName: student.name,
          oldStatus: oldLabel,
          newStatus: newLabel,
          editor: teacherProfile.name || "Teacher",
          reason
        }
      );
      correctionForm.reset();
      clearFieldErrors(correctionForm);
      renderLiveCounts();
      renderManualRoster();
      populateTokenAndCorrectionSelectors();
      renderCorrectionHistory();
      showToast({
        title: "Correction Recorded",
        message: `${student.rollNumber} updated to ${newLabel}.`,
        type: "success"
      });
    } catch (err) {
      handleApiError(err, {
        form: correctionForm,
        fieldMap: { studentId: "correctionStudentSelect", status: "correctionNewStatus", reason: "correctionReason" },
        title: "Correction Failed"
      });
    } finally {
      setFormPending(correctionSubmitBtn, false);
    }
  });

  const loadSession = (sessionId) => {
    currentSessionId = String(sessionId);
    stopCamera(true);
    qrScanFeedback?.classList.add("d-none");
    qrTokenForm?.reset();
    if (qrTokenInput) delete qrTokenInput.dataset.rawToken;
    notConductedForm?.reset();
    correctionForm?.reset();
    clearFieldErrors(qrTokenForm);
    clearFieldErrors(notConductedForm);
    clearFieldErrors(correctionForm);
    renderSessionHeader();
    syncSessionActionLocks();
    renderLiveCounts();
    renderManualRoster();
    populateTokenAndCorrectionSelectors();
    renderCorrectionHistory();
  };

  sessionSelect?.addEventListener("change", (e) => loadSession(e.target.value));
  loadSession(currentSessionId);
}

/* ==========================================================================
   Teacher Students / Class Roster
   ========================================================================== */

async function initStudents() {
  const semesterFilter = document.getElementById("rosterSemesterFilter");
  const classSelect = document.getElementById("rosterClassSelect");
  const classCardsHost = document.getElementById("teacherAssignedClassCards");
  const heading = document.getElementById("rosterClassHeading");
  const metaSummary = document.getElementById("teacherClassMetaSummary");
  const subjectFilter = document.getElementById("rosterSubjectFilter");
  const thresholdInput = document.getElementById("rosterThresholdInput");
  const belowThresholdOnly = document.getElementById("rosterBelowThresholdOnly");
  const thresholdSummary = document.getElementById("rosterThresholdSummary");
  const statusFilter = document.getElementById("teacherRosterStatusFilter");
  const exportCsvBtn = document.getElementById("exportClassRosterBtn");
  const tableHost = document.getElementById("teacherRosterTable");
  const detailModalEl = document.getElementById("teacherStudentDetailModal");
  const detailModalTitle = document.getElementById("teacherStudentModalTitle");
  const detailModalBody = document.getElementById("teacherStudentModalBody");
  if (!classSelect || !tableHost) return;

  const requestedClassId = new URLSearchParams(window.location.search).get("class");

  const openStudentDetail = async (classId, studentRow) => {
    if (!detailModalEl || !detailModalBody || !window.bootstrap?.Modal) return;
    if (detailModalTitle) detailModalTitle.textContent = `${studentRow.name} (${studentRow.rollNumber})`;
    renderLoadingState(detailModalBody, 3);
    detailModalEl.inert = false;
    window.bootstrap.Modal.getOrCreateInstance(detailModalEl).show();

    try {
      const selectedSubjectId = subjectFilter?.value || "";
      const detail = await getTeacherStudentDetail(classId, studentRow.id, selectedSubjectId || null);
      const st = detail.student || studentRow;
      const history = detail.attendanceHistory || [];

      const wrap = createEl("div", "d-flex flex-column gap-3");
      const infoCard = createEl("div", "p-3 border rounded-3 bg-light");
      const grid = createEl("div", "row g-2");
      const fields = [
        ["Student ID", st.institutionalId || st.id],
        ["Roll Number", st.rollNumber || "—"],
        ["Email", st.email || "—"],
        ["Phone", st.phone || "—"],
        ["Department", st.department || "—"],
        ["Program", st.programme || st.program || "—"],
        ["Semester / Section", `${st.semesterLabel || st.semester || "—"} • ${st.section || "—"}`],
        ["Classes Attended", `${st.attendedClasses ?? 0} / ${st.conductedClasses ?? 0} (${st.overallPercentage ?? 0}%)`],
        ["Latest Status", st.status || "not-marked"]
      ];
      fields.forEach(([label, val]) => {
        const col = createEl("div", "col-12 col-sm-6");
        col.append(
          createEl("div", "sc-label-muted", label),
          label === "Latest Status" ? createStatusBadge(val) : createEl("div", "fw-medium", String(val))
        );
        grid.appendChild(col);
      });
      infoCard.appendChild(grid);
      wrap.appendChild(infoCard);

      const historyTitle = createEl("h3", "h6 fw-semibold mb-0", `Class Attendance History (${detail.classInfo?.className || classId})`);
      wrap.appendChild(historyTitle);

      if (!history.length) {
        const emptyWrap = createEl("div");
        renderEmptyState(emptyWrap, "No class session records available yet.", "bi-calendar-x");
        wrap.appendChild(emptyWrap);
      } else {
        const list = createEl("div");
        history.forEach((h) => {
          const item = createEl("div", "sc-list-item");
          const left = createEl("div");
          left.append(
            createEl("div", "fw-medium", `${h.subjectCode} — ${h.subject}`),
            createEl("div", "sc-label-muted", `${h.date} • ${h.sessionState}`)
          );
          item.append(left, createStatusBadge(h.status));
          list.appendChild(item);
        });
        wrap.appendChild(list);
      }

      detailModalBody.replaceChildren(wrap);
    } catch (err) {
      handleApiError(err, { title: "Access Denied" });
      renderErrorState(detailModalBody, err.message);
    }
  };

  detailModalEl?.addEventListener("hide.bs.modal", () => {
    detailModalEl.inert = true;
  });

  const load = async () => {
    renderLoadingState(tableHost, 4);
    try {
      const data = await getTeacherClassRosters();
      const rawClasses = data.classes || data.items || [];
      const classes = rawClasses.map((c) => {
        const val = String(c.value ?? c.id);
        const firstSubj = c.subjects?.[0];
        return {
          ...c,
          value: val,
          className: c.className || c.name || c.batch || val,
          label: c.label || `${c.name || c.batch} — ${c.programme || ""}${c.department ? ` / ${c.department}` : ""}`,
          totalStudents: c.totalStudents ?? c.studentCount ?? 0,
          subjectCode: c.subjectCode || firstSubj?.code || "",
          subject: c.subject || firstSubj?.name || ""
        };
      });
      const rosters = data.rosters || {};

      if (!classes.length) {
        if (classCardsHost) renderEmptyState(classCardsHost, "No classes assigned by Super Admin yet.", "bi-diagram-3");
        renderEmptyState(tableHost, "No assigned class rosters available.", "bi-people");
        return;
      }

      if (requestedClassId && !classes.some((c) => c.value === requestedClassId)) {
        try {
          await getTeacherClassStudents(requestedClassId);
        } catch (authErr) {
          handleApiError(authErr, { title: "Unauthorized Class Access" });
          if (classCardsHost) renderEmptyState(classCardsHost, "Select one of your assigned classes below.", "bi-shield-lock");
          renderErrorState(tableHost, authErr.message, () => {
            window.history.replaceState({}, "", "students.html");
            load();
          });
          return;
        }
      }

      if (semesterFilter) {
        const semLabels = [...new Set(classes.map((c) => c.semesterLabel || c.semester).filter(Boolean))];
        const semOpts = [createEl("option", "", "All Semesters")];
        semOpts[0].value = "";
        semLabels.forEach((lbl) => {
          const opt = createEl("option", "", lbl);
          opt.value = lbl;
          semOpts.push(opt);
        });
        semesterFilter.replaceChildren(...semOpts);
      }

      const getFilteredClasses = () => {
        const selSem = semesterFilter?.value || "";
        return selSem
          ? classes.filter((c) => (c.semesterLabel || c.semester || "") === selSem)
          : classes;
      };

      const syncClassDropdown = () => {
        const visibleClasses = getFilteredClasses();
        const opts = visibleClasses.map((cls) => {
          const semTag = cls.semesterLabel ? ` [${cls.semesterLabel}]` : "";
          const opt = createEl("option", "", `${cls.label}${semTag} (${cls.totalStudents ?? (rosters[cls.value]?.length || 0)} students)`);
          opt.value = cls.value;
          return opt;
        });
        classSelect.replaceChildren(...opts);
        if (visibleClasses.length && !visibleClasses.some((c) => c.value === activeClassId)) {
          activeClassId = visibleClasses[0].value;
        }
        classSelect.value = activeClassId;
        return visibleClasses;
      };

      let activeClassId = requestedClassId && classes.some((c) => c.value === requestedClassId)
        ? requestedClassId
        : classes[0].value;
      syncClassDropdown();
      let table = null;
      let lastRenderedRows = [];
      let lastClassInfo = null;

      const getThreshold = () => {
        const val = Number(thresholdInput?.value);
        if (Number.isNaN(val)) return 75;
        return Math.max(0, Math.min(100, val));
      };

      const syncSubjectDropdown = (cls) => {
        if (!subjectFilter) return;
        const prev = subjectFilter.value;
        const subjs = cls?.subjects || [];
        const opts = [createEl("option", "", "All Subjects")];
        opts[0].value = "";
        subjs.forEach((s) => {
          const opt = createEl("option", "", `${s.code} — ${s.name}`);
          opt.value = String(s.id);
          opts.push(opt);
        });
        subjectFilter.replaceChildren(...opts);
        subjectFilter.value = subjs.some((s) => String(s.id) === prev) ? prev : "";
      };

      const renderClassCards = () => {
        if (!classCardsHost) return;
        const visibleClasses = getFilteredClasses();
        if (!visibleClasses.length) {
          renderEmptyState(classCardsHost, "No assigned classes in the selected semester.", "bi-diagram-3");
          return;
        }
        const frag = document.createDocumentFragment();
        visibleClasses.forEach((cls) => {
          const isSelected = cls.value === activeClassId;
          const total = cls.totalStudents ?? (rosters[cls.value]?.length || 0);
          const card = createEl("button", `sc-class-card${isSelected ? " active" : ""}`);
          card.type = "button";
          card.setAttribute("aria-pressed", String(isSelected));
          card.dataset.classId = cls.value;

          const top = createEl("div", "d-flex justify-content-between align-items-start gap-2");
          top.append(
            createEl("span", "fw-semibold", cls.programme || cls.value),
            createEl("span", "sc-badge sc-badge-present", `${total} students`)
          );
          const semLine = createEl("div", "sc-label-muted", `${cls.semesterLabel || ""} • ${cls.section || cls.value}`.replace(/^\s*•\s*|\s*•\s*$/g, ""));
          const subjLine = createEl("div", "sc-label-muted", cls.subjectCode ? `${cls.subjectCode} — ${cls.subject}` : cls.label);
          card.append(top, semLine, subjLine);

          card.addEventListener("click", () => {
            activeClassId = cls.value;
            classSelect.value = cls.value;
            syncSubjectDropdown(cls);
            renderClassCards();
            renderRoster(cls.value);
          });
          frag.appendChild(card);
        });
        classCardsHost.replaceChildren(frag);
      };

      const renderRoster = async (classId) => {
        activeClassId = String(classId);
        const cls = classes.find((c) => String(c.value) === activeClassId);
        const subjId = subjectFilter?.value || "";
        const cacheKey = subjId ? `${activeClassId}:${subjId}` : activeClassId;
        if (heading && cls) heading.textContent = `Student List — ${cls.className || cls.label}`;

        if (!rosters[cacheKey] || subjId) {
          renderLoadingState(tableHost, 4);
          try {
            const stuRes = await getTeacherClassStudents(activeClassId, subjId || null);
            lastClassInfo = stuRes.classInfo || cls;
            rosters[cacheKey] = (stuRes.students || stuRes.items || []).map((s) => ({
              ...s,
              batch: s.batch || s.className || cls?.className || "",
              overallPercentage: Number(s.overallPercentage ?? s.attendancePct ?? 0),
              status: ["present", "absent", "late", "not-marked", "not-conducted"].includes(String(s.status || "").toLowerCase())
                ? s.status
                : "not-marked"
            }));
          } catch (fetchErr) {
            handleApiError(fetchErr, { title: "Unable to Load Class Students" });
            rosters[cacheKey] = [];
          }
        }

        const infoSource = lastClassInfo || cls;
        if (metaSummary && infoSource) {
          const avgPart = typeof infoSource.avgAttendance === "number" ? `Avg Attendance: ${infoSource.avgAttendance}%` : "Avg Attendance: N/A";
          metaSummary.textContent = `${infoSource.department || ""} • Session ${infoSource.academicSession || infoSource.academicYear || "2026-27"} • Conducted Sessions: ${infoSource.conductedSessions ?? 0} • ${avgPart}`.replace(/^[ •]+/, "");
        }

        const threshold = getThreshold();
        const baseRows = rosters[cacheKey] || [];
        const belowCount = baseRows.filter((r) => (r.conductedClasses ?? 0) > 0 && r.overallPercentage < threshold).length;
        const zeroConducted = baseRows.length > 0 && baseRows.every((r) => (r.conductedClasses ?? 0) === 0);

        if (thresholdSummary) {
          thresholdSummary.classList.remove("d-none");
          if (zeroConducted) {
            thresholdSummary.className = "alert alert-light border py-2 px-3 mb-3";
            thresholdSummary.textContent = `Threshold: < ${threshold}% • No conducted sessions recorded yet for this selection.`;
          } else {
            thresholdSummary.className = `alert ${belowCount > 0 ? "alert-warning" : "alert-success"} py-2 px-3 mb-3`;
            thresholdSummary.textContent = `${belowCount} of ${baseRows.length} student(s) have attendance below ${threshold}%.`;
          }
        }

        const selectedStatus = statusFilter?.value || "";
        const onlyBelow = Boolean(belowThresholdOnly?.checked);
        const rows = baseRows.filter((r) => {
          if (selectedStatus && r.status !== selectedStatus) return false;
          if (onlyBelow && !((r.conductedClasses ?? 0) > 0 && r.overallPercentage < threshold)) return false;
          return true;
        });
        lastRenderedRows = rows;

        if (!table) {
          table = createDataTable({
            container: tableHost,
            columns: [
              { key: "rollNumber", label: "Roll No" },
              { key: "id", label: "Student ID" },
              { key: "name", label: "Full Name" },
              { key: "email", label: "Email", render: (row) => row.email || "—" },
              { key: "phone", label: "Phone", render: (row) => row.phone || "—" },
              { key: "batch", label: "Class / Sem", render: (row) => `${row.batch}${row.semester ? ` (${row.semester})` : ""}` },
              {
                key: "overallPercentage",
                label: "Attendance",
                render: (row) => {
                  const pct = Number(row.overallPercentage ?? 0);
                  const cond = row.conductedClasses ?? 0;
                  const att = row.attendedClasses ?? 0;
                  const th = getThreshold();
                  const isLow = cond > 0 && pct < th;
                  const badgeCls = cond === 0 ? "sc-badge sc-badge-not-marked" : (isLow ? "sc-badge sc-badge-absent" : "sc-badge sc-badge-present");
                  return createEl("span", badgeCls, `${att}/${cond} (${pct}%)`);
                }
              },
              {
                key: "status",
                label: "Latest Status",
                render: (row) => createStatusBadge(row.status)
              },
              {
                key: "actions",
                label: "Profile & Attendance",
                render: (row) => {
                  const btn = createEl("button", "btn btn-sm btn-outline-primary", "View Details");
                  btn.type = "button";
                  btn.addEventListener("click", () => openStudentDetail(activeClassId, row));
                  return btn;
                }
              }
            ],
            rows,
            pageSize: 8,
            searchPlaceholder: "Search by name, roll number, or ID...",
            emptyMessage: "No students match the selected filters."
          });
        } else {
          table.updateRows(rows);
        }
      };

      syncSubjectDropdown(classes.find((c) => c.value === activeClassId));

      semesterFilter?.addEventListener("change", () => {
        const visible = syncClassDropdown();
        syncSubjectDropdown(classes.find((c) => c.value === activeClassId));
        renderClassCards();
        if (visible.length) {
          renderRoster(activeClassId);
        } else {
          renderEmptyState(tableHost, "No assigned classes in the selected semester.", "bi-people");
        }
      });
      classSelect.addEventListener("change", (e) => {
        activeClassId = e.target.value;
        syncSubjectDropdown(classes.find((c) => c.value === activeClassId));
        renderClassCards();
        renderRoster(activeClassId);
      });
      subjectFilter?.addEventListener("change", () => renderRoster(activeClassId));
      thresholdInput?.addEventListener("input", () => renderRoster(activeClassId));
      belowThresholdOnly?.addEventListener("change", () => renderRoster(activeClassId));
      statusFilter?.addEventListener("change", () => renderRoster(activeClassId));
      exportCsvBtn?.addEventListener("click", () => {
        if (!lastRenderedRows.length) {
          showToast({ message: "No students to export for the current filters.", type: "warning" });
          return;
        }
        const th = getThreshold();
        const subjText = subjectFilter?.selectedOptions?.[0]?.textContent || "All Subjects";
        const csvEscape = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
        const headers = ["Roll No", "Student ID", "Full Name", "Email", "Phone", "Class", "Semester", "Subject Scope", "Attended", "Conducted", "Attendance %", `Below ${th}%`, "Latest Status"];
        const lines = [headers.map(csvEscape).join(",")];
        lastRenderedRows.forEach((r) => {
          const isLow = (r.conductedClasses ?? 0) > 0 && r.overallPercentage < th ? "Yes" : "No";
          lines.push([
            r.rollNumber || "",
            r.institutionalId || r.id || "",
            r.name || "",
            r.email || "",
            r.phone || "",
            r.batch || "",
            r.semester || "",
            subjText,
            r.attendedClasses ?? 0,
            r.conductedClasses ?? 0,
            `${r.overallPercentage ?? 0}%`,
            isLow,
            r.status || "not-marked"
          ].map(csvEscape).join(","));
        });
        const blob = new Blob([lines.join("\r\n")], { type: "text/csv;charset=utf-8;" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        const clsName = (classes.find((c) => c.value === activeClassId)?.className || activeClassId).replace(/[^a-zA-Z0-9_-]/g, "_");
        link.download = `class-${clsName}-attendance.csv`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(url);
        showToast({ message: `Exported ${lastRenderedRows.length} student record(s) to CSV.`, type: "success" });
      });

      renderClassCards();
      renderRoster(activeClassId);
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Class Roster" });
      renderErrorState(tableHost, err.message, load);
    }
  };

  await load();
}

/* ==========================================================================
   Teacher Reports
   ========================================================================== */

async function initReports() {
  const statsHost = document.getElementById("teacherReportStatsRow");
  const filterHost = document.getElementById("teacherReportFilters");
  const tableHost = document.getElementById("teacherReportTable");
  const printBtn = document.getElementById("teacherPrintReportBtn");
  const downloadBtn = document.getElementById("teacherDownloadReportBtn");
  if (!filterHost || !tableHost) return;

  let table = null;
  let activeFilters = {};
  let currentRows = [];
  let visibleRows = [];

  const renderSummaryCards = (rows) => {
    if (!statsHost) return;
    const conducted = rows.filter((r) => r.sessionState === "Conducted");
    const notConducted = rows.filter((r) => r.sessionState === "Not Conducted");
    const avgPct = conducted.length
      ? Math.round(conducted.reduce((acc, r) => acc + (r.percentage || 0), 0) / conducted.length)
      : 0;

    const cards = [
      { label: "Conducted Sessions", value: conducted.length, icon: "bi-journal-check", accent: "primary" },
      { label: "Avg Class Attendance", value: `${avgPct}%`, icon: "bi-graph-up", accent: "present" },
      { label: "Not Conducted (Excluded)", value: notConducted.length, icon: "bi-slash-circle", accent: "orange" }
    ];

    const frag = document.createDocumentFragment();
    cards.forEach((c) => {
      const col = createEl("div", "col-12 col-md-4");
      col.appendChild(createStatCard(c));
      frag.appendChild(col);
    });
    statsHost.replaceChildren(frag);
  };

  const syncVisibleState = (filtered) => {
    visibleRows = filtered;
    renderSummaryCards(filtered);
    if (downloadBtn) downloadBtn.disabled = filtered.length === 0;
  };

  const load = async (filters = {}) => {
    activeFilters = filters;
    if (!table) renderLoadingState(tableHost, 4);
    try {
      const data = await getTeacherReports(filters);
      currentRows = data.records || [];

      if (!table) {
        table = createDataTable({
          container: tableHost,
          columns: [
            { key: "date", label: "Date" },
            { key: "subjectCode", label: "Code" },
            { key: "subject", label: "Subject" },
            { key: "className", label: "Batch", render: (row) => row.className || row.classId },
            { key: "total", label: "Total" },
            { key: "present", label: "Present" },
            { key: "absent", label: "Absent" },
            {
              key: "sessionState",
              label: "Session State",
              render: (row) => {
                const s = String(row.sessionState || "").toLowerCase();
                if (s === "conducted") return createSessionBadge("submitted");
                if (s === "not conducted") return createSessionBadge("not-conducted");
                if (s === "active") return createSessionBadge("in-progress");
                if (s === "cancelled") return createSessionBadge("cancelled");
                return createSessionBadge("pending");
              }
            },
            {
              key: "percentage",
              label: "Attendance %",
              render: (row) => (
                typeof row.percentage === "number"
                  ? `${row.percentage}%`
                  : (String(row.sessionState || "").toLowerCase() === "not conducted" ? "Excluded" : "Pending")
              )
            }
          ],
          rows: currentRows,
          pageSize: 8,
          searchPlaceholder: "Search subject or batch...",
          emptyMessage: "No session reports match the selected filters.",
          onFilterChange: syncVisibleState
        });

        createFilterBar({
          container: filterHost,
          showDateRange: false,
          showMonth: false,
          showPeriodMode: true,
          courses: data.courses || [],
          departments: data.departments || [],
          semesters: (data.semesters || []).map((s) => ({
            value: String(s.value ?? s.id),
            label: s.label ?? s.name,
            programId: s.programId || "",
            departmentId: s.departmentId || ""
          })),
          subjects: (data.subjects || []).map((s) => ({
            value: s.value ?? s.code,
            label: s.label ?? `${s.code} — ${s.name}`,
            programId: s.programId || "",
            termId: s.termId || ""
          })),
          onReset: () => table?.clearSearch(),
          onChange: (values) => load(values)
        });
      } else {
        table.updateRows(currentRows);
      }
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Reports" });
      renderErrorState(tableHost, err.message, () => load(filters));
      table = null;
    }
  };

  printBtn?.addEventListener("click", () => window.print());

  downloadBtn?.addEventListener("click", async () => {
    if (!visibleRows.length) {
      showToast({ message: "No report records available to export.", type: "warning" });
      return;
    }
    setFormPending(downloadBtn, true, "Exporting...");
    try {
      await exportTeacherReport(activeFilters, visibleRows);
      showToast({ message: "Class attendance CSV downloaded.", type: "success" });
    } catch (err) {
      handleApiError(err, { title: "Export Failed" });
    } finally {
      setFormPending(downloadBtn, false);
      if (downloadBtn) downloadBtn.disabled = visibleRows.length === 0;
    }
  });

  await load();
}

/* ==========================================================================
   Teacher Profile
   ========================================================================== */

async function initProfile() {
  const form = document.getElementById("teacherProfileForm");
  if (!form) return;

  const setVal = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.value = val || "";
  };

  try {
    const { profile = {} } = await getTeacherProfile();
    setVal("teacherProfileId", profile.id);
    setVal("teacherEmployeeCode", profile.employeeCode);
    setVal("teacherProfileName", profile.name);
    setVal("teacherProfileDepartment", `${profile.department || ""} • ${profile.designation || ""}`);
    setVal("teacherAssignedSubjects", profile.assignedSubjects);
    setVal("teacherProfileEmail", profile.email);
    setVal("teacherProfilePhone", profile.phone);
  } catch (err) {
    handleApiError(err, { title: "Unable to Load Profile" });
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const requiredOk = validateRequiredFields(form);
    const formatsOk = validateFieldFormats(form);
    if (!requiredOk || !formatsOk) return;

    const submitBtn = form.querySelector('button[type="submit"]');
    setFormPending(submitBtn, true, "Updating...");

    try {
      const res = await updateTeacherProfile({
        email: document.getElementById("teacherProfileEmail").value.trim(),
        phone: document.getElementById("teacherProfilePhone").value.trim()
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
        fieldMap: { email: "teacherProfileEmail", phone: "teacherProfilePhone" },
        title: "Update Failed"
      });
    } finally {
      setFormPending(submitBtn, false);
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  const { role, page } = document.body.dataset;
  if (role !== "teacher") return;

  if (page === "dashboard") initDashboard();
  if (page === "timetable") initTimetable();
  if (page === "take-attendance") initTakeAttendance();
  if (page === "students") initStudents();
  if (page === "reports") initReports();
  if (page === "profile") initProfile();
});
