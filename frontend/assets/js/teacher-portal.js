/**
 * Teacher Portal Module
 * Powers dashboard, assigned timetable, QR/manual attendance capture,
 * not-conducted workflow, permitted corrections, roster, reports, and profile.
 */

import { MOCK_CONFIG, MOCK_TEACHER_DATA } from "./mock-data.js";
import { createStatCard, createStatusBadge, createProgressRing } from "./components/cards.js";
import { createDataTable } from "./components/data-table.js";
import { createFilterBar } from "./components/filters.js";
import { renderEmptyState, showConfirmModal, showToast } from "./components/feedback.js";
import { validateRequiredFields, clearFieldErrors, setFormPending } from "./forms.js";
import { apiRequest } from "./api.js";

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
  const percentage = marked > 0 ? Math.round((present / roster.length) * 100) : null;
  return { total: roster.length, present, absent, notMarked, percentage };
}

function getSessionRosterCopy(session) {
  const base = MOCK_TEACHER_DATA.rosters[session.classId] || [];
  return base.map((student) => {
    if (session.sessionState === "pending") {
      return { ...student, status: "not-marked" };
    }
    return { ...student };
  });
}

/* ==========================================================================
   Teacher Dashboard
   ========================================================================== */

function initDashboard() {
  const { profile, assignedSessions, recentActivity } = MOCK_TEACHER_DATA;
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

  if (welcomeName) welcomeName.textContent = `Welcome back, ${profile.name}`;
  if (welcomeMeta) welcomeMeta.textContent = `${profile.designation} • ${profile.department}`;

  if (sessionSelect) {
    assignedSessions.forEach((s) => {
      const opt = createEl("option", "", `${s.period} • ${s.subjectCode} (${s.classId})`);
      opt.value = s.id;
      sessionSelect.appendChild(opt);
    });
  }

  let rosterTable = null;

  const renderSession = (sessionId) => {
    const session = assignedSessions.find((s) => s.id === sessionId) || assignedSessions[0];
    if (!session) return;

    const roster = getSessionRosterCopy(session);
    const counts = computeRosterCounts(roster, session.sessionState);

    if (classMeta) {
      classMeta.textContent = `${session.subjectCode} — ${session.subject} • ${session.className} • ${session.time} • ${session.room}`;
    }
    if (sessionBadgeWrap) {
      sessionBadgeWrap.replaceChildren(createSessionBadge(session.sessionState));
    }
    if (scanLink) scanLink.href = `take-attendance.html?session=${encodeURIComponent(session.id)}&mode=qr`;
    if (manualLink) manualLink.href = `take-attendance.html?session=${encodeURIComponent(session.id)}&mode=manual`;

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
}

/* ==========================================================================
   Teacher Assigned Timetable
   ========================================================================== */

function initTimetable() {
  const days = Object.keys(MOCK_TEACHER_DATA.weeklyTimetable);
  const pillsHost = document.getElementById("teacherTimetableDayPills");
  const listHost = document.getElementById("teacherTimetableDayList");
  const dayHeading = document.getElementById("teacherTimetableDayHeading");
  if (!pillsHost || !listHost) return;

  let selectedDay = "Monday";

  const renderDay = () => {
    if (dayHeading) dayHeading.textContent = `${selectedDay} Assigned Periods`;
    pillsHost.querySelectorAll("button").forEach((btn) => {
      const active = btn.dataset.day === selectedDay;
      btn.className = `btn sc-touch-target ${active ? "btn-primary" : "btn-outline-secondary"}`;
      btn.setAttribute("aria-pressed", String(active));
    });

    const periods = MOCK_TEACHER_DATA.weeklyTimetable[selectedDay] || [];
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
      left.append(
        createEl("div", "fw-semibold", `${p.subjectCode} — ${p.subject}`),
        createEl("div", "sc-label-muted", `${p.time} • ${p.className} • ${p.room}`)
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

/* ==========================================================================
   Take Attendance (QR Scanner + Manual + Not Conducted + Permitted Correction)
   ========================================================================== */

function initTakeAttendance() {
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

  // QR scanner elements
  const cameraStatusAlert = document.getElementById("cameraStatusAlert");
  const qrVideo = document.getElementById("qrVideo");
  const qrReticle = document.getElementById("qrReticle");
  const qrOverlay = document.getElementById("qrOverlay");
  const qrOverlayTitle = document.getElementById("qrOverlayTitle");
  const qrOverlayMessage = document.getElementById("qrOverlayMessage");
  const startCameraBtn = document.getElementById("startCameraBtn");
  const stopCameraBtn = document.getElementById("stopCameraBtn");
  const qrScanFeedback = document.getElementById("qrScanFeedback");
  const qrTokenForm = document.getElementById("qrTokenForm");
  const qrSampleTokenSelect = document.getElementById("qrSampleTokenSelect");
  const qrTokenInput = document.getElementById("qrTokenInput");

  // Manual, Not Conducted, Correction elements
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

  const sessions = MOCK_TEACHER_DATA.assignedSessions.map((s) => ({ ...s }));
  const sessionRosters = new Map();
  sessions.forEach((s) => sessionRosters.set(s.id, getSessionRosterCopy(s)));

  let currentSessionId = sessions.some((s) => s.id === requestedSessionId)
    ? requestedSessionId
    : sessions[0]?.id;
  let manualTable = null;
  let activeStream = null;
  let scanFrameId = null;
  let lastScanCooldown = { token: "", at: 0 };
  const corrections = [...MOCK_TEACHER_DATA.correctionLog];

  if (sessionSelect) {
    sessions.forEach((s) => {
      const opt = createEl("option", "", `${s.period} • ${s.subjectCode} (${s.classId})`);
      opt.value = s.id;
      sessionSelect.appendChild(opt);
    });
    sessionSelect.value = currentSessionId;
  }

  // Switch initial tab if `?mode=manual`
  if (requestedMode === "manual") {
    const manualTabEl = document.getElementById("tab-manual");
    if (manualTabEl && window.bootstrap?.Tab) {
      window.bootstrap.Tab.getOrCreateInstance(manualTabEl).show();
    }
  }

  const getCurrentSession = () => sessions.find((s) => s.id === currentSessionId);
  const getCurrentRoster = () => sessionRosters.get(currentSessionId) || [];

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

  const renderLiveCounts = () => {
    const session = getCurrentSession();
    const roster = getCurrentRoster();
    if (!session || !liveDraftCounts) return;

    const counts = computeRosterCounts(roster, session.sessionState);
    const pills = [
      { label: "Total", value: counts.total, badgeClass: "" },
      { label: "Present", value: counts.present, badgeClass: "sc-badge-present" },
      { label: "Absent", value: counts.absent, badgeClass: "sc-badge-absent" },
      { label: "Not Marked", value: counts.notMarked, badgeClass: "sc-badge-not-marked" }
    ];

    const frag = document.createDocumentFragment();
    pills.forEach((p) => {
      const pill = createEl("span", `sc-count-pill ${p.badgeClass}`.trim(), `${p.label}: ${p.value}`);
      frag.appendChild(pill);
    });
    liveDraftCounts.replaceChildren(frag);

    const lockedByNotConducted = session.sessionState === "not-conducted";
    if (submitAttendanceBtn) submitAttendanceBtn.disabled = lockedByNotConducted;
    if (markRemainingAbsentBtn) markRemainingAbsentBtn.disabled = lockedByNotConducted || counts.notMarked === 0;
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
      sessionStateBadgeWrap.replaceChildren(note, createSessionBadge(session.sessionState));
    }

    if (submissionBanner) {
      if (session.sessionState === "not-conducted") {
        submissionBanner.className = "alert alert-warning mt-3 mb-0";
        submissionBanner.textContent = `This session is marked Not Conducted (${session.notConductedReason}). It is excluded from student absence records.`;
      } else if (session.sessionState === "submitted") {
        submissionBanner.className = "alert alert-success mt-3 mb-0";
        submissionBanner.textContent = session.submittedAt
          ? `Session attendance confirmed (${session.submittedAt}). Use the Corrections tab for any permitted edits.`
          : "Session attendance confirmed.";
      } else {
        submissionBanner.className = "alert mt-3 mb-0 d-none";
        submissionBanner.textContent = "";
      }
    }
  };

  const populateTokenAndCorrectionSelectors = () => {
    const roster = getCurrentRoster();
    if (qrSampleTokenSelect) {
      qrSampleTokenSelect.replaceChildren(createEl("option", "", "Choose a student token..."));
      qrSampleTokenSelect.firstChild.value = "";
      roster.forEach((student) => {
        const opt = createEl("option", "", `${student.rollNumber} — ${student.qrToken}`);
        opt.value = student.qrToken;
        qrSampleTokenSelect.appendChild(opt);
      });
    }

    if (correctionStudentSelect) {
      correctionStudentSelect.replaceChildren(createEl("option", "", "Select a student..."));
      correctionStudentSelect.firstChild.value = "";
      roster.forEach((student) => {
        const opt = createEl("option", "", `${student.rollNumber} — ${student.name} (Current: ${student.status})`);
        opt.value = student.id;
        correctionStudentSelect.appendChild(opt);
      });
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
    const disabled = session?.sessionState === "not-conducted";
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

    const token = String(rawToken || "").trim();
    if (!token) return;

    if (!MOCK_CONFIG.enabled) {
      try {
        const result = await apiRequest(`/teacher/sessions/${encodeURIComponent(session.id)}/scan`, {
          method: "POST",
          body: JSON.stringify({ token })
        });
        if (result?.duplicate) {
          showScanFeedback(`Duplicate Scan: ${result.studentName} (${result.rollNumber}) is already marked Present.`, "warning");
          return;
        }
      } catch (err) {
        showScanFeedback(err.message || "Unable to verify QR scan.", "danger");
        return;
      }
    }

    const match = roster.find((s) => s.qrToken.toUpperCase() === token.toUpperCase());
    if (!match) {
      showScanFeedback("Unrecognized QR identifier for this session. Please verify the student badge.", "danger");
      return;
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

  const startLiveBarcodeLoop = () => {
    if (typeof window.BarcodeDetector !== "function" || !qrVideo) {
      if (cameraStatusAlert) {
        cameraStatusAlert.className = "alert alert-info mb-3";
        cameraStatusAlert.textContent = "Camera stream is active. Automatic QR decoding is unavailable in this browser; use the token verification panel on the right or Manual Roster.";
      }
      return;
    }

    const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
    const tick = async () => {
      if (!activeStream || !qrVideo || qrVideo.readyState < 2) {
        scanFrameId = requestAnimationFrame(tick);
        return;
      }
      try {
        const codes = await detector.detect(qrVideo);
        if (codes.length > 0 && codes[0].rawValue) {
          const val = codes[0].rawValue.trim();
          const now = Date.now();
          if (val !== lastScanCooldown.token || now - lastScanCooldown.at > 2500) {
            lastScanCooldown = { token: val, at: now };
            await processQrToken(val);
          }
        }
      } catch {
        // Ignore transient frame decode errors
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
        video: { facingMode: "environment" },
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
      stopCameraBtn?.classList.remove("d-none");

      if (cameraStatusAlert) {
        cameraStatusAlert.className = "alert alert-success mb-3";
        cameraStatusAlert.textContent = "Camera active. Hold a student QR badge inside the frame.";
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

  stopCameraBtn?.addEventListener("click", () => stopCamera(true));
  window.addEventListener("beforeunload", () => stopCamera(false));

  qrSampleTokenSelect?.addEventListener("change", (e) => {
    if (qrTokenInput && e.target.value) {
      qrTokenInput.value = e.target.value;
      clearFieldErrors(qrTokenForm);
    }
  });

  qrTokenForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(qrTokenForm)) return;
    await processQrToken(qrTokenInput.value);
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
      renderLiveCounts();
      renderManualRoster();
      populateTokenAndCorrectionSelectors();
      showToast({ message: `Marked ${updated} unmarked student(s) as Absent in draft.`, type: "info" });
    }
  });

  submitAttendanceBtn?.addEventListener("click", async () => {
    const session = getCurrentSession();
    const roster = getCurrentRoster();
    if (!session) return;

    const counts = computeRosterCounts(roster, session.sessionState);
    const confirmed = await showConfirmModal({
      title: "Submit Session Attendance",
      message: `Confirm submission for ${session.subjectCode} (${session.period})? Present: ${counts.present}, Absent: ${counts.absent}, Not Marked: ${counts.notMarked}.`,
      confirmText: "Confirm & Submit",
      variant: "primary"
    });
    if (!confirmed) return;

    setFormPending(submitAttendanceBtn, true, "Submitting...");
    try {
      if (!MOCK_CONFIG.enabled) {
        await apiRequest(`/teacher/sessions/${encodeURIComponent(session.id)}/attendance`, {
          method: "POST",
          body: JSON.stringify({
            records: roster.map((r) => ({ studentId: r.id, status: r.status }))
          })
        });
      }
      session.sessionState = "submitted";
      session.submittedAt = MOCK_CONFIG.enabled ? "Preview confirmed (Dev Mode)" : "Confirmed by server";
      renderSessionHeader();
      renderLiveCounts();
      showToast({
        title: "Attendance Submitted",
        message: MOCK_CONFIG.enabled
          ? "Preview confirmed in development mode (connect backend API to persist)."
          : "Attendance records saved and confirmed by server.",
        type: "success"
      });
    } catch (err) {
      showToast({ title: "Submission Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(submitAttendanceBtn, false);
    }
  });

  notConductedForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(notConductedForm)) return;

    const session = getCurrentSession();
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
      if (!MOCK_CONFIG.enabled) {
        await apiRequest(`/teacher/sessions/${encodeURIComponent(session.id)}/not-conducted`, {
          method: "POST",
          body: JSON.stringify({ reason })
        });
      }
      session.sessionState = "not-conducted";
      session.notConductedReason = reason;
      stopCamera(true);
      renderSessionHeader();
      renderLiveCounts();
      renderManualRoster();
      showToast({
        title: "Session Marked Not Conducted",
        message: MOCK_CONFIG.enabled
          ? "Preview updated in development mode. Cancelled session excluded from absences."
          : "Session marked Not Conducted.",
        type: "warning"
      });
    } catch (err) {
      showToast({ title: "Action Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(notConductedSubmitBtn, false);
    }
  });

  correctionForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(correctionForm)) return;

    const session = getCurrentSession();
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
      if (!MOCK_CONFIG.enabled) {
        await apiRequest(`/teacher/sessions/${encodeURIComponent(session.id)}/corrections`, {
          method: "POST",
          body: JSON.stringify({ studentId: student.id, status: nextStatus, reason })
        });
      }
      student.status = nextStatus;
      corrections.unshift({
        timestamp: MOCK_CONFIG.enabled ? "Just now (Dev Preview)" : new Date().toLocaleString(),
        sessionId: session.id,
        studentRoll: student.rollNumber,
        studentName: student.name,
        oldStatus: oldLabel,
        newStatus: newLabel,
        editor: MOCK_TEACHER_DATA.profile.name,
        reason
      });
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
      showToast({ title: "Correction Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(correctionSubmitBtn, false);
    }
  });

  const loadSession = (sessionId) => {
    currentSessionId = sessionId;
    stopCamera(true);
    qrScanFeedback?.classList.add("d-none");
    clearFieldErrors(notConductedForm);
    clearFieldErrors(correctionForm);
    renderSessionHeader();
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

function initStudents() {
  const classSelect = document.getElementById("rosterClassSelect");
  const heading = document.getElementById("rosterClassHeading");
  const tableHost = document.getElementById("teacherRosterTable");
  if (!classSelect || !tableHost) return;

  MOCK_TEACHER_DATA.classes.forEach((cls) => {
    const opt = createEl("option", "", cls.label);
    opt.value = cls.value;
    classSelect.appendChild(opt);
  });

  let table = null;

  const renderRoster = (classId) => {
    const cls = MOCK_TEACHER_DATA.classes.find((c) => c.value === classId);
    if (heading && cls) heading.textContent = `Student List — ${cls.label}`;
    const rows = MOCK_TEACHER_DATA.rosters[classId] || [];

    if (!table) {
      table = createDataTable({
        container: tableHost,
        columns: [
          { key: "rollNumber", label: "Roll No" },
          { key: "id", label: "Student ID" },
          { key: "name", label: "Full Name" },
          { key: "batch", label: "Batch" },
          {
            key: "overallPercentage",
            label: "Attendance %",
            render: (row) => `${row.overallPercentage}%`
          },
          {
            key: "status",
            label: "Latest Status",
            render: (row) => createStatusBadge(row.status)
          }
        ],
        rows,
        pageSize: 8,
        searchPlaceholder: "Search by name, roll number, or ID...",
        emptyMessage: "No students found in the selected class."
      });
    } else {
      table.updateRows(rows);
    }
  };

  classSelect.addEventListener("change", (e) => renderRoster(e.target.value));
  renderRoster(MOCK_TEACHER_DATA.classes[0]?.value);
}

/* ==========================================================================
   Teacher Reports
   ========================================================================== */

function filterTeacherReports(rows, filters) {
  return rows.filter((r) => {
    if (filters.dateFrom && r.date < filters.dateFrom) return false;
    if (filters.dateTo && r.date > filters.dateTo) return false;
    if (filters.month && r.month !== filters.month) return false;
    if (filters.semester && r.semester !== filters.semester) return false;
    if (filters.subject && r.subjectCode !== filters.subject) return false;
    return true;
  });
}

function initReports() {
  const statsHost = document.getElementById("teacherReportStatsRow");
  const filterHost = document.getElementById("teacherReportFilters");
  const tableHost = document.getElementById("teacherReportTable");
  const printBtn = document.getElementById("teacherPrintReportBtn");
  const downloadBtn = document.getElementById("teacherDownloadReportBtn");
  if (!filterHost || !tableHost) return;

  let currentRows = [...MOCK_TEACHER_DATA.reportRecords];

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

  const table = createDataTable({
    container: tableHost,
    columns: [
      { key: "date", label: "Date" },
      { key: "subjectCode", label: "Code" },
      { key: "subject", label: "Subject" },
      { key: "classId", label: "Batch" },
      { key: "total", label: "Total" },
      { key: "present", label: "Present" },
      { key: "absent", label: "Absent" },
      {
        key: "sessionState",
        label: "Session State",
        render: (row) => row.sessionState === "Not Conducted"
          ? createStatusBadge("not-conducted")
          : createStatusBadge("present")
      },
      {
        key: "percentage",
        label: "Attendance %",
        render: (row) => (typeof row.percentage === "number" ? `${row.percentage}%` : "Excluded")
      }
    ],
    rows: currentRows,
    pageSize: 8,
    searchPlaceholder: "Search subject or batch...",
    emptyMessage: "No session reports match the selected filters."
  });

  renderSummaryCards(currentRows);

  createFilterBar({
    container: filterHost,
    semesters: MOCK_TEACHER_DATA.semesters,
    subjects: MOCK_TEACHER_DATA.subjects,
    onChange: (values) => {
      currentRows = filterTeacherReports(MOCK_TEACHER_DATA.reportRecords, values);
      table.updateRows(currentRows);
      renderSummaryCards(currentRows);
    }
  });

  printBtn?.addEventListener("click", () => window.print());

  downloadBtn?.addEventListener("click", () => {
    const header = ["Date", "Code", "Subject", "Batch", "Total", "Present", "Absent", "Session State", "Percentage"];
    const lines = currentRows.map((r) => [
      r.date,
      r.subjectCode,
      `"${r.subject}"`,
      r.classId,
      r.total,
      r.present,
      r.absent,
      r.sessionState,
      typeof r.percentage === "number" ? `${r.percentage}%` : "Excluded"
    ].join(","));
    const csv = [header.join(","), ...lines].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "teacher-class-attendance-report.csv";
    a.click();
    URL.revokeObjectURL(url);
    showToast({ message: "Class attendance CSV downloaded.", type: "success" });
  });
}

/* ==========================================================================
   Teacher Profile
   ========================================================================== */

function initProfile() {
  const { profile } = MOCK_TEACHER_DATA;
  const form = document.getElementById("teacherProfileForm");
  if (!form) return;

  const setVal = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.value = val || "";
  };

  setVal("teacherProfileId", profile.id);
  setVal("teacherEmployeeCode", profile.employeeCode);
  setVal("teacherProfileName", profile.name);
  setVal("teacherProfileDepartment", `${profile.department} • ${profile.designation}`);
  setVal("teacherAssignedSubjects", profile.assignedSubjects);
  setVal("teacherProfileEmail", profile.email);
  setVal("teacherProfilePhone", profile.phone);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(form)) return;

    const submitBtn = form.querySelector('button[type="submit"]');
    setFormPending(submitBtn, true, "Updating...");

    try {
      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/teacher/profile", {
          method: "PUT",
          body: JSON.stringify({
            email: document.getElementById("teacherProfileEmail").value.trim(),
            phone: document.getElementById("teacherProfilePhone").value.trim()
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
  if (role !== "teacher") return;

  if (page === "dashboard") initDashboard();
  if (page === "timetable") initTimetable();
  if (page === "take-attendance") initTakeAttendance();
  if (page === "students") initStudents();
  if (page === "reports") initReports();
  if (page === "profile") initProfile();
});
