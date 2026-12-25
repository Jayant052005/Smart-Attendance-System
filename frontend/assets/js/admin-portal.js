/**
 * Super Admin Portal Module
 * Powers dashboard, trend charts, student/teacher/class/subject/semester CRUD,
 * teacher assignments, timetable, holidays/exceptions, institution reports, and settings
 * through the unified frontend data-service boundary.
 */

import { APP_CONFIG } from "./config.js";
import {
  createAdminAssignment,
  deleteAdminAssignment,
  deleteAdminHoliday,
  deleteAdminTimetableSlot,
  exportAdminReport,
  exportAdminStudents,
  getAdminClassesAndAssignments,
  getAdminClassStudents,
  getAdminDashboard,
  getAdminHolidays,
  getAdminReports,
  getAdminSettings,
  getAdminStudents,
  getAdminSubjectsAndSemesters,
  getAdminTeachers,
  getAdminTimetable,
  saveAdminClass,
  saveAdminDepartment,
  saveAdminHoliday,
  saveAdminProgram,
  saveAdminSemester,
  saveAdminSettings,
  saveAdminStudent,
  saveAdminSubject,
  saveAdminTeacher,
  saveAdminTimetableSlot,
  saveAdminWeekendPolicy,
  setAdminClassStatus,
  setAdminDepartmentStatus,
  setAdminProgramStatus,
  setAdminSemesterStatus,
  setAdminStudentStatus,
  setAdminSubjectStatus,
  setAdminTeacherStatus
} from "./data-service.js";
import { handleApiError } from "./api.js";
import { createStatCard, createStatusBadge, createProgressRing } from "./components/cards.js";
import { createDataTable } from "./components/data-table.js";
import { createFilterBar } from "./components/filters.js";
import { renderEmptyState, renderErrorState, renderLoadingState, showConfirmModal, showToast } from "./components/feedback.js";
import { validateRequiredFields, validateFieldFormats, validateTimeRange, showFieldError, clearFieldErrors, setFormPending, focusFirstInvalidField } from "./forms.js";
import { CHART_COLORS, renderTrendChart } from "./charts.js";

function createEl(tag, className = "", text = null) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== null) el.textContent = text;
  return el;
}

function notifyInvalidForm(form) {
  const message = focusFirstInvalidField(form);
  if (message) showToast({ title: "Check Form Fields", message, type: "warning" });
}

function createRecordStatusBadge(status) {
  const isActive = String(status).toLowerCase() === "active";
  const badge = createEl("span", `sc-badge ${isActive ? "sc-badge-present" : "sc-badge-not-marked"}`);
  const icon = createEl("i", `bi ${isActive ? "bi-check-circle-fill" : "bi-pause-circle"}`);
  icon.setAttribute("aria-hidden", "true");
  badge.append(icon, document.createTextNode(status));
  return badge;
}

function createActivityBadge(act) {
  const status = String(act?.status || "").toLowerCase();
  const title = String(act?.title || "").toLowerCase();
  if (status === "not-conducted") return createStatusBadge("not-conducted");
  const isHoliday = status === "cancelled" || title.includes("holiday");
  const label = act?.badgeLabel || (isHoliday ? "Holiday" : title.includes("enrolled") ? "Enrolled" : "Updated");
  const badgeClass = isHoliday ? "sc-badge-cancelled" : "sc-badge-present";
  const iconClass = isHoliday ? "bi-calendar-x" : "bi-check-circle-fill";
  const badge = createEl("span", `sc-badge ${badgeClass}`);
  const icon = createEl("i", `bi ${iconClass}`);
  icon.setAttribute("aria-hidden", "true");
  badge.append(icon, document.createTextNode(label));
  return badge;
}

function createActionButtons(buttons) {
  const wrap = createEl("div", "d-flex flex-wrap gap-1");
  buttons.forEach(({ label, variant = "outline-secondary", onClick }) => {
    const btn = createEl("button", `btn btn-sm btn-${variant}`, label);
    btn.type = "button";
    btn.addEventListener("click", onClick);
    wrap.appendChild(btn);
  });
  return wrap;
}

function populateSelect(selectEl, items, placeholder, getValue, getLabel, selectedValue = "") {
  if (!selectEl) return;
  const opts = [];
  if (placeholder !== null) {
    const first = createEl("option", "", placeholder);
    first.value = "";
    opts.push(first);
  }
  items.forEach((item) => {
    const opt = createEl("option", "", getLabel(item));
    opt.value = getValue(item);
    opts.push(opt);
  });
  selectEl.replaceChildren(...opts);
  if (selectedValue !== "" && selectedValue !== null && selectedValue !== undefined) {
    const target = String(selectedValue);
    if (items.some((item) => String(getValue(item)) === target)) {
      selectEl.value = target;
    }
  }
}

/* ==========================================================================
   Super Admin Dashboard
   ========================================================================== */

async function initDashboard() {
  const welcomeName = document.getElementById("adminWelcomeName");
  const welcomeMeta = document.getElementById("adminWelcomeMeta");
  const statsHost = document.getElementById("adminStatsRow");
  const ringHost = document.getElementById("adminAttendanceOverview");
  const chartHost = document.getElementById("adminTrendChart");
  const rangeSelect = document.getElementById("adminTrendRangeSelect");
  const activityHost = document.getElementById("adminRecentActivity");

  let activeChart = null;

  const load = async (rangeKey = "7d") => {
    renderLoadingState(ringHost, 3);
    renderLoadingState(activityHost, 3);
    try {
      const data = await getAdminDashboard(rangeKey);
      const user = data.user || {};
      const summary = data.summary || {};
      const overviewBreakdown = data.overviewBreakdown || {};
      const rawTrend = data.trend;
      const trend = Array.isArray(rawTrend)
        ? { labels: rawTrend.map((t) => t.date), attendance: rawTrend.map((t) => t.percentage ?? 0) }
        : (rawTrend || { labels: [], attendance: [] });
      const recentActivity = data.recentActivity || [];
      const overallPct = summary.overallAttendance ?? summary.overallAttendancePct ?? 0;
      const totalClassesCount = summary.totalClasses ?? summary.activeClasses ?? 0;

      if (welcomeName) welcomeName.textContent = `Welcome, ${user.name || "Super Admin"}`;
      if (welcomeMeta) {
        welcomeMeta.textContent = `${user.title || "Administrator"} • ${APP_CONFIG.institutionName} • Timezone: ${APP_CONFIG.timezone}`;
      }

      if (statsHost) {
        const cards = [
          { label: "Total Students", value: summary.totalStudents ?? 0, icon: "bi-mortarboard", accent: "primary" },
          { label: "Total Teachers", value: summary.totalTeachers ?? 0, icon: "bi-person-badge", accent: "teal" },
          { label: "Overall Attendance", value: `${overallPct}%`, icon: "bi-percent", accent: "present" },
          { label: "Total Classes", value: totalClassesCount, icon: "bi-diagram-3", accent: "purple" }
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
            percentage: overallPct,
            caption: "Institution",
            breakdown: [
              { key: "present", label: "Present", count: overviewBreakdown.present ?? 0 },
              { key: "absent", label: "Absent", count: overviewBreakdown.absent ?? 0 },
              { key: "not-marked", label: "Not Marked", count: overviewBreakdown.notMarked ?? 0 }
            ]
          })
        );
      }

      if (chartHost) {
        if (activeChart && typeof activeChart.destroy === "function") {
          activeChart.destroy();
          activeChart = null;
        }
        activeChart = renderTrendChart({
          container: chartHost,
          type: "line",
          labels: trend.labels || [],
          datasets: [
            {
              label: "Attendance %",
              data: trend.attendance || [],
              borderColor: CHART_COLORS.primary,
              backgroundColor: "rgba(23, 105, 232, 0.14)",
              fill: true,
              tension: 0.3
            }
          ],
          ariaLabel: `Institutional attendance trend (${rangeKey})`
        });
      }

      if (activityHost) {
        if (!recentActivity.length) {
          renderEmptyState(activityHost, "No recent institutional activity.", "bi-clock-history");
        } else {
          const frag = document.createDocumentFragment();
          recentActivity.forEach((act) => {
            const row = createEl("div", "sc-list-item");
            const left = createEl("div");
            left.append(
              createEl("div", "fw-medium", act.title),
              createEl("div", "sc-label-muted", act.timestamp)
            );
            row.append(left, createActivityBadge(act));
            frag.appendChild(row);
          });
          activityHost.replaceChildren(frag);
        }
      }
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Dashboard" });
      renderErrorState(activityHost, err.message, () => load(rangeSelect?.value || "7d"));
      renderEmptyState(ringHost, "Overview unavailable.", "bi-exclamation-circle");
    }
  };

  rangeSelect?.addEventListener("change", (e) => load(e.target.value));
  await load("7d");
}

/* ==========================================================================
   Student Management (Registration, Auto-Classification, Filtering, Transfer, Export)
   ========================================================================== */

function buildAutoClassId(program, semesterId, section, existingClasses) {
  const progCode = String(program || "CLS")
    .replace(/^B\.?Tech\s*/i, "")
    .replace(/[^A-Za-z0-9]/g, "")
    .toUpperCase()
    .slice(0, 4) || "CLS";
  const semNum = String(semesterId || "").replace(/[^0-9]/g, "") || "1";
  const secCode = String(section || "A").replace(/^Section\s*/i, "").trim().toUpperCase().slice(0, 2) || "A";
  const base = `${progCode}-${semNum}-${secCode}`;
  if (!existingClasses.some((c) => String(c.id ?? "").toLowerCase() === base.toLowerCase())) return base;
  return `${base}-${existingClasses.length + 1}`;
}

function classifyStudentRecord(details, classesList, semestersList) {
  const semObj = semestersList.find((s) => String(s.id) === String(details.semester));
  const semesterLabel = semObj ? semObj.name : details.semester;
  const norm = (v) => String(v || "").trim().toLowerCase();
  const normSec = (v) => norm(v).replace(/^section\s+/, "");

  let matched = classesList.find(
    (c) =>
      norm(c.programme) === norm(details.program) &&
      (norm(c.semester) === norm(details.semester) || norm(c.semesterLabel) === norm(semesterLabel)) &&
      normSec(c.section) === normSec(details.section)
  );

  let createdClass = null;
  if (!matched) {
    const autoId = buildAutoClassId(details.program, details.semester, details.section, classesList);
    const className = `${details.program} • ${semesterLabel} • ${details.section}`;
    matched = {
      id: autoId,
      batch: autoId,
      className,
      department: details.department,
      programme: details.program,
      semester: details.semester,
      semesterLabel,
      section: details.section,
      academicSession: details.academicSession,
      capacity: 60,
      status: "Active"
    };
    createdClass = matched;
  }

  return {
    classId: matched.id,
    className: matched.className || `${matched.programme} • ${semesterLabel} • ${details.section}`,
    semesterLabel,
    createdClass
  };
}

