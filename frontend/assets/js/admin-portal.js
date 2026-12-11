/**
 * Super Admin Portal Module
 * Powers dashboard, trend charts, student/teacher/class/subject/semester CRUD,
 * teacher assignments, timetable, holidays/exceptions, institution reports, and settings.
 */

import { MOCK_CONFIG, MOCK_SUMMARIES, MOCK_USERS, MOCK_ADMIN_DATA } from "./mock-data.js";
import { createStatCard, createStatusBadge, createProgressRing } from "./components/cards.js";
import { createDataTable } from "./components/data-table.js";
import { createFilterBar } from "./components/filters.js";
import { renderEmptyState, showConfirmModal, showToast } from "./components/feedback.js";
import { validateRequiredFields, validateTimeRange, clearFieldErrors, setFormPending } from "./forms.js";
import { CHART_COLORS, renderTrendChart } from "./charts.js";
import { apiRequest } from "./api.js";

function createEl(tag, className = "", text = null) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== null) el.textContent = text;
  return el;
}

function createRecordStatusBadge(status) {
  const isActive = String(status).toLowerCase() === "active";
  const badge = createEl("span", `sc-badge ${isActive ? "sc-badge-present" : "sc-badge-not-marked"}`);
  const icon = createEl("i", `bi ${isActive ? "bi-check-circle-fill" : "bi-pause-circle"}`);
  icon.setAttribute("aria-hidden", "true");
  badge.append(icon, document.createTextNode(status));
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

function populateSelect(selectEl, items, placeholder, getValue, getLabel) {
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
}

/* ==========================================================================
   Super Admin Dashboard
   ========================================================================== */

function initDashboard() {
  const adminUser = MOCK_USERS.admin;
  const summary = MOCK_SUMMARIES.admin;
  const { overviewBreakdown, trendByRange, recentActivity } = MOCK_ADMIN_DATA;

  const welcomeName = document.getElementById("adminWelcomeName");
  const welcomeMeta = document.getElementById("adminWelcomeMeta");
  if (welcomeName) welcomeName.textContent = `Welcome, ${adminUser.name}`;
  if (welcomeMeta) {
    welcomeMeta.textContent = `${adminUser.title} • ${MOCK_CONFIG.institutionName} • Timezone: ${MOCK_CONFIG.timezone}`;
  }

  const statsHost = document.getElementById("adminStatsRow");
  if (statsHost) {
    const cards = [
      { label: "Total Students", value: summary.totalStudents, icon: "bi-mortarboard", accent: "primary" },
      { label: "Total Teachers", value: summary.totalTeachers, icon: "bi-person-badge", accent: "teal" },
      { label: "Overall Attendance", value: `${summary.overallAttendance}%`, icon: "bi-percent", accent: "present" },
      { label: "Total Classes", value: summary.totalClasses, icon: "bi-diagram-3", accent: "purple" }
    ];
    const frag = document.createDocumentFragment();
    cards.forEach((c) => {
      const col = createEl("div", "col-12 col-sm-6 col-xl-3");
      col.appendChild(createStatCard(c));
      frag.appendChild(col);
    });
    statsHost.replaceChildren(frag);
  }

  const ringHost = document.getElementById("adminAttendanceOverview");
  if (ringHost) {
    ringHost.replaceChildren(
      createProgressRing({
        percentage: summary.overallAttendance,
        caption: "Institution",
        breakdown: [
          { key: "present", label: "Present", count: overviewBreakdown.present },
          { key: "absent", label: "Absent", count: overviewBreakdown.absent },
          { key: "not-marked", label: "Not Marked", count: overviewBreakdown.notMarked }
        ]
      })
    );
  }

  const chartHost = document.getElementById("adminTrendChart");
  const rangeSelect = document.getElementById("adminTrendRangeSelect");
  let activeChart = null;

  const drawChart = (rangeKey) => {
    if (!chartHost) return;
    if (activeChart && typeof activeChart.destroy === "function") {
      activeChart.destroy();
      activeChart = null;
    }
    const dataset = trendByRange[rangeKey] || trendByRange["7d"];
    activeChart = renderTrendChart({
      container: chartHost,
      type: "line",
      labels: dataset.labels,
      datasets: [
        {
          label: "Attendance %",
          data: dataset.attendance,
          borderColor: CHART_COLORS.primary,
          backgroundColor: "rgba(23, 105, 232, 0.14)",
          fill: true,
          tension: 0.3
        }
      ],
      ariaLabel: `Institutional attendance trend (${rangeKey})`
    });
  };

  rangeSelect?.addEventListener("change", (e) => drawChart(e.target.value));
  drawChart("7d");

  const activityHost = document.getElementById("adminRecentActivity");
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
        row.append(left, createStatusBadge(act.status));
        frag.appendChild(row);
      });
      activityHost.replaceChildren(frag);
    }
  }
}