async function initStudents() {
  const form = document.getElementById("adminStudentForm");
  const tableHost = document.getElementById("adminStudentsTable");
  if (!form || !tableHost) return;

  const editIdInput = document.getElementById("studentEditId");
  const nameInput = document.getElementById("studentNameInput");
  const rollInput = document.getElementById("studentRollInput");
  const emailInput = document.getElementById("studentEmailInput");
  const phoneInput = document.getElementById("studentPhoneInput");
  const departmentInput = document.getElementById("studentDepartmentInput");
  const programInput = document.getElementById("studentProgramInput");
  const semesterInput = document.getElementById("studentSemesterInput");
  const sectionInput = document.getElementById("studentSectionInput");
  const sessionInput = document.getElementById("studentSessionInput");
  const admissionDateInput = document.getElementById("studentAdmissionDateInput");
  const statusInput = document.getElementById("studentStatusInput");
  const classificationPreview = document.getElementById("studentClassificationPreview");
  const heading = document.getElementById("studentFormHeading");
  const cancelBtn = document.getElementById("cancelStudentEditBtn");
  const resetBtn = document.getElementById("addStudentResetBtn");
  const saveBtn = document.getElementById("saveStudentBtn");

  const classWiseHost = document.getElementById("adminClassWiseSummary");
  const filterDepartment = document.getElementById("studentFilterDepartment");
  const filterProgram = document.getElementById("studentFilterProgram");
  const filterSemester = document.getElementById("studentFilterSemester");
  const filterClass = document.getElementById("studentFilterClass");
  const filterSection = document.getElementById("studentFilterSection");
  const filterResetBtn = document.getElementById("studentFilterResetBtn");
  const printBtn = document.getElementById("adminPrintStudentsBtn");
  const downloadBtn = document.getElementById("adminDownloadStudentsBtn");

  const transferModalEl = document.getElementById("studentTransferModal");
  const transferForm = document.getElementById("studentTransferForm");
  const transferStudentMeta = document.getElementById("transferStudentMeta");
  const transferCurrentClass = document.getElementById("transferCurrentClass");
  const transferTargetSelect = document.getElementById("transferTargetClassSelect");
  const transferReasonInput = document.getElementById("transferReasonInput");
  const confirmTransferBtn = document.getElementById("confirmTransferBtn");

  let students = [];
  let classes = [];
  let semesters = [];
  let departments = [];
  let departmentCatalog = [];
  let programmes = [];
  let sections = [];
  let academicSessions = [];
  let visibleRows = [];
  let table = null;
  let transferringStudent = null;

  const updateClassificationPreview = () => {
    if (!classificationPreview) return;
    const dept = departmentInput?.value || "";
    const prog = programInput?.value || "";
    const sem = semesterInput?.value || "";
    const sec = sectionInput?.value || "";
    if (!dept || !prog || !sem || !sec) {
      classificationPreview.className = "alert alert-info mt-3 mb-0";
      classificationPreview.textContent =
        "Automatic Classification: Select Department, Course / Program, Semester, and Section in any order to assign the student's class.";
      return;
    }
    const result = classifyStudentRecord(
      { department: dept, program: prog, semester: sem, section: sec, academicSession: sessionInput?.value || "2026-27" },
      classes,
      semesters
    );
    classificationPreview.className = "alert alert-success mt-3 mb-0";
    classificationPreview.textContent = result.createdClass
      ? `Auto-classified Class (New Batch ${result.classId}): ${result.className}`
      : `Auto-classified Class (${result.classId}): ${result.className}`;
  };

  const syncStudentDepartmentOptions = (selectEl, selectedProgramName, placeholder) => {
    if (!selectEl) return;
    const prevVal = selectEl.value;
    let filteredDepts = departments;
    if (selectedProgramName && departmentCatalog.length) {
      const matching = departmentCatalog
        .filter((d) => !d.programName || d.programName === selectedProgramName)
        .map((d) => d.name);
      if (matching.length > 0 || departmentCatalog.some((d) => d.programName)) {
        filteredDepts = matching;
      }
    }
    populateSelect(selectEl, filteredDepts, placeholder, (d) => d, (d) => d);
    if (prevVal && filteredDepts.includes(prevVal)) {
      selectEl.value = prevVal;
    }
  };

  const syncStudentSemesterOptions = (selectEl, selectedProgramName, selectedDeptName, placeholder, activeOnly = false) => {
    if (!selectEl) return;
    const prevVal = selectEl.value;
    let list = activeOnly ? semesters.filter((s) => s.status !== "Inactive") : [...semesters];
    if (selectedProgramName) {
      list = list.filter((s) => s.programName === selectedProgramName);
    }
    if (selectedDeptName) {
      list = list.filter((s) => s.departmentName === selectedDeptName);
    }
    const formatSemLabel = (s) => {
      if (!selectedDeptName && (s.departmentName || s.programName)) {
        const ctx = [s.programName, s.departmentName].filter(Boolean).join(" / ");
        return `${s.name} (${ctx})`;
      }
      return s.name;
    };
    populateSelect(selectEl, list, placeholder, (s) => s.id, formatSemLabel);
    if (prevVal && list.some((s) => String(s.id) === String(prevVal))) {
      selectEl.value = prevVal;
    }
  };

  const syncClassFilterOptions = () => {
    if (!filterClass) return;
    const prevVal = filterClass.value;
    const selProg = filterProgram?.value || "";
    const selDept = filterDepartment?.value || "";
    const selSem = filterSemester?.value || "";
    let filtered = classes;
    if (selProg) filtered = filtered.filter((c) => c.programme === selProg);
    if (selDept) filtered = filtered.filter((c) => c.department === selDept);
    if (selSem) filtered = filtered.filter((c) => String(c.termId ?? c.semester) === String(selSem));
    populateSelect(
      filterClass,
      filtered,
      "All Classes",
      (c) => c.id,
      (c) => `${c.name || c.batch}${c.department ? ` — ${c.department}` : ""} (${c.semesterLabel || c.semester})`
    );
    if (prevVal && filtered.some((c) => String(c.id) === String(prevVal))) {
      filterClass.value = prevVal;
    }
  };

  const getFilteredStudents = () => students.filter((s) => {
    const normSec = (v) => String(v || "").trim().toLowerCase().replace(/^section\s+/, "");
    if (filterDepartment?.value && s.department !== filterDepartment.value) return false;
    if (filterProgram?.value && s.program !== filterProgram.value) return false;
    if (filterSemester?.value && String(s.termId ?? s.semester) !== String(filterSemester.value) && s.semester !== filterSemester.value) return false;
    if (filterClass?.value && String(s.classId) !== String(filterClass.value)) return false;
    if (filterSection?.value && normSec(s.section) !== normSec(filterSection.value)) return false;
    return true;
  });

  const renderClassWiseSummary = () => {
    if (!classWiseHost) return;
    const countsByClass = new Map();
    students.forEach((s) => {
      const key = String(s.classId || "");
      const entry = countsByClass.get(key) || { total: 0, active: 0 };
      entry.total += 1;
      if (String(s.status).toLowerCase() === "active") entry.active += 1;
      countsByClass.set(key, entry);
    });

    const activeClassFilter = filterClass?.value || "";
    const frag = document.createDocumentFragment();

    const allCard = createEl("button", `sc-class-card${activeClassFilter === "" ? " active" : ""}`);
    allCard.type = "button";
    allCard.setAttribute("aria-pressed", String(activeClassFilter === ""));
    allCard.append(
      createEl("div", "fw-semibold", "All Classes"),
      createEl("div", "sc-label-muted", "Institution-wide student directory"),
      createEl("div", "fw-bold text-primary mt-1", `${students.length} student${students.length === 1 ? "" : "s"}`)
    );
    allCard.addEventListener("click", () => {
      if (filterClass) filterClass.value = "";
      renderClassWiseSummary();
      renderTable();
    });
    frag.appendChild(allCard);

    classes.forEach((cls) => {
      const counts = countsByClass.get(String(cls.id)) || { total: 0, active: 0 };
      const isSelected = String(activeClassFilter) === String(cls.id);
      const card = createEl("button", `sc-class-card${isSelected ? " active" : ""}`);
      card.type = "button";
      card.setAttribute("aria-pressed", String(isSelected));

      const top = createEl("div", "d-flex justify-content-between align-items-start gap-2");
      top.append(
        createEl("span", "fw-semibold", cls.batch),
        createRecordStatusBadge(cls.status)
      );
      const label = createEl("div", "sc-label-muted", cls.className || `${cls.programme} • ${cls.semesterLabel || cls.semester}`);
      const dept = createEl("div", "sc-label-muted", cls.department || "");
      const countLine = createEl(
        "div",
        "fw-bold text-primary mt-1",
        `${counts.total} student${counts.total === 1 ? "" : "s"} (${counts.active} active)`
      );
      card.append(top, label, dept, countLine);
      card.addEventListener("click", () => {
        if (filterClass) filterClass.value = String(cls.id);
        renderClassWiseSummary();
        renderTable();
      });
      frag.appendChild(card);
    });

    classWiseHost.replaceChildren(frag);
  };

  const resetForm = () => {
    form.reset();
    editIdInput.value = "";
    heading.textContent = "Register Student";
    cancelBtn.classList.add("d-none");
    clearFieldErrors(form);
    updateClassificationPreview();
  };

  const openTransferModal = (student) => {
    if (!transferModalEl || !window.bootstrap?.Modal) return;
    transferringStudent = student;
    if (transferStudentMeta) transferStudentMeta.textContent = `${student.name} (${student.rollNumber})`;
    if (transferCurrentClass) {
      const currCls = classes.find((c) => String(c.id) === String(student.classId));
      transferCurrentClass.textContent = currCls?.className || student.className || student.classId;
    }
    const destinations = classes.filter((c) => String(c.status).toLowerCase() === "active" && String(c.id) !== String(student.classId));
    populateSelect(
      transferTargetSelect,
      destinations,
      destinations.length ? "Select destination class..." : "No other active classes available",
      (c) => c.id,
      (c) => `${c.batch} — ${c.className || `${c.programme} (${c.semesterLabel || c.semester})`}`
    );
    if (transferReasonInput) transferReasonInput.value = "";
    clearFieldErrors(transferForm);
    transferModalEl.inert = false;
    window.bootstrap.Modal.getOrCreateInstance(transferModalEl).show();
  };

  const renderTable = () => {
    const filteredStudents = getFilteredStudents();
    const columns = [
      { key: "rollNumber", label: "Roll No" },
      { key: "name", label: "Full Name" },
      {
        key: "email",
        label: "Contact",
        render: (row) => {
          const wrap = createEl("div");
          wrap.append(
            createEl("div", "", row.email),
            createEl("div", "sc-label-muted", row.phone || "—")
          );
          return wrap;
        }
      },
      {
        key: "program",
        label: "Department / Program",
        render: (row) => {
          const wrap = createEl("div");
          wrap.append(
            createEl("div", "fw-medium", row.program || "—"),
            createEl("div", "sc-label-muted", row.department || "—")
          );
          return wrap;
        }
      },
      {
        key: "semesterLabel",
        label: "Semester / Section",
        render: (row) => `${row.semesterLabel || row.semester || "—"} • ${row.section || "—"}`
      },
      { key: "classId", label: "Class" },
      {
        key: "status",
        label: "Status",
        render: (row) => createRecordStatusBadge(row.status)
      },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              editIdInput.value = row.id;
              nameInput.value = row.name || "";
              rollInput.value = row.rollNumber || "";
              emailInput.value = row.email || "";
              if (phoneInput) phoneInput.value = row.phone || "";
              if (programInput) programInput.value = row.program || "";
              syncStudentDepartmentOptions(departmentInput, programInput?.value || "", "Select department...");
              if (departmentInput) departmentInput.value = row.department || "";
              syncStudentSemesterOptions(semesterInput, programInput?.value || "", departmentInput?.value || "", "Select semester...", true);
              if (semesterInput) semesterInput.value = row.termId || row.semester || "";
              if (sectionInput) sectionInput.value = row.section || "";
              if (sessionInput) sessionInput.value = row.academicSession || row.academicYear || "";
              if (admissionDateInput) admissionDateInput.value = row.admissionDate || "";
              statusInput.value = String(row.status).toLowerCase() === "inactive" ? "Inactive" : "Active";
              heading.textContent = `Edit Student (${row.rollNumber})`;
              cancelBtn.classList.remove("d-none");
              clearFieldErrors(form);
              updateClassificationPreview();
              nameInput.focus();
            }
          },
          {
            label: "Transfer",
            variant: "outline-secondary",
            onClick: () => openTransferModal(row)
          },
          {
            label: String(row.status).toLowerCase() === "active" ? "Deactivate" : "Activate",
            variant: String(row.status).toLowerCase() === "active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = String(row.status).toLowerCase() === "active" ? "Inactive" : "Active";
              const confirmed = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Student`,
                message: `Set ${row.name} (${row.rollNumber}) status to ${nextStatus}?`,
                confirmText: nextStatus === "Inactive" ? "Deactivate" : "Activate",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!confirmed) return;
              try {
                await setAdminStudentStatus(row.id, nextStatus);
                row.status = nextStatus;
                renderClassWiseSummary();
                renderTable();
                showToast({ message: `${row.rollNumber} marked ${nextStatus}.`, type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Status Update Failed" });
              }
            }
          }
        ])
      }
    ];

    if (!table) {
      table = createDataTable({
        container: tableHost,
        columns,
        rows: filteredStudents,
        pageSize: 8,
        searchPlaceholder: "Search by name, roll no, ID, email, or class...",
        emptyMessage: "No students match the selected filters.",
        onFilterChange: (rows) => {
          visibleRows = rows;
          if (downloadBtn) downloadBtn.disabled = rows.length === 0;
        }
      });
    } else {
      table.updateRows(filteredStudents);
    }
  };

  const load = async () => {
    if (!table) renderLoadingState(tableHost, 4);
    try {
      const data = await getAdminStudents();
      students = (data.items || []).map((s) => ({ ...s }));
      classes = (data.classes || []).map((c) => ({ ...c }));
      semesters = data.semesters || [];
      departmentCatalog = data.departmentCatalog || [];
      departments = data.departments?.length
        ? data.departments
        : [...new Set(classes.map((c) => c.department).filter(Boolean))];
      programmes = data.programmes?.length
        ? data.programmes
        : [...new Set(classes.map((c) => c.programme).filter(Boolean))];
      sections = data.sections?.length ? data.sections : ["Section A", "Section B", "Section C"];
      academicSessions = data.academicSessions?.length ? data.academicSessions : ["2026-27", "2025-26"];

      populateSelect(programInput, programmes, "Select course / program...", (p) => p, (p) => p);
      syncStudentDepartmentOptions(departmentInput, programInput?.value || "", "Select department...");
      syncStudentSemesterOptions(semesterInput, programInput?.value || "", departmentInput?.value || "", "Select semester...", true);
      populateSelect(sectionInput, sections, "Select section...", (s) => s, (s) => s);
      populateSelect(sessionInput, academicSessions, "Select session...", (y) => y, (y) => y);

      populateSelect(filterProgram, programmes, "All Programs", (p) => p, (p) => p);
      syncStudentDepartmentOptions(filterDepartment, filterProgram?.value || "", "All Departments");
      syncStudentSemesterOptions(filterSemester, filterProgram?.value || "", filterDepartment?.value || "", "All Semesters");
      syncClassFilterOptions();
      populateSelect(filterSection, sections, "All Sections", (s) => s, (s) => s);

      updateClassificationPreview();
      renderClassWiseSummary();
      renderTable();
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Students" });
      renderErrorState(tableHost, err.message, load);
      table = null;
    }
  };

  programInput?.addEventListener("change", () => {
    syncStudentDepartmentOptions(departmentInput, programInput.value, "Select department...");
    syncStudentSemesterOptions(semesterInput, programInput.value, departmentInput?.value || "", "Select semester...", true);
    updateClassificationPreview();
  });

  departmentInput?.addEventListener("change", () => {
    syncStudentSemesterOptions(semesterInput, programInput?.value || "", departmentInput.value, "Select semester...", true);
    updateClassificationPreview();
  });

  [semesterInput, sectionInput, sessionInput].forEach((el) => {
    el?.addEventListener("change", updateClassificationPreview);
  });

  filterProgram?.addEventListener("change", () => {
    syncStudentDepartmentOptions(filterDepartment, filterProgram.value, "All Departments");
    syncStudentSemesterOptions(filterSemester, filterProgram.value, filterDepartment?.value || "", "All Semesters");
    syncClassFilterOptions();
    renderClassWiseSummary();
    renderTable();
  });

  filterDepartment?.addEventListener("change", () => {
    syncStudentSemesterOptions(filterSemester, filterProgram?.value || "", filterDepartment.value, "All Semesters");
    syncClassFilterOptions();
    renderClassWiseSummary();
    renderTable();
  });

  filterSemester?.addEventListener("change", () => {
    syncClassFilterOptions();
    renderClassWiseSummary();
    renderTable();
  });

  [filterClass, filterSection].forEach((el) => {
    el?.addEventListener("change", () => {
      renderClassWiseSummary();
      renderTable();
    });
  });

  filterResetBtn?.addEventListener("click", () => {
    [filterProgram, filterDepartment, filterSemester, filterClass, filterSection].forEach((el) => {
      if (el) el.value = "";
    });
    syncStudentDepartmentOptions(filterDepartment, "", "All Departments");
    syncStudentSemesterOptions(filterSemester, "", "", "All Semesters");
    syncClassFilterOptions();
    table?.clearSearch();
    renderClassWiseSummary();
    renderTable();
  });

  printBtn?.addEventListener("click", () => window.print());

  downloadBtn?.addEventListener("click", async () => {
    if (!visibleRows.length) {
      showToast({ message: "No student records available to export.", type: "warning" });
      return;
    }
    setFormPending(downloadBtn, true, "Exporting...");
    try {
      await exportAdminStudents({}, visibleRows);
      showToast({ message: "Student directory CSV downloaded.", type: "success" });
    } catch (err) {
      handleApiError(err, { title: "Export Failed" });
    } finally {
      setFormPending(downloadBtn, false);
      if (downloadBtn) downloadBtn.disabled = visibleRows.length === 0;
    }
  });

  const hasStudentFormInput = () => Boolean(
    editIdInput.value
    || nameInput.value.trim()
    || rollInput.value.trim()
    || emailInput.value.trim()
    || phoneInput?.value.trim()
    || departmentInput?.value
    || programInput?.value
    || semesterInput?.value
    || admissionDateInput?.value
  );

  resetBtn?.addEventListener("click", async () => {
    if (hasStudentFormInput()) {
      const discard = await showConfirmModal({
        title: "Discard Last Student Details?",
        message: "Do you want to discard the last student information and add a new student?",
        confirmText: "Discard & Add New",
        variant: "warning"
      });
      if (!discard) return;
    }
    resetForm();
    nameInput.focus();
  });
  cancelBtn?.addEventListener("click", resetForm);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const requiredOk = validateRequiredFields(form);
    const formatsOk = validateFieldFormats(form);
    if (!requiredOk || !formatsOk) {
      notifyInvalidForm(form);
      return;
    }

    const rollNumber = rollInput.value.trim();
    const email = emailInput.value.trim();

    const dupRoll = students.some(
      (s) => String(s.id) !== String(editIdInput.value) && String(s.rollNumber || "").toLowerCase() === rollNumber.toLowerCase()
    );
    if (dupRoll) {
      showFieldError(rollInput, "A student with this roll number already exists.");
      notifyInvalidForm(form);
      return;
    }

    const dupEmail = students.some(
      (s) => String(s.id) !== String(editIdInput.value) && String(s.email || "").toLowerCase() === email.toLowerCase()
    );
    if (dupEmail) {
      showFieldError(emailInput, "A student with this email address already exists.");
      notifyInvalidForm(form);
      return;
    }

    const classification = classifyStudentRecord(
      {
        department: departmentInput.value,
        program: programInput.value,
        semester: semesterInput.value,
        section: sectionInput.value,
        academicSession: sessionInput.value
      },
      classes,
      semesters
    );

    setFormPending(saveBtn, true, "Saving...");
    try {
      const payload = {
        rollNumber,
        name: nameInput.value.trim(),
        email,
        phone: phoneInput.value.trim(),
        department: departmentInput.value,
        program: programInput.value,
        semester: semesterInput.value,
        semesterLabel: classification.semesterLabel,
        section: sectionInput.value,
        classId: classification.classId,
        className: classification.className,
        academicSession: sessionInput.value,
        admissionDate: admissionDateInput.value,
        status: statusInput.value
      };

      const res = await saveAdminStudent(editIdInput.value, payload);
      const saved = res?.item || { id: editIdInput.value || `STU-${Date.now()}`, ...payload };

      if (classification.createdClass && !classes.some((c) => c.id === classification.createdClass.id)) {
        classes.push(classification.createdClass);
        syncClassFilterOptions();
      }

      if (editIdInput.value) {
        const idx = students.findIndex((s) => String(s.id) === String(editIdInput.value));
        if (idx >= 0) students[idx] = { ...students[idx], ...saved };
        showToast({
          title: "Student Updated",
          message: `${payload.name} classified under ${saved.className || payload.classId}.`,
          type: "success"
        });
      } else {
        students.unshift(saved);
        showToast({
          title: "Student Registered & Classified",
          message: `${payload.name} auto-assigned to ${saved.className || payload.className}.`,
          type: "success"
        });
      }
      resetForm();
      if (!APP_CONFIG.useMockData) {
        await load();
      } else {
        renderClassWiseSummary();
        renderTable();
      }
    } catch (err) {
      handleApiError(err, {
        form,
        fieldMap: {
          rollNumber: "studentRollInput",
          name: "studentNameInput",
          email: "studentEmailInput",
          phone: "studentPhoneInput",
          department: "studentDepartmentInput",
          program: "studentProgramInput",
          semester: "studentSemesterInput",
          section: "studentSectionInput",
          academicSession: "studentSessionInput",
          admissionDate: "studentAdmissionDateInput"
        },
        title: "Save Failed"
      });
    } finally {
      setFormPending(saveBtn, false);
    }
  });

  transferModalEl?.addEventListener("hide.bs.modal", () => {
    transferModalEl.inert = true;
  });

  transferForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!transferringStudent) return;
    if (!validateRequiredFields(transferForm)) {
      notifyInvalidForm(transferForm);
      return;
    }

    const targetClass = classes.find((c) => String(c.id) === String(transferTargetSelect.value));
    if (!targetClass) return;

    setFormPending(confirmTransferBtn, true, "Transferring...");
    try {
      const updatedPayload = {
        ...transferringStudent,
        department: targetClass.department || transferringStudent.department,
        program: targetClass.programme || transferringStudent.program,
        semester: targetClass.semester || transferringStudent.semester,
        semesterLabel: targetClass.semesterLabel || transferringStudent.semesterLabel,
        section: targetClass.section || transferringStudent.section,
        classId: targetClass.id,
        className: targetClass.className || `${targetClass.programme} • ${targetClass.semesterLabel || targetClass.semester}`,
        transferReason: transferReasonInput?.value.trim() || ""
      };
      await saveAdminStudent(transferringStudent.id, updatedPayload);
      const idx = students.findIndex((s) => String(s.id) === String(transferringStudent.id));
      if (idx >= 0) students[idx] = { ...students[idx], ...updatedPayload };

      if (transferModalEl && window.bootstrap?.Modal) {
        transferModalEl.inert = true;
        window.bootstrap.Modal.getOrCreateInstance(transferModalEl).hide();
      }
      if (!APP_CONFIG.useMockData) {
        await load();
      } else {
        renderClassWiseSummary();
        renderTable();
      }
      showToast({
        title: "Student Transferred",
        message: `${transferringStudent.name} moved to ${targetClass.batch} (${targetClass.className || targetClass.programme}).`,
        type: "success"
      });
      transferringStudent = null;
    } catch (err) {
      handleApiError(err, { form: transferForm, title: "Transfer Failed" });
    } finally {
      setFormPending(confirmTransferBtn, false);
    }
  });

  await load();
}

/* ==========================================================================
   Teacher Management (List / Add / Edit / Deactivate)
   ========================================================================== */

async function initTeachers() {
  const form = document.getElementById("adminTeacherForm");
  const tableHost = document.getElementById("adminTeachersTable");
  if (!form || !tableHost) return;

  const editIdInput = document.getElementById("teacherEditId");
  const codeInput = document.getElementById("teacherCodeInput");
  const nameInput = document.getElementById("teacherNameInput");
  const emailInput = document.getElementById("teacherEmailInput");
  const deptInput = document.getElementById("teacherDeptInput");
  const desigInput = document.getElementById("teacherDesigInput");
  const statusInput = document.getElementById("teacherStatusInput");
  const heading = document.getElementById("teacherFormHeading");
  const cancelBtn = document.getElementById("cancelTeacherEditBtn");
  const resetBtn = document.getElementById("addTeacherResetBtn");
  const saveBtn = document.getElementById("saveTeacherBtn");

  let teachers = [];
  let table = null;
  const ttClassIdByLabel = new Map();
  const ttClassLabelById = new Map();

  const resetForm = () => {
    form.reset();
    editIdInput.value = "";
    heading.textContent = "Add Teacher";
    cancelBtn.classList.add("d-none");
    clearFieldErrors(form);
  };

  const renderTable = () => {
    const columns = [
      { key: "employeeCode", label: "Code" },
      { key: "name", label: "Full Name" },
      { key: "department", label: "Department" },
      { key: "designation", label: "Designation" },
      {
        key: "status",
        label: "Status",
        render: (row) => createRecordStatusBadge(row.status)
      },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              editIdInput.value = row.id;
              codeInput.value = row.employeeCode;
              nameInput.value = row.name;
              emailInput.value = row.email;
              deptInput.value = row.department;
              desigInput.value = row.designation;
              statusInput.value = row.status;
              heading.textContent = `Edit Teacher (${row.employeeCode})`;
              cancelBtn.classList.remove("d-none");
              clearFieldErrors(form);
              codeInput.focus();
            }
          },
          {
            label: row.status === "Active" ? "Deactivate" : "Activate",
            variant: row.status === "Active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = row.status === "Active" ? "Inactive" : "Active";
              const confirmed = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Teacher`,
                message: `Set ${row.name} (${row.employeeCode}) status to ${nextStatus}?`,
                confirmText: nextStatus === "Inactive" ? "Deactivate" : "Activate",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!confirmed) return;
              try {
                await setAdminTeacherStatus(row.id, nextStatus);
                row.status = nextStatus;
                renderTable();
                showToast({ message: `${row.name} marked ${nextStatus}.`, type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Status Update Failed" });
              }
            }
          }
        ])
      }
    ];

    if (!table) {
      table = createDataTable({
        container: tableHost,
        columns,
        rows: teachers,
        pageSize: 8,
        searchPlaceholder: "Search faculty name, code, or department...",
        emptyMessage: "No teachers registered."
      });
    } else {
      table.updateRows(teachers);
    }
  };

  const load = async () => {
    if (!table) renderLoadingState(tableHost, 4);
    try {
      const data = await getAdminTeachers();
      teachers = (data.items || []).map((t) => ({ ...t }));
      renderTable();
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Teachers" });
      renderErrorState(tableHost, err.message, load);
      table = null;
    }
  };

  resetBtn?.addEventListener("click", () => {
    resetForm();
    codeInput.focus();
  });
  cancelBtn?.addEventListener("click", resetForm);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const requiredOk = validateRequiredFields(form);
    const formatsOk = validateFieldFormats(form);
    if (!requiredOk || !formatsOk) {
      notifyInvalidForm(form);
      return;
    }

    const employeeCode = codeInput.value.trim();
    const dupCode = teachers.some(
      (t) => String(t.id) !== String(editIdInput.value) && String(t.employeeCode || "").toLowerCase() === employeeCode.toLowerCase()
    );
    if (dupCode) {
      showFieldError(codeInput, "A teacher with this employee code already exists.");
      notifyInvalidForm(form);
      return;
    }

    setFormPending(saveBtn, true, "Saving...");
    try {
      const payload = {
        employeeCode,
        name: nameInput.value.trim(),
        email: emailInput.value.trim(),
        department: deptInput.value.trim(),
        designation: desigInput.value.trim(),
        status: statusInput.value
      };

      const res = await saveAdminTeacher(editIdInput.value, payload);
      const saved = res?.item || { id: editIdInput.value || `TCH-${Date.now()}`, ...payload };

      if (editIdInput.value) {
        const idx = teachers.findIndex((t) => t.id === editIdInput.value);
        if (idx >= 0) teachers[idx] = { ...teachers[idx], ...saved };
        showToast({ title: "Teacher Updated", message: `${payload.name} updated.`, type: "success" });
      } else {
        teachers.unshift(saved);
        showToast({ title: "Teacher Added", message: `${payload.name} added.`, type: "success" });
      }
      resetForm();
      renderTable();
    } catch (err) {
      handleApiError(err, {
        form,
        fieldMap: { employeeCode: "teacherCodeInput", name: "teacherNameInput", email: "teacherEmailInput", department: "teacherDeptInput", designation: "teacherDesigInput" },
        title: "Save Failed"
      });
    } finally {
      setFormPending(saveBtn, false);
    }
  });

  await load();
}