/* ==========================================================================
   Student Management (List / Add / Edit / Deactivate)
   ========================================================================== */

function initStudents() {
  const form = document.getElementById("adminStudentForm");
  const tableHost = document.getElementById("adminStudentsTable");
  if (!form || !tableHost) return;

  const editIdInput = document.getElementById("studentEditId");
  const rollInput = document.getElementById("studentRollInput");
  const nameInput = document.getElementById("studentNameInput");
  const emailInput = document.getElementById("studentEmailInput");
  const classInput = document.getElementById("studentClassInput");
  const statusInput = document.getElementById("studentStatusInput");
  const heading = document.getElementById("studentFormHeading");
  const cancelBtn = document.getElementById("cancelStudentEditBtn");
  const resetBtn = document.getElementById("addStudentResetBtn");
  const saveBtn = document.getElementById("saveStudentBtn");

  populateSelect(
    classInput,
    MOCK_ADMIN_DATA.classes,
    "Select class/batch...",
    (c) => c.id,
    (c) => `${c.batch} — ${c.programme} (${c.semesterLabel})`
  );

  const students = MOCK_ADMIN_DATA.students.map((s) => ({ ...s }));
  let table = null;

  const resetForm = () => {
    form.reset();
    editIdInput.value = "";
    heading.textContent = "Add Student";
    cancelBtn.classList.add("d-none");
    clearFieldErrors(form);
  };

  const renderTable = () => {
    const columns = [
      { key: "rollNumber", label: "Roll No" },
      { key: "name", label: "Full Name" },
      { key: "email", label: "Email" },
      { key: "classId", label: "Batch" },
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
              rollInput.value = row.rollNumber;
              nameInput.value = row.name;
              emailInput.value = row.email;
              classInput.value = row.classId;
              statusInput.value = row.status;
              heading.textContent = `Edit Student (${row.rollNumber})`;
              cancelBtn.classList.remove("d-none");
              clearFieldErrors(form);
              rollInput.focus();
            }
          },
          {
            label: row.status === "Active" ? "Deactivate" : "Activate",
            variant: row.status === "Active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = row.status === "Active" ? "Inactive" : "Active";
              const confirmed = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Student`,
                message: `Set ${row.name} (${row.rollNumber}) status to ${nextStatus}?`,
                confirmText: nextStatus === "Inactive" ? "Deactivate" : "Activate",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!confirmed) return;
              row.status = nextStatus;
              renderTable();
              showToast({ message: `${row.rollNumber} marked ${nextStatus}.`, type: "info" });
            }
          }
        ])
      }
    ];

    if (!table) {
      table = createDataTable({
        container: tableHost,
        columns,
        rows: students,
        pageSize: 8,
        searchPlaceholder: "Search roll number, name, or batch...",
        emptyMessage: "No students registered."
      });
    } else {
      table.updateRows(students);
    }
  };

  resetBtn?.addEventListener("click", () => {
    resetForm();
    rollInput.focus();
  });
  cancelBtn?.addEventListener("click", resetForm);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(form)) return;

    setFormPending(saveBtn, true, "Saving...");
    try {
      const payload = {
        rollNumber: rollInput.value.trim(),
        name: nameInput.value.trim(),
        email: emailInput.value.trim(),
        classId: classInput.value,
        status: statusInput.value
      };

      if (!MOCK_CONFIG.enabled) {
        const endpoint = editIdInput.value
          ? `/admin/students/${encodeURIComponent(editIdInput.value)}`
          : "/admin/students";
        await apiRequest(endpoint, {
          method: editIdInput.value ? "PUT" : "POST",
          body: JSON.stringify(payload)
        });
      }

      if (editIdInput.value) {
        const idx = students.findIndex((s) => s.id === editIdInput.value);
        if (idx >= 0) students[idx] = { ...students[idx], ...payload };
        showToast({ title: "Student Updated", message: `${payload.rollNumber} updated.`, type: "success" });
      } else {
        students.unshift({ id: `STU-${Date.now()}`, ...payload });
        showToast({ title: "Student Added", message: `${payload.name} added to ${payload.classId}.`, type: "success" });
      }
      resetForm();
      renderTable();
    } catch (err) {
      showToast({ title: "Save Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(saveBtn, false);
    }
  });

  renderTable();
}

/* ==========================================================================
   Teacher Management (List / Add / Edit / Deactivate)
   ========================================================================== */

function initTeachers() {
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

  const teachers = MOCK_ADMIN_DATA.teachers.map((t) => ({ ...t }));
  let table = null;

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
              row.status = nextStatus;
              renderTable();
              showToast({ message: `${row.name} marked ${nextStatus}.`, type: "info" });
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

  resetBtn?.addEventListener("click", () => {
    resetForm();
    codeInput.focus();
  });
  cancelBtn?.addEventListener("click", resetForm);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(form)) return;

    setFormPending(saveBtn, true, "Saving...");
    try {
      const payload = {
        employeeCode: codeInput.value.trim(),
        name: nameInput.value.trim(),
        email: emailInput.value.trim(),
        department: deptInput.value.trim(),
        designation: desigInput.value.trim(),
        status: statusInput.value
      };

      if (!MOCK_CONFIG.enabled) {
        const endpoint = editIdInput.value
          ? `/admin/teachers/${encodeURIComponent(editIdInput.value)}`
          : "/admin/teachers";
        await apiRequest(endpoint, {
          method: editIdInput.value ? "PUT" : "POST",
          body: JSON.stringify(payload)
        });
      }

      if (editIdInput.value) {
        const idx = teachers.findIndex((t) => t.id === editIdInput.value);
        if (idx >= 0) teachers[idx] = { ...teachers[idx], ...payload };
        showToast({ title: "Teacher Updated", message: `${payload.name} updated.`, type: "success" });
      } else {
        teachers.unshift({ id: `TCH-${Date.now()}`, ...payload });
        showToast({ title: "Teacher Added", message: `${payload.name} added.`, type: "success" });
      }
      resetForm();
      renderTable();
    } catch (err) {
      showToast({ title: "Save Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(saveBtn, false);
    }
  });

  renderTable();
}

/* ==========================================================================
   Classes, Batches & Teacher/Class/Subject Assignments
   ========================================================================== */

function initClassesAndAssignments() {
  const classForm = document.getElementById("adminClassForm");
  const classesTableHost = document.getElementById("adminClassesTable");
  const assignForm = document.getElementById("adminAssignmentForm");
  const assignTableHost = document.getElementById("adminAssignmentsTable");
  if (!classForm || !classesTableHost) return;

  const classEditId = document.getElementById("classEditId");
  const programmeInput = document.getElementById("classProgrammeInput");
  const semesterInput = document.getElementById("classSemesterInput");
  const batchInput = document.getElementById("classBatchInput");
  const capacityInput = document.getElementById("classCapacityInput");
  const classHeading = document.getElementById("classFormHeading");
  const cancelClassBtn = document.getElementById("cancelClassEditBtn");
  const saveClassBtn = document.getElementById("saveClassBtn");

  const assignTeacherSelect = document.getElementById("assignTeacherSelect");
  const assignClassSelect = document.getElementById("assignClassSelect");
  const assignSubjectSelect = document.getElementById("assignSubjectSelect");
  const saveAssignmentBtn = document.getElementById("saveAssignmentBtn");

  const classes = MOCK_ADMIN_DATA.classes.map((c) => ({ ...c }));
  const assignments = MOCK_ADMIN_DATA.assignments.map((a) => ({ ...a }));

  populateSelect(
    semesterInput,
    MOCK_ADMIN_DATA.semesters,
    "Select semester...",
    (s) => s.id,
    (s) => s.name
  );
  populateSelect(
    assignTeacherSelect,
    MOCK_ADMIN_DATA.teachers.filter((t) => t.status === "Active"),
    "Select teacher...",
    (t) => t.id,
    (t) => `${t.name} (${t.department})`
  );
  populateSelect(
    assignSubjectSelect,
    MOCK_ADMIN_DATA.subjects,
    "Select subject...",
    (s) => s.code,
    (s) => `${s.code} — ${s.name}`
  );

  const syncClassDropdown = () => {
    populateSelect(
      assignClassSelect,
      classes,
      "Select class/batch...",
      (c) => c.id,
      (c) => `${c.batch} — ${c.programme} (${c.semesterLabel})`
    );
  };
  syncClassDropdown();

  let classesTable = null;
  let assignTable = null;

  const resetClassForm = () => {
    classForm.reset();
    classEditId.value = "";
    classHeading.textContent = "Add Class / Batch";
    cancelClassBtn.classList.add("d-none");
    clearFieldErrors(classForm);
  };

  const renderClasses = () => {
    const columns = [
      { key: "batch", label: "Batch" },
      { key: "programme", label: "Programme" },
      { key: "semesterLabel", label: "Semester" },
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
            label: "Edit",
            variant: "outline-primary",
            onClick: () => {
              classEditId.value = row.id;
              programmeInput.value = row.programme;
              semesterInput.value = row.semester;
              batchInput.value = row.batch;
              capacityInput.value = String(row.capacity);
              classHeading.textContent = `Edit Class (${row.batch})`;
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
              row.status = nextStatus;
              renderClasses();
              showToast({ message: `Batch ${row.batch} marked ${nextStatus}.`, type: "info" });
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
        searchPlaceholder: "Search programme, batch, or semester...",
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
      { key: "classId", label: "Class / Batch" },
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
              const idx = assignments.findIndex((a) => a.id === row.id);
              if (idx >= 0) assignments.splice(idx, 1);
              renderAssignments();
              showToast({ message: "Assignment removed.", type: "info" });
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

  cancelClassBtn?.addEventListener("click", resetClassForm);

  classForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(classForm)) return;

    setFormPending(saveClassBtn, true, "Saving...");
    try {
      const semObj = MOCK_ADMIN_DATA.semesters.find((s) => s.id === semesterInput.value);
      const payload = {
        programme: programmeInput.value.trim(),
        semester: semesterInput.value,
        semesterLabel: semObj ? semObj.name : semesterInput.value,
        batch: batchInput.value.trim(),
        capacity: Number(capacityInput.value) || 60
      };

      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/admin/classes", { method: "POST", body: JSON.stringify(payload) });
      }

      if (classEditId.value) {
        const idx = classes.findIndex((c) => c.id === classEditId.value);
        if (idx >= 0) classes[idx] = { ...classes[idx], ...payload };
        showToast({ title: "Class Updated", message: `Batch ${payload.batch} updated.`, type: "success" });
      } else {
        classes.unshift({ id: payload.batch, status: "Active", ...payload });
        showToast({ title: "Class Added", message: `Batch ${payload.batch} created.`, type: "success" });
      }
      resetClassForm();
      syncClassDropdown();
      renderClasses();
    } catch (err) {
      showToast({ title: "Save Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(saveClassBtn, false);
    }
  });

  assignForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(assignForm)) return;

    const teacher = MOCK_ADMIN_DATA.teachers.find((t) => t.id === assignTeacherSelect.value);
    const subject = MOCK_ADMIN_DATA.subjects.find((s) => s.code === assignSubjectSelect.value);
    const classId = assignClassSelect.value;
    if (!teacher || !subject) return;

    const duplicate = assignments.some(
      (a) => a.teacherId === teacher.id && a.classId === classId && a.subjectCode === subject.code
    );
    if (duplicate) {
      showToast({ message: "This teacher-class-subject assignment already exists.", type: "warning" });
      return;
    }

    setFormPending(saveAssignmentBtn, true, "Assigning...");
    try {
      const entry = {
        id: `ASN-${Date.now()}`,
        teacherId: teacher.id,
        teacherName: teacher.name,
        classId,
        subjectCode: subject.code,
        subjectName: subject.name,
        status: "Active"
      };
      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/admin/assignments", { method: "POST", body: JSON.stringify(entry) });
      }
      assignments.unshift(entry);
      assignForm.reset();
      clearFieldErrors(assignForm);
      renderAssignments();
      showToast({
        title: "Assignment Saved",
        message: `${teacher.name} assigned to ${subject.code} (${classId}).`,
        type: "success"
      });
    } catch (err) {
      showToast({ title: "Assignment Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(saveAssignmentBtn, false);
    }
  });

  renderClasses();
  renderAssignments();
}

/* ==========================================================================
   Subjects & Semesters Management
   ========================================================================== */

function initSubjectsAndSemesters() {
  const subjectForm = document.getElementById("adminSubjectForm");
  const subjectsHost = document.getElementById("adminSubjectsTable");
  const semesterForm = document.getElementById("adminSemesterForm");
  const semestersHost = document.getElementById("adminSemestersTable");
  if (!subjectForm || !subjectsHost) return;

  const subjectEditId = document.getElementById("subjectEditId");
  const subjectCodeInput = document.getElementById("subjectCodeInput");
  const subjectNameInput = document.getElementById("subjectNameInput");
  const subjectSemesterInput = document.getElementById("subjectSemesterInput");
  const subjectCreditsInput = document.getElementById("subjectCreditsInput");
  const subjectHeading = document.getElementById("subjectFormHeading");
  const cancelSubjectBtn = document.getElementById("cancelSubjectEditBtn");
  const saveSubjectBtn = document.getElementById("saveSubjectBtn");

  const semesterEditId = document.getElementById("semesterEditId");
  const semesterCodeInput = document.getElementById("semesterCodeInput");
  const semesterNameInput = document.getElementById("semesterNameInput");
  const semesterYearInput = document.getElementById("semesterYearInput");
  const semesterStatusInput = document.getElementById("semesterStatusInput");
  const semesterHeading = document.getElementById("semesterFormHeading");
  const cancelSemesterBtn = document.getElementById("cancelSemesterEditBtn");
  const saveSemesterBtn = document.getElementById("saveSemesterBtn");

  const subjects = MOCK_ADMIN_DATA.subjects.map((s) => ({ ...s }));
  const semesters = MOCK_ADMIN_DATA.semesters.map((s) => ({ ...s }));

  const syncSemesterDropdown = () => {
    populateSelect(
      subjectSemesterInput,
      semesters,
      "Select semester...",
      (s) => s.id,
      (s) => `${s.name} (${s.academicYear})`
    );
  };
  syncSemesterDropdown();

  let subjectsTable = null;
  let semestersTable = null;

  const resetSubjectForm = () => {
    subjectForm.reset();
    subjectEditId.value = "";
    subjectHeading.textContent = "Add Subject";
    cancelSubjectBtn.classList.add("d-none");
    clearFieldErrors(subjectForm);
  };

  const resetSemesterForm = () => {
    semesterForm.reset();
    semesterEditId.value = "";
    semesterHeading.textContent = "Add Semester";
    cancelSemesterBtn.classList.add("d-none");
    clearFieldErrors(semesterForm);
  };

  const renderSubjects = () => {
    const columns = [
      { key: "code", label: "Code" },
      { key: "name", label: "Subject Name" },
      { key: "semester", label: "Semester" },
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
              subjectEditId.value = row.id;
              subjectCodeInput.value = row.code;
              subjectNameInput.value = row.name;
              subjectSemesterInput.value = row.semester;
              subjectCreditsInput.value = String(row.credits);
              subjectHeading.textContent = `Edit Subject (${row.code})`;
              cancelSubjectBtn.classList.remove("d-none");
              clearFieldErrors(subjectForm);
            }
          },
          {
            label: row.status === "Active" ? "Deactivate" : "Activate",
            variant: row.status === "Active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = row.status === "Active" ? "Inactive" : "Active";
              const ok = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Subject`,
                message: `Change status of ${row.code} (${row.name}) to ${nextStatus}?`,
                confirmText: "Confirm",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!ok) return;
              row.status = nextStatus;
              renderSubjects();
              showToast({ message: `${row.code} marked ${nextStatus}.`, type: "info" });
            }
          }
        ])
      }
    ];

    if (!subjectsTable) {
      subjectsTable = createDataTable({
        container: subjectsHost,
        columns,
        rows: subjects,
        pageSize: 8,
        searchPlaceholder: "Search subject code or name...",
        emptyMessage: "No subjects configured."
      });
    } else {
      subjectsTable.updateRows(subjects);
    }
  };

  const renderSemesters = () => {
    if (!semestersHost) return;
    const columns = [
      { key: "code", label: "Code" },
      { key: "name", label: "Semester" },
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
              semesterEditId.value = row.id;
              semesterCodeInput.value = row.code;
              semesterNameInput.value = row.name;
              semesterYearInput.value = row.academicYear;
              semesterStatusInput.value = row.status;
              semesterHeading.textContent = `Edit Semester (${row.code})`;
              cancelSemesterBtn.classList.remove("d-none");
              clearFieldErrors(semesterForm);
            }
          },
          {
            label: row.status === "Active" ? "Deactivate" : "Activate",
            variant: row.status === "Active" ? "outline-danger" : "outline-success",
            onClick: async () => {
              const nextStatus = row.status === "Active" ? "Inactive" : "Active";
              const ok = await showConfirmModal({
                title: `${nextStatus === "Inactive" ? "Deactivate" : "Activate"} Semester`,
                message: `Change ${row.name} (${row.academicYear}) status to ${nextStatus}?`,
                confirmText: "Confirm",
                variant: nextStatus === "Inactive" ? "danger" : "primary"
              });
              if (!ok) return;
              row.status = nextStatus;
              renderSemesters();
              showToast({ message: `${row.name} marked ${nextStatus}.`, type: "info" });
            }
          }
        ])
      }
    ];

    if (!semestersTable) {
      semestersTable = createDataTable({
        container: semestersHost,
        columns,
        rows: semesters,
        pageSize: 8,
        searchPlaceholder: "Search semester or academic year...",
        emptyMessage: "No semesters configured."
      });
    } else {
      semestersTable.updateRows(semesters);
    }
  };

  cancelSubjectBtn?.addEventListener("click", resetSubjectForm);
  cancelSemesterBtn?.addEventListener("click", resetSemesterForm);

  subjectForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(subjectForm)) return;

    setFormPending(saveSubjectBtn, true, "Saving...");
    try {
      const payload = {
        code: subjectCodeInput.value.trim().toUpperCase(),
        name: subjectNameInput.value.trim(),
        semester: subjectSemesterInput.value,
        credits: Number(subjectCreditsInput.value) || 4
      };
      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/admin/subjects", { method: "POST", body: JSON.stringify(payload) });
      }
      if (subjectEditId.value) {
        const idx = subjects.findIndex((s) => s.id === subjectEditId.value);
        if (idx >= 0) subjects[idx] = { ...subjects[idx], ...payload };
        showToast({ title: "Subject Updated", message: `${payload.code} updated.`, type: "success" });
      } else {
        subjects.unshift({ id: `SUB-${Date.now()}`, status: "Active", ...payload });
        showToast({ title: "Subject Added", message: `${payload.code} added.`, type: "success" });
      }
      resetSubjectForm();
      renderSubjects();
    } catch (err) {
      showToast({ title: "Save Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(saveSubjectBtn, false);
    }
  });

  semesterForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(semesterForm)) return;

    setFormPending(saveSemesterBtn, true, "Saving...");
    try {
      const payload = {
        code: semesterCodeInput.value.trim().toUpperCase(),
        name: semesterNameInput.value.trim(),
        academicYear: semesterYearInput.value.trim(),
        status: semesterStatusInput.value
      };
      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/admin/semesters", { method: "POST", body: JSON.stringify(payload) });
      }
      if (semesterEditId.value) {
        const idx = semesters.findIndex((s) => s.id === semesterEditId.value);
        if (idx >= 0) semesters[idx] = { ...semesters[idx], ...payload };
        showToast({ title: "Semester Updated", message: `${payload.name} updated.`, type: "success" });
      } else {
        semesters.unshift({ id: payload.code.toLowerCase(), ...payload });
        showToast({ title: "Semester Added", message: `${payload.name} added.`, type: "success" });
      }
      resetSemesterForm();
      syncSemesterDropdown();
      renderSemesters();
    } catch (err) {
      showToast({ title: "Save Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(saveSemesterBtn, false);
    }
  });

  renderSubjects();
  renderSemesters();
}

/* ==========================================================================
   Weekly Timetable Management
   ========================================================================== */

function initTimetable() {
  const form = document.getElementById("adminTimetableForm");
  const tableHost = document.getElementById("adminTimetableTable");
  if (!form || !tableHost) return;

  const editIdInput = document.getElementById("ttEditId");
  const classSelect = document.getElementById("ttClassSelect");
  const subjectSelect = document.getElementById("ttSubjectSelect");
  const teacherSelect = document.getElementById("ttTeacherSelect");
  const daySelect = document.getElementById("ttDaySelect");
  const startInput = document.getElementById("ttStartTimeInput");
  const endInput = document.getElementById("ttEndTimeInput");
  const roomInput = document.getElementById("ttRoomInput");
  const filterClass = document.getElementById("ttFilterClass");
  const filterDay = document.getElementById("ttFilterDay");
  const heading = document.getElementById("timetableFormHeading");
  const cancelBtn = document.getElementById("cancelTtEditBtn");
  const saveBtn = document.getElementById("saveTtBtn");

  populateSelect(classSelect, MOCK_ADMIN_DATA.classes, "Select class...", (c) => c.id, (c) => `${c.batch} — ${c.programme}`);
  populateSelect(filterClass, MOCK_ADMIN_DATA.classes, "All Classes", (c) => c.id, (c) => c.batch);
  populateSelect(subjectSelect, MOCK_ADMIN_DATA.subjects, "Select subject...", (s) => s.code, (s) => `${s.code} — ${s.name}`);
  populateSelect(teacherSelect, MOCK_ADMIN_DATA.teachers.filter((t) => t.status === "Active"), "Select teacher...", (t) => t.id, (t) => t.name);

  const slots = MOCK_ADMIN_DATA.timetableSlots.map((slot) => ({ ...slot }));
  let table = null;

  const teacherNameOf = (id) => MOCK_ADMIN_DATA.teachers.find((t) => t.id === id)?.name || id;
  const subjectLabelOf = (code) => {
    const subj = MOCK_ADMIN_DATA.subjects.find((s) => s.code === code);
    return subj ? `${subj.code} — ${subj.name}` : code;
  };

  const resetForm = () => {
    form.reset();
    editIdInput.value = "";
    heading.textContent = "Add Timetable Period";
    cancelBtn.classList.add("d-none");
    clearFieldErrors(form);
  };

  const getFilteredSlots = () => slots.filter((s) => {
    if (filterClass?.value && s.classId !== filterClass.value) return false;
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
      { key: "classId", label: "Batch" },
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
              editIdInput.value = row.id;
              classSelect.value = row.classId;
              subjectSelect.value = row.subjectCode;
              teacherSelect.value = row.teacherId;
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
              const idx = slots.findIndex((item) => item.id === row.id);
              if (idx >= 0) slots.splice(idx, 1);
              renderTable();
              showToast({ message: "Timetable slot removed.", type: "info" });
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

  cancelBtn?.addEventListener("click", resetForm);
  filterClass?.addEventListener("change", renderTable);
  filterDay?.addEventListener("change", renderTable);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const requiredOk = validateRequiredFields(form);
    const rangeOk = validateTimeRange(startInput, endInput);
    if (!requiredOk || !rangeOk) return;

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
      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/admin/timetable", { method: "POST", body: JSON.stringify(payload) });
      }
      if (editIdInput.value) {
        const idx = slots.findIndex((s) => s.id === editIdInput.value);
        if (idx >= 0) slots[idx] = { ...slots[idx], ...payload };
        showToast({ title: "Period Updated", message: `${payload.day} ${payload.startTime} updated.`, type: "success" });
      } else {
        slots.unshift({ id: `TT-${Date.now()}`, ...payload });
        showToast({ title: "Period Scheduled", message: `${payload.subjectCode} added for ${payload.classId}.`, type: "success" });
      }
      resetForm();
      renderTable();
    } catch (err) {
      showToast({ title: "Save Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(saveBtn, false);
    }
  });

  renderTable();
}