/* ==========================================================================
   Classes, Batches & Teacher/Class/Subject Assignments
   ========================================================================== */

async function initClassesAndAssignments() {
  const classForm = document.getElementById("adminClassForm");
  const classesTableHost = document.getElementById("adminClassesTable");
  const assignForm = document.getElementById("adminAssignmentForm");
  const assignTableHost = document.getElementById("adminAssignmentsTable");
  const classStudentsTabBtn = document.getElementById("tab-class-students-mgmt");
  const classStudentsSearch = document.getElementById("classStudentsSearch");
  const classStudentsSelect = document.getElementById("classStudentsSelect");
  const classStudentsSummary = document.getElementById("classStudentsSummary");
  const classStudentsTableHost = document.getElementById("adminClassStudentsTable");
  if (!classForm || !classesTableHost) return;

  const classEditId = document.getElementById("classEditId");
  const classNameInput = document.getElementById("classNameInput");
  const programmeInput = document.getElementById("classProgrammeInput");
  const departmentInput = document.getElementById("classDepartmentInput");
  const semesterInput = document.getElementById("classSemesterInput");
  const sectionInput = document.getElementById("classSectionInput");
  const batchInput = document.getElementById("classBatchInput");
  const capacityInput = document.getElementById("classCapacityInput");
  const classHeading = document.getElementById("classFormHeading");
  const cancelClassBtn = document.getElementById("cancelClassEditBtn");
  const saveClassBtn = document.getElementById("saveClassBtn");

  const assignTeacherSelect = document.getElementById("assignTeacherSelect");
  const assignClassSelect = document.getElementById("assignClassSelect");
  const assignSubjectSelect = document.getElementById("assignSubjectSelect");
  const saveAssignmentBtn = document.getElementById("saveAssignmentBtn");

  let classes = [];
  let departments = [];
  let programs = [];
  let semesters = [];
  let teachers = [];
  let subjects = [];
  let assignments = [];
  let classesTable = null;
  let assignTable = null;
  let classStudentsTable = null;
  let syncClassStudentsSelectOptions = () => {};

  const syncClassDepartmentOptions = (preserveValue = "") => {
    if (!departmentInput) return;
    const selectedProgName = programmeInput?.value || "";
    const progObj = programs.find((p) => p.name === selectedProgName || String(p.id) === String(selectedProgName));
    const activeDepts = departments.filter((d) => String(d.status).toLowerCase() !== "inactive");
    const filteredDepts = progObj
      ? activeDepts.filter((d) => String(d.programId) === String(progObj.id) || String(d.id) === String(progObj.departmentId))
      : activeDepts;
    const list = filteredDepts.length ? filteredDepts : activeDepts;
    populateSelect(departmentInput, list, "Select department...", (d) => d.id, (d) => d.name);
    if (preserveValue && list.some((d) => String(d.id) === String(preserveValue))) {
      departmentInput.value = String(preserveValue);
    }
  };

  const syncClassSemesterOptions = (preserveValue = "") => {
    if (!semesterInput) return;
    const selectedProgName = programmeInput?.value || "";
    const progObj = programs.find((p) => p.name === selectedProgName || String(p.id) === String(selectedProgName));
    const selectedDeptId = departmentInput?.value || "";
    const activeSems = semesters.filter((s) => String(s.status).toLowerCase() !== "inactive");
    let filtered = activeSems;
    if (progObj && selectedDeptId) {
      filtered = activeSems.filter(
        (s) => String(s.programId) === String(progObj.id) && String(s.departmentId) === String(selectedDeptId)
      );
    } else if (progObj) {
      filtered = activeSems.filter((s) => String(s.programId) === String(progObj.id));
    }
    const list = filtered.length ? filtered : activeSems;
    populateSelect(
      semesterInput,
      list,
      "Select semester...",
      (s) => s.id,
      (s) => (s.academicYear ? `${s.name} (${s.academicYear})` : s.name)
    );
    if (preserveValue && list.some((s) => String(s.id) === String(preserveValue))) {
      semesterInput.value = String(preserveValue);
    }
  };

  const getSelectedAssignTeacher = () => teachers.find((t) => String(t.id) === String(assignTeacherSelect?.value || ""));

  const matchesTeacherDept = (deptId, deptName, teacher) => {
    if (!teacher || (!teacher.departmentId && !teacher.department)) return true;
    if (teacher.departmentId && deptId) return String(deptId) === String(teacher.departmentId);
    if (teacher.department && deptName) {
      return String(deptName).trim().toLowerCase() === String(teacher.department).trim().toLowerCase();
    }
    return false;
  };

  const syncAssignSubjectOptions = () => {
    if (!assignSubjectSelect) return;
    const teacher = getSelectedAssignTeacher();
    const selectedClass = classes.find((c) => String(c.id) === String(assignClassSelect?.value || ""));
    const activeSubjects = subjects.filter((s) => String(s.status).toLowerCase() !== "inactive");
    const deptSubjects = activeSubjects.filter((s) => matchesTeacherDept(s.departmentId, s.departmentName, teacher));
    let filtered = deptSubjects;
    if (selectedClass) {
      const byTerm = deptSubjects.filter((s) => String(s.termId) === String(selectedClass.termId));
      const byProgram = deptSubjects.filter((s) => String(s.programId) === String(selectedClass.programId));
      filtered = byTerm.length ? byTerm : (byProgram.length ? byProgram : deptSubjects);
    }
    const placeholder = filtered.length ? "Select subject..." : "No matching subjects for this teacher/class";
    populateSelect(assignSubjectSelect, filtered, placeholder, (s) => s.code, (s) => `${s.code} — ${s.name}`);
  };

  const syncClassDropdown = () => {
    const teacher = getSelectedAssignTeacher();
    const activeClasses = classes.filter((c) => c.status === "Active");
    const deptClasses = activeClasses.filter((c) => matchesTeacherDept(c.departmentId, c.department, teacher));
    const placeholder = deptClasses.length ? "Select class..." : "No active classes for this teacher's department";
    populateSelect(
      assignClassSelect,
      deptClasses,
      placeholder,
      (c) => c.id,
      (c) => `${c.name || c.batch}${c.section ? ` (Sec ${c.section})` : ""} — ${c.programme || ""}${c.department ? ` / ${c.department}` : ""} (${c.semesterLabel || c.semester})`
    );
    syncAssignSubjectOptions();
  };

  const resetClassForm = () => {
    classForm.reset();
    classEditId.value = "";
    if (sectionInput) sectionInput.value = "Section A";
    classHeading.textContent = "Add Class";
    cancelClassBtn.classList.add("d-none");
    clearFieldErrors(classForm);
    syncClassDepartmentOptions();
    syncClassSemesterOptions();
  };

  const renderClasses = () => {
    const columns = [
      { key: "name", label: "Class Name", render: (row) => row.name || row.batch || "—" },
      { key: "programme", label: "Programme" },
      { key: "department", label: "Department", render: (row) => row.department || "—" },
      { key: "semesterLabel", label: "Semester" },
      { key: "section", label: "Section", render: (row) => row.section || "A" },
      { key: "batch", label: "Batch Year" },
      {
        key: "studentCount",
        label: "Students",
        render: (row) => `${row.studentCount ?? 0} / ${row.capacity ?? "—"}`
      },
      { key: "capacity", label: "Capacity" },
      {
        key: "status",
        label: "Status",
        render: (row) => createRecordStatusBadge(row.status)
      },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "View Students",
            variant: "outline-info",
            onClick: () => {
              if (classStudentsSearch) classStudentsSearch.value = "";
              syncClassStudentsSelectOptions(String(row.id));
              if (classStudentsSelect) classStudentsSelect.value = String(row.id);
              if (classStudentsTabBtn && window.bootstrap?.Tab) {
                window.bootstrap.Tab.getOrCreateInstance(classStudentsTabBtn).show();
              }
              loadClassStudents(row.id);
            }
          },
          {
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              const matchedProg = programs.find((p) => p.name === row.programme || String(p.id) === String(row.programId));
              classEditId.value = row.id;
              if (classNameInput) classNameInput.value = row.name || row.batch || "";
              programmeInput.value = matchedProg ? matchedProg.name : (row.programme || "");
              syncClassDepartmentOptions(row.departmentId || "");
              syncClassSemesterOptions(row.termId ?? row.semester ?? "");
              if (sectionInput) {
                const secRaw = String(row.section || "A").trim();
                sectionInput.value = secRaw.toLowerCase().startsWith("section ") ? secRaw : `Section ${secRaw}`;
              }
              batchInput.value = row.batch;
              capacityInput.value = String(row.capacity);
              classHeading.textContent = `Edit Class (${row.name || row.batch})`;
              cancelClassBtn.classList.remove("d-none");
              clearFieldErrors(classForm);
            }
          },
          {
            label: row.status === "Active" ? "Deactivate" : "Activate",
            variant: row.status === "Active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = row.status === "Active" ? "Inactive" : "Active";
              const ok = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Class`,
                message: `Change status of batch ${row.batch} to ${nextStatus}?`,
                confirmText: "Confirm",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!ok) return;
              try {
                await setAdminClassStatus(row.id, nextStatus);
                row.status = nextStatus;
                syncClassDropdown();
                renderClasses();
                showToast({ message: `Batch ${row.batch} marked ${nextStatus}.`, type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Status Update Failed" });
              }
            }
          }
        ])
      }
    ];

    if (!classesTable) {
      classesTable = createDataTable({
        container: classesTableHost,
        columns,
        rows: classes,
        pageSize: 8,
        searchPlaceholder: "Search class name, programme, batch year, or semester...",
        emptyMessage: "No classes configured."
      });
    } else {
      classesTable.updateRows(classes);
    }
  };

  const renderAssignments = () => {
    if (!assignTableHost) return;
    const columns = [
      { key: "teacherName", label: "Teacher" },
      { key: "className", label: "Class", render: (row) => row.className || row.classId },
      { key: "subjectCode", label: "Subject Code" },
      { key: "subjectName", label: "Subject" },
      {
        key: "status",
        label: "Status",
        render: (row) => createRecordStatusBadge(row.status)
      },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "Remove",
            variant: "outline-danger",
            onClick: async () => {
              const ok = await showConfirmModal({
                title: "Remove Teacher Assignment",
                message: `Remove ${row.teacherName} from ${row.subjectCode} (${row.classId})?`,
                confirmText: "Remove",
                variant: "danger"
              });
              if (!ok) return;
              try {
                await deleteAdminAssignment(row.id);
                const idx = assignments.findIndex((a) => a.id === row.id);
                if (idx >= 0) assignments.splice(idx, 1);
                renderAssignments();
                showToast({ message: "Assignment removed.", type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Remove Failed" });
              }
            }
          }
        ])
      }
    ];

    if (!assignTable) {
      assignTable = createDataTable({
        container: assignTableHost,
        columns,
        rows: assignments,
        pageSize: 8,
        searchPlaceholder: "Search teacher, batch, or subject...",
        emptyMessage: "No teacher assignments found."
      });
    } else {
      assignTable.updateRows(assignments);
    }
  };

  const loadClassStudents = async (classId) => {
    if (!classStudentsTableHost) return;
    if (!classId) {
      if (classStudentsSummary) {
        classStudentsSummary.textContent = "Select a class to view enrolled student count and details.";
      }
      renderEmptyState(classStudentsTableHost, "Select a class to view its students.");
      classStudentsTable = null;
      return;
    }
    renderLoadingState(classStudentsTableHost, 4);
    try {
      const data = await getAdminClassStudents(classId);
      const clsInfo = data.classInfo || classes.find((c) => String(c.id) === String(classId)) || {};
      const items = data.items || [];
      if (classStudentsSummary) {
        const meta = [clsInfo.name || clsInfo.batch, clsInfo.programme, clsInfo.department, clsInfo.semesterLabel].filter(Boolean).join(" • ");
        classStudentsSummary.textContent = `${meta} — ${items.length} Student${items.length === 1 ? "" : "s"}`;
      }
      const columns = [
        { key: "rollNumber", label: "Roll No" },
        { key: "name", label: "Full Name" },
        { key: "email", label: "Email" },
        { key: "phone", label: "Phone", render: (row) => row.phone || "—" },
        { key: "qrStatus", label: "QR", render: (row) => row.qrStatus || "—" },
        { key: "status", label: "Status", render: (row) => createRecordStatusBadge(row.status) }
      ];
      classStudentsTable = createDataTable({
        container: classStudentsTableHost,
        columns,
        rows: items,
        pageSize: 10,
        searchPlaceholder: "Search student by name, roll no, or email...",
        emptyMessage: "No students enrolled in this class."
      });
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Class Students" });
      renderErrorState(classStudentsTableHost, err.message, () => loadClassStudents(classId));
      classStudentsTable = null;
    }
  };

  const load = async () => {
    if (!classesTable) renderLoadingState(classesTableHost, 4);
    if (!assignTable) renderLoadingState(assignTableHost, 4);
    try {
      const data = await getAdminClassesAndAssignments();
      classes = (data.classes || []).map((c) => ({ ...c }));
      departments = (data.departments || []).map((d) => ({ ...d }));
      programs = (data.programs || []).map((p) => ({ ...p }));
      semesters = data.semesters || [];
      teachers = data.teachers || [];
      subjects = data.subjects || [];
      assignments = (data.assignments || []).map((a) => ({ ...a }));

      const activePrograms = programs.filter((p) => String(p.status).toLowerCase() !== "inactive");
      const progNames = activePrograms.length
        ? activePrograms.map((p) => p.name)
        : [...new Set(classes.map((c) => c.programme).filter(Boolean))];
      populateSelect(programmeInput, progNames, "Select course / programme...", (name) => name, (name) => name);
      syncClassDepartmentOptions();
      syncClassSemesterOptions();
      populateSelect(
        assignTeacherSelect,
        teachers.filter((t) => String(t.status).toLowerCase() === "active"),
        "Select teacher...",
        (t) => t.id,
        (t) => `${t.name} (${t.department || "General"})`
      );
      syncClassDropdown();
      const formatClassStudentLabel = (c) => `${c.name || c.batch} (${c.studentCount ?? 0} students) — ${c.programme || ""}${c.department ? ` / ${c.department}` : ""} (${c.semesterLabel || c.semester})`;
      syncClassStudentsSelectOptions = (preserveId = "") => {
        const q = (classStudentsSearch?.value || "").trim().toLowerCase();
        const prev = preserveId || classStudentsSelect?.value || "";
        const filtered = q
          ? classes.filter((c) => formatClassStudentLabel(c).toLowerCase().includes(q))
          : classes;
        populateSelect(classStudentsSelect, filtered, filtered.length ? "Select a class..." : "No matching classes", (c) => c.id, formatClassStudentLabel);
        if (prev && filtered.some((c) => String(c.id) === String(prev))) {
          classStudentsSelect.value = String(prev);
        } else if (q && filtered.length === 1) {
          classStudentsSelect.value = String(filtered[0].id);
        }
      };
      syncClassStudentsSelectOptions(classes[0] ? String(classes[0].id) : "");
      if (classStudentsTableHost) {
        loadClassStudents(classStudentsSelect?.value || "");
      }
      renderClasses();
      renderAssignments();
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Classes" });
      renderErrorState(classesTableHost, err.message, load);
      renderErrorState(assignTableHost, err.message, load);
      classesTable = null;
      assignTable = null;
    }
  };

  programmeInput?.addEventListener("change", () => {
    syncClassDepartmentOptions();
    syncClassSemesterOptions();
  });
  departmentInput?.addEventListener("change", () => {
    syncClassSemesterOptions();
  });
  assignTeacherSelect?.addEventListener("change", syncClassDropdown);
  assignClassSelect?.addEventListener("change", syncAssignSubjectOptions);
  classStudentsSearch?.addEventListener("input", () => {
    syncClassStudentsSelectOptions();
    if (classStudentsSelect?.value) loadClassStudents(classStudentsSelect.value);
  });
  classStudentsSelect?.addEventListener("change", () => loadClassStudents(classStudentsSelect.value));

  cancelClassBtn?.addEventListener("click", resetClassForm);

  classForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const requiredOk = validateRequiredFields(classForm);
    const formatsOk = validateFieldFormats(classForm);
    if (!requiredOk || !formatsOk) {
      notifyInvalidForm(classForm);
      return;
    }

    const className = classNameInput.value.trim();
    const batch = batchInput.value.trim();
    const programme = programmeInput.value.trim();
    const semesterVal = String(semesterInput.value);
    const rawSection = (sectionInput?.value || "Section A").trim();
    const sectionVal = rawSection.replace(/^Section\s+/i, "").trim() || "A";
    const dupClass = classes.some(
      (c) => String(c.id) !== String(classEditId.value)
        && String(c.semester ?? c.termId ?? "") === semesterVal
        && String(c.name || "").toLowerCase() === className.toLowerCase()
        && String(c.section || "A").replace(/^Section\s+/i, "").trim().toLowerCase() === sectionVal.toLowerCase()
    );
    if (dupClass) {
      showFieldError(classNameInput, "A class with this name and section already exists in the selected semester.");
      notifyInvalidForm(classForm);
      return;
    }

    setFormPending(saveClassBtn, true, "Saving...");
    try {
      const semObj = semesters.find((s) => String(s.id) === String(semesterInput.value));
      const progObj = programs.find((p) => p.name === programme || String(p.id) === String(programmeInput.value));
      const deptIdVal = departmentInput?.value || progObj?.departmentId || undefined;
      const payload = {
        name: className,
        programme,
        programId: progObj ? progObj.id : undefined,
        departmentId: deptIdVal,
        semester: semesterInput.value,
        termId: semesterInput.value,
        semesterLabel: semObj ? semObj.name : semesterInput.value,
        section: sectionVal,
        batch,
        capacity: Number(capacityInput.value)
      };

      const res = await saveAdminClass(classEditId.value, payload);
      const saved = res?.item || { id: classEditId.value || payload.batch, status: "Active", ...payload };

      if (classEditId.value) {
        const idx = classes.findIndex((c) => String(c.id) === String(classEditId.value));
        if (idx >= 0) classes[idx] = { ...classes[idx], ...saved };
        showToast({ title: "Class Updated", message: `Batch ${payload.batch} updated.`, type: "success" });
      } else {
        classes.unshift(saved);
        showToast({ title: "Class Added", message: `Batch ${payload.batch} created.`, type: "success" });
      }
      resetClassForm();
      syncClassDropdown();
      renderClasses();
    } catch (err) {
      handleApiError(err, { form: classForm, title: "Save Failed" });
    } finally {
      setFormPending(saveClassBtn, false);
    }
  });

  assignForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(assignForm)) {
      notifyInvalidForm(assignForm);
      return;
    }

    const teacher = teachers.find((t) => String(t.id) === String(assignTeacherSelect.value));
    const subject = subjects.find((s) => s.code === assignSubjectSelect.value);
    const classId = assignClassSelect.value;
    if (!teacher || !subject) return;

    const duplicate = assignments.some(
      (a) => String(a.teacherId) === String(teacher.id) && String(a.classId) === String(classId) && a.subjectCode === subject.code
    );
    if (duplicate) {
      showToast({ message: "This teacher-class-subject assignment already exists.", type: "warning" });
      return;
    }

    setFormPending(saveAssignmentBtn, true, "Assigning...");
    try {
      const payload = {
        teacherId: teacher.id,
        teacherName: teacher.name,
        classId,
        subjectId: subject.id,
        subjectCode: subject.code,
        subjectName: subject.name
      };
      const res = await createAdminAssignment(payload);
      assignments.unshift(res?.item || { id: `ASN-${Date.now()}`, status: "Active", ...payload });
      assignForm.reset();
      syncClassDropdown();
      clearFieldErrors(assignForm);
      renderAssignments();
      showToast({
        title: "Assignment Saved",
        message: `${teacher.name} assigned to ${subject.code} (${classId}).`,
        type: "success"
      });
    } catch (err) {
      handleApiError(err, { form: assignForm, title: "Assignment Failed" });
    } finally {
      setFormPending(saveAssignmentBtn, false);
    }
  });

  await load();
}

/* ==========================================================================
   Departments, Courses/Programs, Subjects & Semesters Management
   ========================================================================== */

async function initSubjectsAndSemesters() {
  const deptForm = document.getElementById("adminDepartmentForm");
  const deptsHost = document.getElementById("adminDepartmentsTable");
  const programForm = document.getElementById("adminProgramForm");
  const programsHost = document.getElementById("adminProgramsTable");
  const subjectForm = document.getElementById("adminSubjectForm");
  const subjectsHost = document.getElementById("adminSubjectsTable");
  const semesterForm = document.getElementById("adminSemesterForm");
  const semestersHost = document.getElementById("adminSemestersTable");
  if (!subjectForm || !subjectsHost) return;

  const deptEditId = document.getElementById("departmentEditId");
  const deptProgramInput = document.getElementById("departmentProgramInput");
  const deptNameInput = document.getElementById("departmentNameInput");
  const deptCodeInput = document.getElementById("departmentCodeInput");
  const deptStatusInput = document.getElementById("departmentStatusInput");
  const deptCourseHint = document.getElementById("departmentCourseHint");
  const deptHeading = document.getElementById("departmentFormHeading");
  const cancelDeptBtn = document.getElementById("cancelDepartmentEditBtn");
  const saveDeptBtn = document.getElementById("saveDepartmentBtn");

  const programEditId = document.getElementById("programEditId");
  const programNameInput = document.getElementById("programNameInput");
  const programCodeInput = document.getElementById("programCodeInput");
  const programDeptInput = document.getElementById("programDeptInput");
  const programStatusInput = document.getElementById("programStatusInput");
  const programHeading = document.getElementById("programFormHeading");
  const cancelProgramBtn = document.getElementById("cancelProgramEditBtn");
  const saveProgramBtn = document.getElementById("saveProgramBtn");

  const subjectEditId = document.getElementById("subjectEditId");
  const subjectProgramInput = document.getElementById("subjectProgramInput");
  const subjectDepartmentInput = document.getElementById("subjectDepartmentInput");
  const subjectSemesterInput = document.getElementById("subjectSemesterInput");
  const subjectSelectionHint = document.getElementById("subjectSelectionHint");
  const subjectCodeInput = document.getElementById("subjectCodeInput");
  const subjectNameInput = document.getElementById("subjectNameInput");
  const subjectCreditsInput = document.getElementById("subjectCreditsInput");
  const subjectHeading = document.getElementById("subjectFormHeading");
  const cancelSubjectBtn = document.getElementById("cancelSubjectEditBtn");
  const saveSubjectBtn = document.getElementById("saveSubjectBtn");

  const semesterEditId = document.getElementById("semesterEditId");
  const semesterProgramInput = document.getElementById("semesterProgramInput");
  const semesterDepartmentInput = document.getElementById("semesterDepartmentInput");
  const semesterNumberInput = document.getElementById("semesterNumberInput");
  const semesterNumberLabel = document.getElementById("semesterNumberLabel");
  const semesterYearInput = document.getElementById("semesterYearInput");
  const semesterStatusInput = document.getElementById("semesterStatusInput");
  const semesterHeading = document.getElementById("semesterFormHeading");
  const cancelSemesterBtn = document.getElementById("cancelSemesterEditBtn");
  const saveSemesterBtn = document.getElementById("saveSemesterBtn");

  let departments = [];
  let programs = [];
  let subjects = [];
  let semesters = [];
  let deptsTable = null;
  let programsTable = null;
  let subjectsTable = null;
  let semestersTable = null;

  const syncDepartmentLockState = () => {
    const hasCourse = Boolean(deptProgramInput?.value);
    const isEditing = Boolean(deptEditId?.value);
    const enabled = hasCourse || isEditing;
    if (deptNameInput) deptNameInput.disabled = !enabled;
    if (deptCodeInput) deptCodeInput.disabled = !enabled;
    if (deptStatusInput) deptStatusInput.disabled = !enabled;
    if (saveDeptBtn) saveDeptBtn.disabled = !hasCourse;
    if (deptCourseHint) {
      deptCourseHint.classList.toggle("d-none", hasCourse);
    }
  };

  const syncSubjectLockState = () => {
    const hasScope = Boolean(subjectProgramInput?.value && subjectDepartmentInput?.value && subjectSemesterInput?.value);
    const enabled = hasScope || Boolean(subjectEditId?.value);
    if (subjectCodeInput) subjectCodeInput.disabled = !enabled;
    if (subjectNameInput) subjectNameInput.disabled = !enabled;
    if (subjectCreditsInput) subjectCreditsInput.disabled = !enabled;
    if (saveSubjectBtn) saveSubjectBtn.disabled = !hasScope;
    if (subjectSelectionHint) {
      subjectSelectionHint.classList.toggle("d-none", hasScope);
    }
  };

  const syncCatalogDropdowns = () => {
    const prevDept = programDeptInput?.value || "";
    const prevDeptProg = deptProgramInput?.value || "";
    const prevProg = subjectProgramInput?.value || "";
    const prevSubjDept = subjectDepartmentInput?.value || "";
    const prevSem = subjectSemesterInput?.value || "";

    const prevSemProg = semesterProgramInput?.value || "";
    const prevSemDept = semesterDepartmentInput?.value || "";

    const activePrograms = programs.filter((p) => String(p.status).toLowerCase() === "active");
    const activeDepts = departments.filter((d) => String(d.status).toLowerCase() === "active");

    populateSelect(
      deptProgramInput,
      activePrograms,
      activePrograms.length ? "Select course / program..." : "Add a course first in Courses / Programs",
      (p) => p.id,
      (p) => `${p.name} (${p.code})`
    );
    populateSelect(
      semesterProgramInput,
      activePrograms,
      activePrograms.length ? "Select course / program..." : "Add a course first...",
      (p) => p.id,
      (p) => `${p.name} (${p.code})`
    );
    const semDepts = (prevSemProg
      ? activeDepts.filter((d) => String(d.programId || "") === String(prevSemProg))
      : activeDepts);
    populateSelect(
      semesterDepartmentInput,
      semDepts,
      semDepts.length ? "Select department..." : "No departments for selected course",
      (d) => d.id,
      (d) => (d.code ? `${d.name} (${d.code})` : d.name)
    );
    populateSelect(
      programDeptInput,
      activeDepts,
      "Select department (optional)...",
      (d) => d.id,
      (d) => (d.code ? `${d.name} (${d.code})` : d.name)
    );
    populateSelect(
      subjectProgramInput,
      activePrograms,
      activePrograms.length ? "Select course / program..." : "Add a course first...",
      (p) => p.id,
      (p) => `${p.name} (${p.code})`
    );
    if (subjectProgramInput && prevProg) subjectProgramInput.value = prevProg;
    const effectiveSubjProg = subjectProgramInput?.value || "";

    const subjDepts = effectiveSubjProg
      ? activeDepts.filter((d) => String(d.programId || "") === String(effectiveSubjProg))
      : [];
    populateSelect(
      subjectDepartmentInput,
      subjDepts,
      effectiveSubjProg
        ? (subjDepts.length ? "Select department..." : "No departments for selected course")
        : "Select a course first...",
      (d) => d.id,
      (d) => (d.code ? `${d.name} (${d.code})` : d.name)
    );
    if (subjectDepartmentInput && prevSubjDept) subjectDepartmentInput.value = prevSubjDept;
    const effectiveSubjDept = subjectDepartmentInput?.value || "";

    const activeSemesters = semesters.filter((s) => String(s.status).toLowerCase() !== "inactive");
    const allSemPool = activeSemesters.length ? activeSemesters : semesters;
    const subjSemesters = (effectiveSubjProg && effectiveSubjDept)
      ? allSemPool.filter((s) => (
        (!s.programId || String(s.programId) === String(effectiveSubjProg))
        && (!s.departmentId || String(s.departmentId) === String(effectiveSubjDept))
      ))
      : [];
    populateSelect(
      subjectSemesterInput,
      subjSemesters,
      (effectiveSubjProg && effectiveSubjDept)
        ? (subjSemesters.length ? "Select semester..." : "No semesters for selected course & department")
        : "Select course & department first...",
      (s) => s.id,
      (s) => `${s.name} (${s.academicYear})`
    );

    if (programDeptInput && prevDept) programDeptInput.value = prevDept;
    if (deptProgramInput && prevDeptProg) deptProgramInput.value = prevDeptProg;
    if (semesterProgramInput && prevSemProg) semesterProgramInput.value = prevSemProg;
    if (semesterDepartmentInput && prevSemDept) semesterDepartmentInput.value = prevSemDept;
    if (subjectSemesterInput && prevSem) subjectSemesterInput.value = prevSem;
    syncDepartmentLockState();
    syncSubjectLockState();
  };

  const resetDepartmentForm = () => {
    deptForm?.reset();
    if (deptEditId) deptEditId.value = "";
    if (deptHeading) deptHeading.textContent = "Add Department";
    cancelDeptBtn?.classList.add("d-none");
    clearFieldErrors(deptForm);
    syncDepartmentLockState();
  };

  const resetProgramForm = () => {
    programForm?.reset();
    if (programEditId) programEditId.value = "";
    if (programHeading) programHeading.textContent = "Add Course / Program";
    cancelProgramBtn?.classList.add("d-none");
    clearFieldErrors(programForm);
  };

  const resetSubjectForm = ({ keepScope = false } = {}) => {
    const prevProg = keepScope ? (subjectProgramInput?.value || "") : "";
    const prevDept = keepScope ? (subjectDepartmentInput?.value || "") : "";
    const prevSem = keepScope ? (subjectSemesterInput?.value || "") : "";
    subjectForm.reset();
    subjectEditId.value = "";
    subjectHeading.textContent = "Add Subject";
    cancelSubjectBtn.classList.add("d-none");
    clearFieldErrors(subjectForm);
    if (keepScope) {
      if (subjectProgramInput) subjectProgramInput.value = prevProg;
      syncCatalogDropdowns();
      if (subjectDepartmentInput) subjectDepartmentInput.value = prevDept;
      syncCatalogDropdowns();
      if (subjectSemesterInput) subjectSemesterInput.value = prevSem;
    } else {
      syncCatalogDropdowns();
    }
    syncSubjectLockState();
  };

  const resetSemesterForm = () => {
    semesterForm?.reset();
    if (semesterEditId) semesterEditId.value = "";
    if (semesterNumberInput) semesterNumberInput.value = "8";
    if (semesterNumberLabel) semesterNumberLabel.textContent = "Total Semesters *";
    if (semesterHeading) semesterHeading.textContent = "Create Semesters";
    if (saveSemesterBtn) saveSemesterBtn.textContent = "Generate Semesters";
    cancelSemesterBtn?.classList.add("d-none");
    clearFieldErrors(semesterForm);
    syncCatalogDropdowns();
  };

  const renderDepartments = () => {
    if (!deptsHost) return;
    const selectedProgramId = deptProgramInput?.value || "";
    const filteredDepts = selectedProgramId
      ? departments.filter((d) => String(d.programId || "") === String(selectedProgramId))
      : departments;
    const columns = [
      { key: "code", label: "Code", render: (row) => row.code || "—" },
      { key: "name", label: "Department Name" },
      { key: "programName", label: "Course / Program", render: (row) => row.programName || "—" },
      { key: "status", label: "Status", render: (row) => createRecordStatusBadge(row.status) },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              deptEditId.value = String(row.id);
              if (deptProgramInput) deptProgramInput.value = row.programId ? String(row.programId) : "";
              deptNameInput.value = row.name || "";
              if (deptCodeInput) deptCodeInput.value = row.code || "";
              if (deptStatusInput) deptStatusInput.value = String(row.status).toLowerCase() === "inactive" ? "Inactive" : "Active";
              if (deptHeading) deptHeading.textContent = `Edit Department (${row.name})`;
              cancelDeptBtn?.classList.remove("d-none");
              clearFieldErrors(deptForm);
              syncDepartmentLockState();
            }
          },
          {
            label: String(row.status).toLowerCase() === "active" ? "Deactivate" : "Activate",
            variant: String(row.status).toLowerCase() === "active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = String(row.status).toLowerCase() === "active" ? "Inactive" : "Active";
              const ok = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Department`,
                message: `Set ${row.name} to ${nextStatus}?`,
                confirmText: "Confirm",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!ok) return;
              try {
                await setAdminDepartmentStatus(row.id, nextStatus);
                row.status = nextStatus;
                syncCatalogDropdowns();
                renderDepartments();
                showToast({ message: `${row.name} marked ${nextStatus}.`, type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Status Update Failed" });
              }
            }
          }
        ])
      }
    ];
    if (!deptsTable) {
      deptsTable = createDataTable({
        container: deptsHost,
        columns,
        rows: filteredDepts,
        pageSize: 8,
        searchPlaceholder: "Search department name or code...",
        emptyMessage: selectedProgramId
          ? "No departments found under the selected course."
          : "No departments configured."
      });
    } else {
      deptsTable.updateRows(filteredDepts);
    }
  };

  const renderPrograms = () => {
    if (!programsHost) return;
    const columns = [
      { key: "code", label: "Code" },
      { key: "name", label: "Course / Program" },
      { key: "status", label: "Status", render: (row) => createRecordStatusBadge(row.status) },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              programEditId.value = String(row.id);
              programNameInput.value = row.name || "";
              programCodeInput.value = row.code || "";
              if (programDeptInput) programDeptInput.value = row.departmentId ? String(row.departmentId) : "";
              if (programStatusInput) programStatusInput.value = String(row.status).toLowerCase() === "inactive" ? "Inactive" : "Active";
              if (programHeading) programHeading.textContent = `Edit Course (${row.code})`;
              cancelProgramBtn?.classList.remove("d-none");
              clearFieldErrors(programForm);
            }
          },
          {
            label: String(row.status).toLowerCase() === "active" ? "Deactivate" : "Activate",
            variant: String(row.status).toLowerCase() === "active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = String(row.status).toLowerCase() === "active" ? "Inactive" : "Active";
              const ok = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Course`,
                message: `Set ${row.name} (${row.code}) to ${nextStatus}?`,
                confirmText: "Confirm",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!ok) return;
              try {
                await setAdminProgramStatus(row.id, nextStatus);
                row.status = nextStatus;
                syncCatalogDropdowns();
                renderPrograms();
                showToast({ message: `${row.name} marked ${nextStatus}.`, type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Status Update Failed" });
              }
            }
          }
        ])
      }
    ];
    if (!programsTable) {
      programsTable = createDataTable({
        container: programsHost,
        columns,
        rows: programs,
        pageSize: 8,
        searchPlaceholder: "Search course code or name...",
        emptyMessage: "No courses / programs configured."
      });
    } else {
      programsTable.updateRows(programs);
    }
  };

  const renderSubjects = () => {
    const selectedProgId = subjectProgramInput?.value || "";
    const selectedDeptId = subjectDepartmentInput?.value || "";
    const selectedSemId = subjectSemesterInput?.value || "";
    const filteredSubjects = subjects.filter((s) => {
      const semObj = semesters.find((sem) => String(sem.id) === String(s.termId ?? s.semester));
      const rowProgId = s.programId || semObj?.programId || "";
      const rowDeptId = s.departmentId || semObj?.departmentId || "";
      if (selectedProgId && String(rowProgId) !== String(selectedProgId)) return false;
      if (selectedDeptId && String(rowDeptId) !== String(selectedDeptId)) return false;
      if (selectedSemId && String(s.termId ?? s.semester ?? "") !== String(selectedSemId)) return false;
      return true;
    });
    const columns = [
      { key: "code", label: "Code" },
      { key: "name", label: "Subject Name" },
      { key: "programName", label: "Course", render: (row) => row.programName || "—" },
      { key: "departmentName", label: "Department", render: (row) => row.departmentName || "—" },
      {
        key: "semesterLabel",
        label: "Semester",
        render: (row) => semesters.find((s) => String(s.id) === String(row.termId ?? row.semester))?.name || row.semesterLabel || row.semester
      },
      { key: "credits", label: "Credits" },
      {
        key: "status",
        label: "Status",
        render: (row) => createRecordStatusBadge(row.status)
      },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              const semObj = semesters.find((sem) => String(sem.id) === String(row.termId ?? row.semester));
              const rowProgId = row.programId || semObj?.programId || "";
              const rowDeptId = row.departmentId || semObj?.departmentId || "";
              subjectEditId.value = String(row.id);
              if (subjectProgramInput) subjectProgramInput.value = rowProgId ? String(rowProgId) : "";
              syncCatalogDropdowns();
              if (subjectDepartmentInput) subjectDepartmentInput.value = rowDeptId ? String(rowDeptId) : "";
              syncCatalogDropdowns();
              subjectSemesterInput.value = String(row.termId ?? row.semester ?? "");
              subjectCodeInput.value = row.code;
              subjectNameInput.value = row.name;
              subjectCreditsInput.value = String(row.credits ?? 4);
              subjectHeading.textContent = `Edit Subject (${row.code})`;
              cancelSubjectBtn.classList.remove("d-none");
              clearFieldErrors(subjectForm);
              syncSubjectLockState();
            }
          },
          {
            label: String(row.status).toLowerCase() === "active" ? "Deactivate" : "Activate",
            variant: String(row.status).toLowerCase() === "active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = String(row.status).toLowerCase() === "active" ? "Inactive" : "Active";
              const ok = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Subject`,
                message: `Change status of ${row.code} (${row.name}) to ${nextStatus}?`,
                confirmText: "Confirm",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!ok) return;
              try {
                await setAdminSubjectStatus(row.id, nextStatus);
                row.status = nextStatus;
                renderSubjects();
                showToast({ message: `${row.code} marked ${nextStatus}.`, type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Status Update Failed" });
              }
            }
          }
        ])
      }
    ];

    if (!subjectsTable) {
      subjectsTable = createDataTable({
        container: subjectsHost,
        columns,
        rows: filteredSubjects,
        pageSize: 8,
        searchPlaceholder: "Search subject code or name...",
        emptyMessage: (selectedProgId || selectedSemId)
          ? "No subjects match the selected course / semester."
          : "No subjects configured."
      });
    } else {
      subjectsTable.updateRows(filteredSubjects);
    }
  };

  const renderSemesters = () => {
    if (!semestersHost) return;
    const selProg = semesterProgramInput?.value || "";
    const selDept = semesterDepartmentInput?.value || "";
    const filteredSems = semesters.filter((s) => {
      if (selProg && String(s.programId || "") !== String(selProg)) return false;
      if (selDept && String(s.departmentId || "") !== String(selDept)) return false;
      return true;
    });
    const columns = [
      { key: "name", label: "Semester" },
      { key: "programName", label: "Course", render: (row) => row.programName || "—" },
      { key: "departmentName", label: "Department", render: (row) => row.departmentName || "—" },
      { key: "academicYear", label: "Academic Year" },
      {
        key: "status",
        label: "Status",
        render: (row) => createRecordStatusBadge(row.status)
      },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              semesterEditId.value = String(row.id);
              if (semesterProgramInput) semesterProgramInput.value = row.programId ? String(row.programId) : "";
              syncCatalogDropdowns();
              if (semesterDepartmentInput) semesterDepartmentInput.value = row.departmentId ? String(row.departmentId) : "";
              if (semesterNumberInput) semesterNumberInput.value = String(row.semesterNumber || 1);
              if (semesterNumberLabel) semesterNumberLabel.textContent = "Semester Number *";
              semesterYearInput.value = row.academicYear || "";
              semesterStatusInput.value = String(row.status).toLowerCase() === "inactive" ? "Inactive" : "Active";
              semesterHeading.textContent = `Edit ${row.name}`;
              if (saveSemesterBtn) saveSemesterBtn.textContent = "Update Semester";
              cancelSemesterBtn.classList.remove("d-none");
              clearFieldErrors(semesterForm);
            }
          },
          {
            label: String(row.status).toLowerCase() === "active" ? "Deactivate" : "Activate",
            variant: String(row.status).toLowerCase() === "active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = String(row.status).toLowerCase() === "active" ? "Inactive" : "Active";
              const ok = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Semester`,
                message: `Change ${row.name} (${row.academicYear}) status to ${nextStatus}?`,
                confirmText: "Confirm",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!ok) return;
              try {
                await setAdminSemesterStatus(row.id, nextStatus);
                row.status = nextStatus;
                renderSemesters();
                showToast({ message: `${row.name} marked ${nextStatus}.`, type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Status Update Failed" });
              }
            }
          }
        ])
      }
    ];

    if (!semestersTable) {
      semestersTable = createDataTable({
        container: semestersHost,
        columns,
        rows: filteredSems,
        pageSize: 8,
        searchPlaceholder: "Search semester, course, or academic year...",
        emptyMessage: "No semesters configured."
      });
    } else {
      semestersTable.updateRows(filteredSems);
    }
  };

  const load = async () => {
    if (!subjectsTable) renderLoadingState(subjectsHost, 4);
    if (!semestersTable) renderLoadingState(semestersHost, 4);
    if (deptsHost && !deptsTable) renderLoadingState(deptsHost, 3);
    if (programsHost && !programsTable) renderLoadingState(programsHost, 3);
    try {
      const data = await getAdminSubjectsAndSemesters();
      departments = (data.departments || []).map((d) => ({ ...d }));
      programs = (data.programs || []).map((p) => ({ ...p }));
      subjects = (data.subjects || []).map((s) => ({ ...s }));
      semesters = (data.semesters || []).map((s) => ({ ...s }));
      syncCatalogDropdowns();
      renderDepartments();
      renderPrograms();
      renderSubjects();
      renderSemesters();
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Academic Catalog" });
      renderErrorState(subjectsHost, err.message, load);
      renderErrorState(semestersHost, err.message, load);
      subjectsTable = null;
      semestersTable = null;
    }
  };

  deptProgramInput?.addEventListener("change", () => {
    deptProgramInput.classList.remove("is-invalid");
    syncDepartmentLockState();
    renderDepartments();
  });

  subjectProgramInput?.addEventListener("change", () => {
    if (subjectDepartmentInput) subjectDepartmentInput.value = "";
    if (subjectSemesterInput) subjectSemesterInput.value = "";
    syncCatalogDropdowns();
    if (!subjectEditId?.value) renderSubjects();
  });

  subjectDepartmentInput?.addEventListener("change", () => {
    if (subjectSemesterInput) subjectSemesterInput.value = "";
    syncCatalogDropdowns();
    if (!subjectEditId?.value) renderSubjects();
  });

  subjectSemesterInput?.addEventListener("change", () => {
    syncSubjectLockState();
    if (!subjectEditId?.value) renderSubjects();
  });

  cancelDeptBtn?.addEventListener("click", resetDepartmentForm);
  cancelProgramBtn?.addEventListener("click", resetProgramForm);
  cancelSubjectBtn?.addEventListener("click", () => resetSubjectForm({ keepScope: false }));
  cancelSemesterBtn?.addEventListener("click", resetSemesterForm);

  deptForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(deptForm)) {
      notifyInvalidForm(deptForm);
      return;
    }

    const name = deptNameInput.value.trim();
    const code = (deptCodeInput?.value || "").trim().toUpperCase();
    const dupDept = departments.some(
      (d) => String(d.id) !== String(deptEditId.value)
        && (String(d.name || "").toLowerCase() === name.toLowerCase() || (code && d.code && String(d.code).toLowerCase() === code.toLowerCase()))
    );
    if (dupDept) {
      showFieldError(deptNameInput, "Department name or code already exists.");
      notifyInvalidForm(deptForm);
      return;
    }

    setFormPending(saveDeptBtn, true, "Saving...");
    try {
      const payload = {
        programId: deptProgramInput?.value || null,
        name,
        code: code || undefined,
        isActive: (deptStatusInput?.value || "Active") === "Active"
      };
      const res = await saveAdminDepartment(deptEditId.value, payload);
      const saved = res?.item || { id: deptEditId.value || Date.now(), status: payload.isActive ? "Active" : "Inactive", ...payload };
      if (deptEditId.value) {
        const idx = departments.findIndex((d) => String(d.id) === String(deptEditId.value));
        if (idx >= 0) departments[idx] = { ...departments[idx], ...saved };
        showToast({ title: "Department Updated", message: `${saved.name} updated.`, type: "success" });
      } else {
        departments.unshift(saved);
        showToast({ title: "Department Added", message: `${saved.name} added.`, type: "success" });
      }
      resetDepartmentForm();
      if (!APP_CONFIG.useMockData) {
        await load();
      } else {
        syncCatalogDropdowns();
        renderDepartments();
      }
    } catch (err) {
      handleApiError(err, { form: deptForm, title: "Save Failed" });
    } finally {
      setFormPending(saveDeptBtn, false);
    }
  });

  programForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(programForm)) {
      notifyInvalidForm(programForm);
      return;
    }

    const name = programNameInput.value.trim();
    const code = programCodeInput.value.trim().toUpperCase();
    const dupProg = programs.some(
      (p) => String(p.id) !== String(programEditId.value) && String(p.code || "").toLowerCase() === code.toLowerCase()
    );
    if (dupProg) {
      showFieldError(programCodeInput, "A course / program with this code already exists.");
      notifyInvalidForm(programForm);
      return;
    }

    setFormPending(saveProgramBtn, true, "Saving...");
    try {
      const payload = {
        name,
        code,
        departmentId: programDeptInput?.value || null,
        isActive: (programStatusInput?.value || "Active") === "Active"
      };
      const res = await saveAdminProgram(programEditId.value, payload);
      const saved = res?.item || { id: programEditId.value || Date.now(), status: payload.isActive ? "Active" : "Inactive", ...payload };
      if (programEditId.value) {
        const idx = programs.findIndex((p) => String(p.id) === String(programEditId.value));
        if (idx >= 0) programs[idx] = { ...programs[idx], ...saved };
        showToast({ title: "Course Updated", message: `${saved.name} updated.`, type: "success" });
      } else {
        programs.unshift(saved);
        showToast({ title: "Course Added", message: `${saved.name} added.`, type: "success" });
      }
      resetProgramForm();
      if (!APP_CONFIG.useMockData) {
        await load();
      } else {
        syncCatalogDropdowns();
        renderPrograms();
      }
    } catch (err) {
      handleApiError(err, { form: programForm, title: "Save Failed" });
    } finally {
      setFormPending(saveProgramBtn, false);
    }
  });

  subjectForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const requiredOk = validateRequiredFields(subjectForm);
    const formatsOk = validateFieldFormats(subjectForm);
    if (!requiredOk || !formatsOk) {
      notifyInvalidForm(subjectForm);
      return;
    }

    const code = subjectCodeInput.value.trim().toUpperCase();
    const dupCode = subjects.some(
      (s) => String(s.id) !== String(subjectEditId.value)
        && String(s.code || "").toLowerCase() === code.toLowerCase()
        && String(s.termId ?? s.semester ?? "") === String(subjectSemesterInput.value || "")
    );
    if (dupCode) {
      showFieldError(subjectCodeInput, "A subject with this code already exists in the selected semester.");
      notifyInvalidForm(subjectForm);
      return;
    }

    setFormPending(saveSubjectBtn, true, "Saving...");
    try {
      const payload = {
        code,
        name: subjectNameInput.value.trim(),
        programId: subjectProgramInput?.value || null,
        departmentId: subjectDepartmentInput?.value || null,
        termId: subjectSemesterInput.value,
        semester: subjectSemesterInput.value,
        credits: Number(subjectCreditsInput.value)
      };
      const res = await saveAdminSubject(subjectEditId.value, payload);
      const saved = res?.item || { id: subjectEditId.value || `SUB-${Date.now()}`, status: "Active", ...payload };
      if (subjectEditId.value) {
        const idx = subjects.findIndex((s) => String(s.id) === String(subjectEditId.value));
        if (idx >= 0) subjects[idx] = { ...subjects[idx], ...saved };
        showToast({ title: "Subject Updated", message: `${payload.code} updated.`, type: "success" });
      } else {
        subjects.unshift(saved);
        showToast({ title: "Subject Added", message: `${payload.code} added.`, type: "success" });
      }
      resetSubjectForm({ keepScope: true });
      if (!APP_CONFIG.useMockData) {
        await load();
      } else {
        renderSubjects();
      }
    } catch (err) {
      handleApiError(err, { form: subjectForm, title: "Save Failed" });
    } finally {
      setFormPending(saveSubjectBtn, false);
    }
  });

  semesterProgramInput?.addEventListener("change", () => {
    syncCatalogDropdowns();
    renderSemesters();
  });
  semesterDepartmentInput?.addEventListener("change", renderSemesters);

  semesterForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(semesterForm)) {
      notifyInvalidForm(semesterForm);
      return;
    }

    const semNum = Number(semesterNumberInput.value);
    const academicYear = semesterYearInput.value.trim();

    setFormPending(saveSemesterBtn, true, semesterEditId.value ? "Updating..." : "Generating...");
    try {
      const payload = semesterEditId.value
        ? {
            programId: semesterProgramInput?.value || null,
            departmentId: semesterDepartmentInput?.value || null,
            semesterNumber: semNum,
            name: `Semester ${semNum}`,
            academicYear,
            status: semesterStatusInput.value
          }
        : {
            programId: semesterProgramInput?.value || null,
            departmentId: semesterDepartmentInput?.value || null,
            semesterCount: semNum,
            academicYear,
            status: semesterStatusInput.value
          };
      const res = await saveAdminSemester(semesterEditId.value, payload);
      if (semesterEditId.value) {
        showToast({ title: "Semester Updated", message: `Semester ${semNum} updated.`, type: "success" });
      } else {
        const count = res?.items?.length || semNum;
        showToast({ title: "Semesters Generated", message: `Created ${count} semester(s) (Semester 1–${semNum}).`, type: "success" });
      }
      resetSemesterForm();
      await load();
    } catch (err) {
      handleApiError(err, { form: semesterForm, title: "Save Failed" });
    } finally {
      setFormPending(saveSemesterBtn, false);
    }
  });

  await load();
}

/* ==========================================================================
   Weekly Timetable Management
   ========================================================================== */

async function initTimetable() {
  const form = document.getElementById("adminTimetableForm");
  const tableHost = document.getElementById("adminTimetableTable");
  if (!form || !tableHost) return;

  const editIdInput = document.getElementById("ttEditId");
  const programSelect = document.getElementById("ttProgramSelect");
  const departmentSelect = document.getElementById("ttDepartmentSelect");
  const classSelect = document.getElementById("ttClassSelect");
  const subjectSelect = document.getElementById("ttSubjectSelect");
  const teacherSelect = document.getElementById("ttTeacherSelect");
  const daySelect = document.getElementById("ttDaySelect");
  const startInput = document.getElementById("ttStartTimeInput");
  const endInput = document.getElementById("ttEndTimeInput");
  const roomInput = document.getElementById("ttRoomInput");
  const filterClassSearch = document.getElementById("ttFilterClassSearch");
  const filterClass = document.getElementById("ttFilterClass");
  const filterDay = document.getElementById("ttFilterDay");
  const heading = document.getElementById("timetableFormHeading");
  const cancelBtn = document.getElementById("cancelTtEditBtn");
  const saveBtn = document.getElementById("saveTtBtn");

  let slots = [];
  let programs = [];
  let departments = [];
  let classes = [];
  let subjects = [];
  let teachers = [];
  let assignments = [];
  let table = null;
  const ttClassIdByLabel = new Map();
  const ttClassLabelById = new Map();

  const syncTtDepartments = (preserve = "") => {
    if (!departmentSelect) return;
    const progId = programSelect?.value || "";
    const activeDepts = departments.filter((d) => String(d.status).toLowerCase() !== "inactive");
    const filtered = progId
      ? activeDepts.filter((d) => String(d.programId) === String(progId))
      : activeDepts;
    populateSelect(departmentSelect, filtered, "All Departments", (d) => d.id, (d) => d.name);
    if (preserve && filtered.some((d) => String(d.id) === String(preserve))) {
      departmentSelect.value = String(preserve);
    }
  };

  const syncTtClasses = (preserve = "") => {
    if (!classSelect) return;
    const progId = programSelect?.value || "";
    const deptId = departmentSelect?.value || "";
    let filtered = classes.filter((c) => String(c.status).toLowerCase() !== "inactive");
    if (progId) filtered = filtered.filter((c) => String(c.programId) === String(progId));
    if (deptId) filtered = filtered.filter((c) => String(c.departmentId) === String(deptId));
    populateSelect(
      classSelect,
      filtered,
      filtered.length ? "Select class..." : "No matching classes",
      (c) => c.id,
      (c) => `${c.name || c.batch} — ${c.programme || ""}${c.department ? ` / ${c.department}` : ""} (${c.semesterLabel || c.semester})`
    );
    if (preserve && filtered.some((c) => String(c.id) === String(preserve))) {
      classSelect.value = String(preserve);
    }
  };

  const syncTtSubjectsAndTeachers = (preserveSubj = "", preserveTeacher = "") => {
    const selectedClass = classes.find((c) => String(c.id) === String(classSelect?.value || ""));
    const progId = selectedClass ? String(selectedClass.programId || "") : (programSelect?.value || "");
    const deptId = selectedClass ? String(selectedClass.departmentId || "") : (departmentSelect?.value || "");
    const deptObj = departments.find((d) => String(d.id) === deptId);
    const deptName = selectedClass?.department || deptObj?.name || "";

    const activeSubjects = subjects.filter((s) => String(s.status).toLowerCase() !== "inactive");
    let filteredSubjects = activeSubjects;
    if (selectedClass) {
      const byTerm = activeSubjects.filter((s) => String(s.termId) === String(selectedClass.termId));
      const byDept = activeSubjects.filter((s) => String(s.departmentId) === deptId);
      const byProg = activeSubjects.filter((s) => String(s.programId) === progId);
      filteredSubjects = byTerm.length ? byTerm : (byDept.length ? byDept : (byProg.length ? byProg : activeSubjects));
    } else if (deptId) {
      filteredSubjects = activeSubjects.filter((s) => String(s.departmentId) === deptId);
    } else if (progId) {
      filteredSubjects = activeSubjects.filter((s) => String(s.programId) === progId);
    }
    populateSelect(
      subjectSelect,
      filteredSubjects,
      filteredSubjects.length ? "Select subject..." : "No matching subjects",
      (s) => s.code,
      (s) => `${s.code} — ${s.name}`
    );
    if (preserveSubj && filteredSubjects.some((s) => s.code === preserveSubj)) {
      subjectSelect.value = preserveSubj;
    }

    const activeTeachers = teachers.filter((t) => String(t.status).toLowerCase() === "active");
    let filteredTeachers = activeTeachers;
    if (selectedClass) {
      const assignedIds = new Set(
        assignments
          .filter((a) => String(a.classId) === String(selectedClass.id))
          .map((a) => String(a.teacherId))
      );
      const byDeptOrAsn = activeTeachers.filter(
        (t) => assignedIds.has(String(t.id))
          || (deptId && String(t.departmentId) === deptId)
          || (deptName && String(t.department || "").trim().toLowerCase() === deptName.trim().toLowerCase())
      );
      filteredTeachers = byDeptOrAsn;
    } else if (deptId || deptName) {
      filteredTeachers = activeTeachers.filter(
        (t) => (deptId && String(t.departmentId) === deptId)
          || (deptName && String(t.department || "").trim().toLowerCase() === deptName.trim().toLowerCase())
      );
    } else if (progId) {
      const progDeptIds = new Set(departments.filter((d) => String(d.programId) === progId).map((d) => String(d.id)));
      const progDeptNames = new Set(departments.filter((d) => String(d.programId) === progId).map((d) => d.name.toLowerCase()));
      filteredTeachers = activeTeachers.filter(
        (t) => progDeptIds.has(String(t.departmentId)) || progDeptNames.has(String(t.department || "").trim().toLowerCase())
      );
    }
    populateSelect(
      teacherSelect,
      filteredTeachers,
      filteredTeachers.length ? "Select teacher..." : "No matching teachers",
      (t) => t.id,
      (t) => `${t.name} (${t.department || "General"})`
    );
    if (preserveTeacher && filteredTeachers.some((t) => String(t.id) === String(preserveTeacher))) {
      teacherSelect.value = String(preserveTeacher);
    } else if (selectedClass && subjectSelect?.value) {
      const matchedAsn = assignments.find(
        (a) => String(a.classId) === String(selectedClass.id) && a.subjectCode === subjectSelect.value
      );
      if (matchedAsn && filteredTeachers.some((t) => String(t.id) === String(matchedAsn.teacherId))) {
        teacherSelect.value = String(matchedAsn.teacherId);
      }
    }
  };

  const teacherNameOf = (id) => teachers.find((t) => String(t.id) === String(id))?.name || id;
  const subjectLabelOf = (code) => {
    const subj = subjects.find((s) => s.code === code);
    return subj ? `${subj.code} — ${subj.name}` : code;
  };

  const resetForm = () => {
    form.reset();
    editIdInput.value = "";
    heading.textContent = "Add Timetable Period";
    cancelBtn.classList.add("d-none");
    clearFieldErrors(form);
    syncTtDepartments();
    syncTtClasses();
    syncTtSubjectsAndTeachers();
  };

  const getFilteredSlots = () => slots.filter((s) => {
    const searchQ = (filterClassSearch?.value || "").trim().toLowerCase();
    if (searchQ) {
      const label = (ttClassLabelById.get(String(s.classId)) || s.className || "").toLowerCase();
      if (!label.includes(searchQ)) return false;
    }
    if (filterClass?.value && String(s.classId) !== String(filterClass.value)) return false;
    if (filterDay?.value && s.day !== filterDay.value) return false;
    return true;
  }).map((s) => ({
    ...s,
    subjectLabel: subjectLabelOf(s.subjectCode),
    teacherName: teacherNameOf(s.teacherId),
    timeRange: `${s.startTime} - ${s.endTime}`
  }));

  const renderTable = () => {
    const rows = getFilteredSlots();
    const columns = [
      { key: "day", label: "Day" },
      { key: "timeRange", label: "Time" },
      { key: "className", label: "Class", render: (row) => row.className || row.classId },
      { key: "subjectLabel", label: "Subject" },
      { key: "teacherName", label: "Teacher" },
      { key: "room", label: "Room" },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              const cls = classes.find((c) => String(c.id) === String(row.classId));
              editIdInput.value = row.id;
              if (programSelect) programSelect.value = cls?.programId ? String(cls.programId) : "";
              syncTtDepartments(cls?.departmentId ? String(cls.departmentId) : "");
              syncTtClasses(String(row.classId));
              syncTtSubjectsAndTeachers(row.subjectCode, String(row.teacherId));
              daySelect.value = row.day;
              startInput.value = row.startTime;
              endInput.value = row.endTime;
              roomInput.value = row.room || "";
              heading.textContent = `Edit Timetable Period (${row.day} ${row.startTime})`;
              cancelBtn.classList.remove("d-none");
              clearFieldErrors(form);
            }
          },
          {
            label: "Delete",
            variant: "outline-danger",
            onClick: async () => {
              const ok = await showConfirmModal({
                title: "Delete Timetable Slot",
                message: `Remove ${row.subjectCode} for ${row.classId} on ${row.day} (${row.timeRange})?`,
                confirmText: "Delete",
                variant: "danger"
              });
              if (!ok) return;
              try {
                await deleteAdminTimetableSlot(row.id);
                const idx = slots.findIndex((item) => item.id === row.id);
                if (idx >= 0) slots.splice(idx, 1);
                renderTable();
                showToast({ message: "Timetable slot removed.", type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Delete Failed" });
              }
            }
          }
        ])
      }
    ];

    if (!table) {
      table = createDataTable({
        container: tableHost,
        columns,
        rows,
        pageSize: 8,
        searchPlaceholder: "Search subject, teacher, or room...",
        emptyMessage: "No timetable periods match the selected filters."
      });
    } else {
      table.updateRows(rows);
    }
  };

  const load = async () => {
    if (!table) renderLoadingState(tableHost, 4);
    try {
      const data = await getAdminTimetable();
      slots = (data.items || []).map((s) => ({ ...s }));
      programs = data.programs || [];
      departments = data.departments || [];
      classes = data.classes || [];
      subjects = data.subjects || [];
      teachers = data.teachers || [];
      assignments = data.assignments || [];

      populateSelect(
        programSelect,
        programs.filter((p) => String(p.status).toLowerCase() !== "inactive"),
        "All Courses / Programs",
        (p) => p.id,
        (p) => p.name
      );
      syncTtDepartments();
      syncTtClasses();
      syncTtSubjectsAndTeachers();
      ttClassIdByLabel.clear();
      ttClassLabelById.clear();
      classes.forEach((c) => {
        const label = `${c.name || c.batch}${c.department ? ` — ${c.programme || ""} / ${c.department}` : ""} (${c.semesterLabel || c.semester})`;
        ttClassIdByLabel.set(label, String(c.id));
        ttClassLabelById.set(String(c.id), label);
      });
      const syncTtFilterClassSelect = () => {
        const q = (filterClassSearch?.value || "").trim().toLowerCase();
        const prev = filterClass?.value || "";
        const list = q
          ? classes.filter((c) => (ttClassLabelById.get(String(c.id)) || "").toLowerCase().includes(q))
          : classes;
        populateSelect(
          filterClass,
          list,
          "All Classes",
          (c) => c.id,
          (c) => `${c.name || c.batch}${c.department ? ` — ${c.department}` : ""}`
        );
        if (prev && list.some((c) => String(c.id) === String(prev))) {
          filterClass.value = prev;
        }
      };
      syncTtFilterClassSelect();
      filterClassSearch?.addEventListener("input", () => {
        syncTtFilterClassSelect();
        renderTable();
      });
      renderTable();
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Timetable" });
      renderErrorState(tableHost, err.message, load);
      table = null;
    }
  };

  programSelect?.addEventListener("change", () => {
    syncTtDepartments();
    syncTtClasses();
    syncTtSubjectsAndTeachers();
  });
  departmentSelect?.addEventListener("change", () => {
    syncTtClasses();
    syncTtSubjectsAndTeachers();
  });
  classSelect?.addEventListener("change", () => syncTtSubjectsAndTeachers());
  subjectSelect?.addEventListener("change", () => {
    const selectedClass = classes.find((c) => String(c.id) === String(classSelect?.value || ""));
    if (!selectedClass || !subjectSelect.value || !teacherSelect) return;
    const matchedAsn = assignments.find(
      (a) => String(a.classId) === String(selectedClass.id) && a.subjectCode === subjectSelect.value
    );
    if (matchedAsn) teacherSelect.value = String(matchedAsn.teacherId);
  });
  cancelBtn?.addEventListener("click", resetForm);
  filterClass?.addEventListener("change", renderTable);
  filterDay?.addEventListener("change", renderTable);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const requiredOk = validateRequiredFields(form);
    const rangeOk = validateTimeRange(startInput, endInput);
    if (!requiredOk || !rangeOk) return;

    const overlap = slots.find(
      (s) =>
        String(s.id) !== String(editIdInput.value) &&
        s.day === daySelect.value &&
        s.startTime < endInput.value &&
        startInput.value < s.endTime &&
        (String(s.classId) === String(classSelect.value) || String(s.teacherId) === String(teacherSelect.value))
    );
    if (overlap) {
      const reason = String(overlap.classId) === String(classSelect.value)
        ? `Class ${classSelect.value} already has a scheduled period (${overlap.startTime} - ${overlap.endTime}) on ${daySelect.value}.`
        : `${teacherNameOf(teacherSelect.value)} is already assigned (${overlap.startTime} - ${overlap.endTime}) on ${daySelect.value}.`;
      showFieldError(startInput, reason);
      showToast({ title: "Schedule Conflict", message: reason, type: "warning" });
      return;
    }

    setFormPending(saveBtn, true, "Saving...");
    try {
      const payload = {
        classId: classSelect.value,
        subjectCode: subjectSelect.value,
        teacherId: teacherSelect.value,
        day: daySelect.value,
        startTime: startInput.value,
        endTime: endInput.value,
        room: roomInput.value.trim() || "TBD",
        status: "Active"
      };
      const res = await saveAdminTimetableSlot(editIdInput.value, payload);
      const saved = res?.item || { id: editIdInput.value || `TT-${Date.now()}`, ...payload };
      if (editIdInput.value) {
        const idx = slots.findIndex((s) => s.id === editIdInput.value);
        if (idx >= 0) slots[idx] = { ...slots[idx], ...saved };
        showToast({ title: "Period Updated", message: `${payload.day} ${payload.startTime} updated.`, type: "success" });
      } else {
        slots.unshift(saved);
        showToast({ title: "Period Scheduled", message: `${payload.subjectCode} added for ${payload.classId}.`, type: "success" });
      }
      resetForm();
      renderTable();
    } catch (err) {
      handleApiError(err, { form, title: "Save Failed" });
    } finally {
      setFormPending(saveBtn, false);
    }
  });

  await load();
}

/* ==========================================================================
   Weekends, Holidays & Schedule Exceptions
   ========================================================================== */

async function initHolidays() {
  const weekendForm = document.getElementById("adminWeekendForm");
  const satCheck = document.getElementById("weekendSatCheck");
  const sunCheck = document.getElementById("weekendSunCheck");
  const saveWeekendBtn = document.getElementById("saveWeekendBtn");

  const holidayForm = document.getElementById("adminHolidayForm");
  const tableHost = document.getElementById("adminHolidaysTable");
  if (!holidayForm || !tableHost) return;

  const editIdInput = document.getElementById("holidayEditId");
  const dateInput = document.getElementById("holidayDateInput");
  const titleInput = document.getElementById("holidayTitleInput");
  const typeInput = document.getElementById("holidayTypeInput");
  const scopeInput = document.getElementById("holidayScopeInput");
  const noteInput = document.getElementById("holidayNoteInput");
  const heading = document.getElementById("holidayFormHeading");
  const cancelBtn = document.getElementById("cancelHolidayEditBtn");
  const saveBtn = document.getElementById("saveHolidayBtn");

  let holidays = [];
  let table = null;

  const resetForm = () => {
    holidayForm.reset();
    scopeInput.value = "All Classes";
    editIdInput.value = "";
    heading.textContent = "Add Holiday or Schedule Exception";
    cancelBtn.classList.add("d-none");
    clearFieldErrors(holidayForm);
  };

  const renderTable = () => {
    const columns = [
      { key: "date", label: "Date" },
      { key: "title", label: "Title" },
      {
        key: "type",
        label: "Type",
        render: (row) => {
          const isWorking = row.type === "Working Exception";
          const badge = createEl("span", `sc-badge ${isWorking ? "sc-badge-present" : "sc-badge-cancelled"}`);
          badge.textContent = row.type;
          return badge;
        }
      },
      { key: "scope", label: "Scope" },
      { key: "note", label: "Note" },
      {
        key: "actions",
        label: "Actions",
        render: (row) => createActionButtons([
          {
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              editIdInput.value = row.id;
              dateInput.value = row.date;
              titleInput.value = row.title;
              typeInput.value = row.type;
              scopeInput.value = row.scope;
              noteInput.value = row.note || "";
              heading.textContent = `Edit Entry (${row.date})`;
              cancelBtn.classList.remove("d-none");
              clearFieldErrors(holidayForm);
            }
          },
          {
            label: "Delete",
            variant: "outline-danger",
            onClick: async () => {
              const ok = await showConfirmModal({
                title: "Delete Holiday / Exception",
                message: `Remove "${row.title}" (${row.date})?`,
                confirmText: "Delete",
                variant: "danger"
              });
              if (!ok) return;
              try {
                await deleteAdminHoliday(row.id);
                const idx = holidays.findIndex((h) => h.id === row.id);
                if (idx >= 0) holidays.splice(idx, 1);
                renderTable();
                showToast({ message: "Holiday/exception removed.", type: "info" });
              } catch (err) {
                handleApiError(err, { title: "Delete Failed" });
              }
            }
          }
        ])
      }
    ];

    if (!table) {
      table = createDataTable({
        container: tableHost,
        columns,
        rows: holidays,
        pageSize: 8,
        searchPlaceholder: "Search holiday, date, or scope...",
        emptyMessage: "No holidays or schedule exceptions configured."
      });
    } else {
      table.updateRows(holidays);
    }
  };

  const load = async () => {
    if (!table) renderLoadingState(tableHost, 4);
    try {
      const data = await getAdminHolidays();
      const weekend = data.weekendSettings || { saturdayOff: true, sundayOff: true };
      if (satCheck) satCheck.checked = Boolean(weekend.saturdayOff);
      if (sunCheck) sunCheck.checked = Boolean(weekend.sundayOff);
      holidays = (data.items || []).map((h) => ({ ...h }));
      renderTable();
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Holidays" });
      renderErrorState(tableHost, err.message, load);
      table = null;
    }
  };

  weekendForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    setFormPending(saveWeekendBtn, true, "Saving...");
    try {
      const payload = {
        saturdayOff: Boolean(satCheck?.checked),
        sundayOff: Boolean(sunCheck?.checked)
      };
      await saveAdminWeekendPolicy(payload);
      showToast({
        title: "Weekend Policy Saved",
        message: `Saturday off: ${payload.saturdayOff ? "Yes" : "No"}, Sunday off: ${payload.sundayOff ? "Yes" : "No"}.`,
        type: "success"
      });
    } catch (err) {
      handleApiError(err, { title: "Save Failed" });
    } finally {
      setFormPending(saveWeekendBtn, false);
    }
  });

  cancelBtn?.addEventListener("click", resetForm);

  holidayForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(holidayForm)) return;

    setFormPending(saveBtn, true, "Saving...");
    try {
      const payload = {
        date: dateInput.value,
        title: titleInput.value.trim(),
        type: typeInput.value,
        scope: scopeInput.value.trim(),
        note: noteInput.value.trim() || "—"
      };
      const res = await saveAdminHoliday(editIdInput.value, payload);
      const saved = res?.item || { id: editIdInput.value || `HOL-${Date.now()}`, ...payload };
      if (editIdInput.value) {
        const idx = holidays.findIndex((h) => h.id === editIdInput.value);
        if (idx >= 0) holidays[idx] = { ...holidays[idx], ...saved };
        showToast({ title: "Entry Updated", message: `${payload.title} updated.`, type: "success" });
      } else {
        holidays.unshift(saved);
        showToast({ title: "Entry Added", message: `${payload.title} (${payload.date}) saved.`, type: "success" });
      }
      resetForm();
      renderTable();
    } catch (err) {
      handleApiError(err, { form: holidayForm, title: "Save Failed" });
    } finally {
      setFormPending(saveBtn, false);
    }
  });

  await load();
}

/* ==========================================================================
   Institution-Wide Reports
   ========================================================================== */

async function initReports() {
  const statsHost = document.getElementById("adminReportStatsRow");
  const filterHost = document.getElementById("adminReportFilters");
  const tableHost = document.getElementById("adminReportTable");
  const programFilter = document.getElementById("reportClassFilter");
  const departmentFilter = document.getElementById("reportDepartmentFilter");
  const semesterFilter = document.getElementById("reportSemesterFilter");
  const sectionFilter = document.getElementById("reportSectionFilter");
  const teacherFilter = document.getElementById("reportTeacherFilter");
  const printBtn = document.getElementById("adminPrintReportBtn");
  const downloadBtn = document.getElementById("adminDownloadReportBtn");
  if (!filterHost || !tableHost) return;

  let barValues = {};
  let filteredRows = [];
  let visibleRows = [];
  let table = null;
  let dropdownsReady = false;
  let catalogState = { programs: [], departments: [], semesters: [], classes: [], teachers: [], assignments: [] };

  const renderSummaryCards = (rows) => {
    if (!statsHost) return;
    const conducted = rows.filter((r) => r.sessionState === "Conducted");
    const cancelled = rows.filter((r) => r.sessionState === "Not Conducted");
    const avgPct = conducted.length
      ? Math.round(conducted.reduce((acc, r) => acc + (r.percentage || 0), 0) / conducted.length)
      : 0;

    const cards = [
      { label: "Conducted Sessions", value: conducted.length, icon: "bi-journal-check", accent: "primary" },
      { label: "Avg Attendance %", value: `${avgPct}%`, icon: "bi-graph-up", accent: "present" },
      { label: "Not Conducted (Excluded)", value: cancelled.length, icon: "bi-slash-circle", accent: "orange" }
    ];
    const frag = document.createDocumentFragment();
    cards.forEach((c) => {
      const col = createEl("div", "col-12 col-md-4");
      col.appendChild(createStatCard(c));
      frag.appendChild(col);
    });
    statsHost.replaceChildren(frag);
  };

  const syncVisibleState = (rows) => {
    visibleRows = rows;
    renderSummaryCards(rows);
    if (downloadBtn) downloadBtn.disabled = rows.length === 0;
  };

  const getCombinedFilters = () => ({
    ...barValues,
    programId: programFilter?.value || "",
    departmentId: departmentFilter?.value || "",
    termId: semesterFilter?.value || "",
    section: sectionFilter?.value || "",
    teacherId: teacherFilter?.value || ""
  });

  const syncCascadingDropdowns = () => {
    const selProgram = programFilter?.value || "";
    const filteredDepts = selProgram
      ? catalogState.departments.filter((d) => String(d.programId) === String(selProgram))
      : catalogState.departments;
    populateSelect(
      departmentFilter,
      filteredDepts,
      "All Departments",
      (d) => d.id,
      (d) => d.code ? `${d.code} — ${d.name}` : d.name,
      departmentFilter?.value || ""
    );

    const selDept = departmentFilter?.value || "";
    const filteredSems = catalogState.semesters.filter(
      (s) => (!selProgram || String(s.programId) === String(selProgram))
        && (!selDept || String(s.departmentId) === String(selDept))
    );
    const deptMap = new Map(catalogState.departments.map((d) => [String(d.id), d.code || d.name]));
    populateSelect(
      semesterFilter,
      filteredSems,
      "All Semesters",
      (s) => s.id,
      (s) => {
        const deptLabel = !selDept && s.departmentId ? deptMap.get(String(s.departmentId)) : "";
        return deptLabel ? `${s.name} (${deptLabel})` : s.name;
      },
      semesterFilter?.value || ""
    );

    const selSem = semesterFilter?.value || "";
    const matchingClasses = catalogState.classes.filter(
      (c) => (!selProgram || String(c.programId) === String(selProgram))
        && (!selDept || String(c.departmentId) === String(selDept))
        && (!selSem || String(c.termId) === String(selSem))
    );
    const uniqueSections = [...new Set(matchingClasses.map((c) => c.section).filter(Boolean))].sort();
    populateSelect(
      sectionFilter,
      uniqueSections.map((sec) => ({ id: sec, label: sec })),
      "All Sections",
      (s) => s.id,
      (s) => s.label,
      sectionFilter?.value || ""
    );

    const selSection = sectionFilter?.value || "";
    const scopedClasses = selSection
      ? matchingClasses.filter((c) => String(c.section) === String(selSection))
      : matchingClasses;
    const scopedClassIds = new Set(scopedClasses.map((c) => String(c.id)));
    const deptIdsInProgram = new Set(filteredDepts.map((d) => String(d.id)));
    const assignedTeacherIds = new Set(
      catalogState.assignments
        .filter((a) => scopedClassIds.has(String(a.classId)))
        .map((a) => String(a.teacherId))
    );
    const filteredTeachers = catalogState.teachers.filter((t) => {
      if (!selProgram && !selDept && !selSem && !selSection) return true;
      if (assignedTeacherIds.has(String(t.id))) return true;
      if (selDept) return String(t.departmentId) === String(selDept);
      if (selProgram) return deptIdsInProgram.has(String(t.departmentId));
      return false;
    });
    populateSelect(
      teacherFilter,
      filteredTeachers,
      "All Teachers",
      (t) => t.id,
      (t) => t.name,
      teacherFilter?.value || ""
    );
  };

  const load = async () => {
    if (!table) renderLoadingState(tableHost, 4);
    try {
      if (!dropdownsReady) {
        const overviewData = await getAdminClassesAndAssignments();
        catalogState = {
          programs: overviewData.programs || [],
          departments: overviewData.departments || [],
          semesters: overviewData.semesters || [],
          classes: overviewData.classes || [],
          teachers: overviewData.teachers || [],
          assignments: overviewData.assignments || []
        };

        populateSelect(
          programFilter,
          catalogState.programs,
          "All Classes",
          (p) => p.id,
          (p) => p.code ? `${p.code} — ${p.name}` : p.name
        );
        syncCascadingDropdowns();

        createFilterBar({
          container: filterHost,
          showDateRange: false,
          showMonth: false,
          showPeriodMode: true,
          periodOptions: [
            { value: "session", label: "Semester wise" },
            { value: "date", label: "Day wise" },
            { value: "weekly", label: "Weekly" },
            { value: "monthly", label: "Monthly" }
          ],
          onReset: () => {
            if (programFilter) programFilter.value = "";
            if (departmentFilter) departmentFilter.value = "";
            if (semesterFilter) semesterFilter.value = "";
            if (sectionFilter) sectionFilter.value = "";
            if (teacherFilter) teacherFilter.value = "";
            syncCascadingDropdowns();
            table?.clearSearch();
          },
          onChange: (values) => {
            barValues = values;
            load();
          }
        });
        dropdownsReady = true;
      }

      const data = await getAdminReports(getCombinedFilters());
      filteredRows = data.records || [];

      if (!table) {
        table = createDataTable({
          container: tableHost,
          columns: [
            { key: "date", label: "Date" },
            { key: "className", label: "Class" },
            { key: "subjectCode", label: "Code" },
            { key: "subject", label: "Subject" },
            { key: "teacherName", label: "Teacher" },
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
          rows: filteredRows,
          pageSize: 8,
          searchPlaceholder: "Search class, subject, or teacher...",
          emptyMessage: "No institution report records match the selected filters.",
          onFilterChange: syncVisibleState
        });
      } else {
        table.updateRows(filteredRows);
      }
    } catch (err) {
      handleApiError(err, { title: "Unable to Load Reports" });
      renderErrorState(tableHost, err.message, load);
      syncVisibleState([]);
      table = null;
    }
  };

  [programFilter, departmentFilter, semesterFilter, sectionFilter].forEach((el) => {
    el?.addEventListener("change", () => {
      syncCascadingDropdowns();
      load();
    });
  });
  teacherFilter?.addEventListener("change", load);

  printBtn?.addEventListener("click", () => window.print());

  downloadBtn?.addEventListener("click", async () => {
    if (!visibleRows.length) {
      showToast({ message: "No report records available to export.", type: "warning" });
      return;
    }
    setFormPending(downloadBtn, true, "Exporting...");
    try {
      await exportAdminReport(getCombinedFilters(), visibleRows);
      showToast({ message: "Institution report CSV downloaded.", type: "success" });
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
   System Settings
   ========================================================================== */

async function initSettings() {
  const form = document.getElementById("adminSettingsForm");
  if (!form) return;

  const instInput = document.getElementById("settingInstitutionName");
  const tzInput = document.getElementById("settingTimezone");
  const yearInput = document.getElementById("settingAcademicYear");
  const minAttInput = document.getElementById("settingMinAttendance");
  const qrInput = document.getElementById("settingQrRotation");
  const corrInput = document.getElementById("settingCorrectionWindow");
  const emailInput = document.getElementById("settingAdminEmail");
  const resetBtn = document.getElementById("resetSettingsBtn");
  const saveBtn = document.getElementById("saveSettingsBtn");

  let defaultSettings = {};
  let baselineSettings = {};

  const applyValues = (s) => {
    instInput.value = s.institutionName || "";
    tzInput.value = s.timezone || "Asia/Kolkata";
    yearInput.value = s.academicYear || "";
    minAttInput.value = s.minAttendancePct !== undefined ? String(s.minAttendancePct) : "";
    qrInput.value = s.qrRotationSeconds !== undefined ? String(s.qrRotationSeconds) : "";
    corrInput.value = s.allowLateCorrectionHours !== undefined ? String(s.allowLateCorrectionHours) : "";
    emailInput.value = s.adminEmail || "";
    clearFieldErrors(form);
  };

  try {
    const data = await getAdminSettings();
    defaultSettings = { ...(data.settings || {}) };
    baselineSettings = { ...defaultSettings };
    applyValues(baselineSettings);
  } catch (err) {
    handleApiError(err, { title: "Unable to Load Settings" });
  }

  resetBtn?.addEventListener("click", () => {
    applyValues(defaultSettings);
    showToast({ message: "Settings restored to default values.", type: "info" });
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const requiredOk = validateRequiredFields(form);
    const formatsOk = validateFieldFormats(form);
    if (!requiredOk || !formatsOk) return;

    setFormPending(saveBtn, true, "Saving...");
    try {
      const payload = {
        institutionName: instInput.value.trim(),
        timezone: tzInput.value,
        academicYear: yearInput.value.trim(),
        minAttendancePct: Number(minAttInput.value),
        qrRotationSeconds: Number(qrInput.value),
        allowLateCorrectionHours: Number(corrInput.value),
        adminEmail: emailInput.value.trim()
      };
      const res = await saveAdminSettings(payload);
      baselineSettings = res?.settings || payload;
      showToast({
        title: "Settings Saved",
        message: res?.devPreview
          ? "Preview updated in development mode (connect backend API to persist)."
          : "System settings saved.",
        type: "success"
      });
    } catch (err) {
      handleApiError(err, {
        form,
        fieldMap: {
          institutionName: "settingInstitutionName",
          timezone: "settingTimezone",
          academicYear: "settingAcademicYear",
          minAttendancePct: "settingMinAttendance",
          qrRotationSeconds: "settingQrRotation",
          allowLateCorrectionHours: "settingCorrectionWindow",
          adminEmail: "settingAdminEmail"
        },
        title: "Save Failed"
      });
    } finally {
      setFormPending(saveBtn, false);
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  const { role, page } = document.body.dataset;
  if (role !== "admin") return;

  if (page === "dashboard") initDashboard();
  if (page === "students") initStudents();
  if (page === "teachers") initTeachers();
  if (page === "classes") initClassesAndAssignments();
  if (page === "subjects") initSubjectsAndSemesters();
  if (page === "timetable") initTimetable();
  if (page === "holidays") initHolidays();
  if (page === "reports") initReports();
  if (page === "settings") initSettings();
});