/* ==========================================================================
   Weekends, Holidays & Schedule Exceptions
   ========================================================================== */

function initHolidays() {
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

  if (satCheck) satCheck.checked = MOCK_ADMIN_DATA.weekendSettings.saturdayOff;
  if (sunCheck) sunCheck.checked = MOCK_ADMIN_DATA.weekendSettings.sundayOff;

  weekendForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    setFormPending(saveWeekendBtn, true, "Saving...");
    try {
      const payload = {
        saturdayOff: Boolean(satCheck?.checked),
        sundayOff: Boolean(sunCheck?.checked)
      };
      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/admin/weekend-policy", { method: "PUT", body: JSON.stringify(payload) });
      }
      showToast({
        title: "Weekend Policy Saved",
        message: `Saturday off: ${payload.saturdayOff ? "Yes" : "No"}, Sunday off: ${payload.sundayOff ? "Yes" : "No"}.`,
        type: "success"
      });
    } catch (err) {
      showToast({ title: "Save Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(saveWeekendBtn, false);
    }
  });

  const holidays = MOCK_ADMIN_DATA.holidays.map((h) => ({ ...h }));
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
              const idx = holidays.findIndex((h) => h.id === row.id);
              if (idx >= 0) holidays.splice(idx, 1);
              renderTable();
              showToast({ message: "Holiday/exception removed.", type: "info" });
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
      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/admin/holidays", { method: "POST", body: JSON.stringify(payload) });
      }
      if (editIdInput.value) {
        const idx = holidays.findIndex((h) => h.id === editIdInput.value);
        if (idx >= 0) holidays[idx] = { ...holidays[idx], ...payload };
        showToast({ title: "Entry Updated", message: `${payload.title} updated.`, type: "success" });
      } else {
        holidays.unshift({ id: `HOL-${Date.now()}`, ...payload });
        showToast({ title: "Entry Added", message: `${payload.title} (${payload.date}) saved.`, type: "success" });
      }
      resetForm();
      renderTable();
    } catch (err) {
      showToast({ title: "Save Failed", message: err.message, type: "danger" });
    } finally {
      setFormPending(saveBtn, false);
    }
  });

  renderTable();
}

/* ==========================================================================
   Institution-Wide Reports
   ========================================================================== */

function initReports() {
  const statsHost = document.getElementById("adminReportStatsRow");
  const filterHost = document.getElementById("adminReportFilters");
  const tableHost = document.getElementById("adminReportTable");
  const classFilter = document.getElementById("reportClassFilter");
  const teacherFilter = document.getElementById("reportTeacherFilter");
  const studentFilter = document.getElementById("reportStudentFilter");
  const printBtn = document.getElementById("adminPrintReportBtn");
  const downloadBtn = document.getElementById("adminDownloadReportBtn");
  if (!filterHost || !tableHost) return;

  populateSelect(classFilter, MOCK_ADMIN_DATA.classes, "All Classes", (c) => c.id, (c) => `${c.batch} (${c.semesterLabel})`);
  populateSelect(teacherFilter, MOCK_ADMIN_DATA.teachers, "All Teachers", (t) => t.id, (t) => t.name);
  populateSelect(studentFilter, MOCK_ADMIN_DATA.students, "All Students", (s) => s.classId, (s) => `${s.rollNumber} — ${s.name} (${s.classId})`);

  let barValues = {};
  let filteredRows = [...MOCK_ADMIN_DATA.reportRecords];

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

  const table = createDataTable({
    container: tableHost,
    columns: [
      { key: "date", label: "Date" },
      { key: "classId", label: "Class" },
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
    emptyMessage: "No institution report records match the selected filters."
  });

  const applyFilters = () => {
    const classVal = classFilter?.value || "";
    const teacherVal = teacherFilter?.value || "";
    const studentBatchVal = studentFilter?.value || "";

    filteredRows = MOCK_ADMIN_DATA.reportRecords.filter((r) => {
      if (classVal && r.classId !== classVal) return false;
      if (studentBatchVal && r.classId !== studentBatchVal) return false;
      if (teacherVal && r.teacherId !== teacherVal) return false;
      if (barValues.dateFrom && r.date < barValues.dateFrom) return false;
      if (barValues.dateTo && r.date > barValues.dateTo) return false;
      if (barValues.month && r.month !== barValues.month) return false;
      if (barValues.semester && r.semester !== barValues.semester) return false;
      if (barValues.subject && r.subjectCode !== barValues.subject) return false;
      return true;
    });

    table.updateRows(filteredRows);
    renderSummaryCards(filteredRows);
  };

  createFilterBar({
    container: filterHost,
    semesters: MOCK_ADMIN_DATA.semesters.map((s) => ({ value: s.id, label: s.name })),
    subjects: MOCK_ADMIN_DATA.subjects.map((s) => ({ value: s.code, label: `${s.code} — ${s.name}` })),
    onChange: (values) => {
      barValues = values;
      applyFilters();
    }
  });

  [classFilter, teacherFilter, studentFilter].forEach((el) => {
    el?.addEventListener("change", applyFilters);
  });

  renderSummaryCards(filteredRows);

  printBtn?.addEventListener("click", () => window.print());

  downloadBtn?.addEventListener("click", () => {
    const header = ["Date", "Class", "Code", "Subject", "Teacher", "Present", "Absent", "Session State", "Percentage"];
    const lines = filteredRows.map((r) => [
      r.date,
      r.classId,
      r.subjectCode,
      `"${r.subject}"`,
      `"${r.teacherName}"`,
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
    a.download = "institution-attendance-report.csv";
    a.click();
    URL.revokeObjectURL(url);
    showToast({ message: "Institution report CSV downloaded.", type: "success" });
  });
}

/* ==========================================================================
   System Settings
   ========================================================================== */

function initSettings() {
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

  const loadValues = () => {
    const s = MOCK_ADMIN_DATA.settings;
    instInput.value = s.institutionName;
    tzInput.value = s.timezone;
    yearInput.value = s.academicYear;
    minAttInput.value = String(s.minAttendancePct);
    qrInput.value = String(s.qrRotationSeconds);
    corrInput.value = String(s.allowLateCorrectionHours);
    emailInput.value = s.adminEmail;
    clearFieldErrors(form);
  };

  loadValues();

  resetBtn?.addEventListener("click", () => {
    loadValues();
    showToast({ message: "Settings restored to current defaults.", type: "info" });
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!validateRequiredFields(form)) return;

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
      if (!MOCK_CONFIG.enabled) {
        await apiRequest("/admin/settings", { method: "PUT", body: JSON.stringify(payload) });
      }
      Object.assign(MOCK_ADMIN_DATA.settings, payload);
      showToast({
        title: "Settings Saved",
        message: MOCK_CONFIG.enabled
          ? "Preview updated in development mode (connect backend API to persist)."
          : "System settings saved.",
        type: "success"
      });
    } catch (err) {
      showToast({ title: "Save Failed", message: err.message, type: "danger" });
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
