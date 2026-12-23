/**
 * Date, Month, Semester, and Subject Filter Controls
 */

/**
 * Creates a responsive filter bar inside `container`.
 * @param {{
 *   container: HTMLElement,
 *   showDateRange?: boolean,
 *   showMonth?: boolean,
 *   semesters?: Array<{ value: string, label: string }>,
 *   subjects?: Array<{ value: string, label: string }>,
 *   onChange: (values: Record<string, string>) => void,
 *   onReset?: () => void
 * }} config
 */
function weekToDateRange(weekStr) {
  const match = /^(\d{4})-W(\d{2})$/.exec(String(weekStr || "").trim());
  if (!match) return { dateFrom: "", dateTo: "" };
  const year = Number(match[1]);
  const week = Number(match[2]);
  const jan4 = new Date(Date.UTC(year, 0, 4));
  const jan4Day = jan4.getUTCDay() || 7; // Mon=1 .. Sun=7
  const week1Mon = new Date(jan4);
  week1Mon.setUTCDate(jan4.getUTCDate() - (jan4Day - 1));
  const targetMon = new Date(week1Mon);
  targetMon.setUTCDate(week1Mon.getUTCDate() + (week - 1) * 7);
  const targetSun = new Date(targetMon);
  targetSun.setUTCDate(targetMon.getUTCDate() + 6);
  const fmt = (d) => d.toISOString().slice(0, 10);
  return { dateFrom: fmt(targetMon), dateTo: fmt(targetSun) };
}

export function createFilterBar({
  container,
  showDateRange = true,
  showMonth = true,
  showPeriodMode = false,
  periodOptions = null,
  courses = [],
  departments = [],
  semesters = [],
  subjects = [],
  onChange,
  onReset = null
}) {
  if (!container) return null;

  const form = document.createElement("form");
  form.className = "sc-filter-bar";
  form.setAttribute("aria-label", "Record filters");

  const controls = {};
  const fieldWraps = {};

  const addField = (id, labelText, inputEl) => {
    const wrap = document.createElement("div");
    const label = document.createElement("label");
    label.className = "form-label sc-label-muted mb-1";
    label.htmlFor = id;
    label.textContent = labelText;

    inputEl.id = id;
    inputEl.classList.add("sc-touch-target");
    wrap.append(label, inputEl);
    form.appendChild(wrap);
    controls[id] = inputEl;
    fieldWraps[id] = wrap;
    return wrap;
  };

  if (showDateRange) {
    const fromInput = document.createElement("input");
    fromInput.type = "date";
    fromInput.className = "form-control";
    addField("filterDateFrom", "From Date", fromInput);

    const toInput = document.createElement("input");
    toInput.type = "date";
    toInput.className = "form-control";
    addField("filterDateTo", "To Date", toInput);
  }

  if (showMonth) {
    const monthInput = document.createElement("input");
    monthInput.type = "month";
    monthInput.className = "form-control";
    addField("filterMonth", "Month", monthInput);
  }

  const populateOptions = (select, items, allLabel) => {
    const prev = select.value;
    const opts = [];
    const allOpt = document.createElement("option");
    allOpt.value = "";
    allOpt.textContent = allLabel;
    opts.push(allOpt);
    items.forEach((item) => {
      const opt = document.createElement("option");
      opt.value = item.value;
      opt.textContent = item.label;
      opts.push(opt);
    });
    select.replaceChildren(...opts);
    if (prev && items.some((i) => String(i.value) === String(prev))) {
      select.value = prev;
    }
  };

  if (courses.length > 0) {
    const select = document.createElement("select");
    select.className = "form-select";
    populateOptions(select, courses, "All Courses");
    addField("filterCourse", "Course", select);
  }

  if (departments.length > 0) {
    const select = document.createElement("select");
    select.className = "form-select";
    populateOptions(select, departments, "All Departments");
    addField("filterDepartment", "Department", select);
  }

  if (semesters.length > 0) {
    const select = document.createElement("select");
    select.className = "form-select";
    populateOptions(select, semesters, "All Semesters");
    addField("filterSemester", "Semester", select);
  }

  if (subjects.length > 0) {
    const select = document.createElement("select");
    select.className = "form-select";
    populateOptions(select, subjects, "All Subjects");
    addField("filterSubject", "Subject", select);
  }

  const syncPeriodVisibility = () => {
    if (!showPeriodMode) return;
    const mode = controls.filterPeriodMode?.value || "session";
    fieldWraps.filterDateFrom?.classList.toggle("d-none", mode !== "date");
    fieldWraps.filterDateTo?.classList.toggle("d-none", mode !== "date");
    fieldWraps.filterWeek?.classList.toggle("d-none", mode !== "weekly");
    fieldWraps.filterMonth?.classList.toggle("d-none", mode !== "monthly");
  };

  if (showPeriodMode) {
    const modeSelect = document.createElement("select");
    modeSelect.className = "form-select";
    const modes = Array.isArray(periodOptions) && periodOptions.length
      ? periodOptions
      : [
          { value: "session", label: "Session (All)" },
          { value: "date", label: "Date-wise" },
          { value: "weekly", label: "Weekly" },
          { value: "monthly", label: "Monthly" }
        ];
    modes.forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m.value;
      opt.textContent = m.label;
      modeSelect.appendChild(opt);
    });
    addField("filterPeriodMode", "Filter By", modeSelect);

    const fromInput = document.createElement("input");
    fromInput.type = "date";
    fromInput.className = "form-control";
    addField("filterDateFrom", "From Date", fromInput);

    const toInput = document.createElement("input");
    toInput.type = "date";
    toInput.className = "form-control";
    addField("filterDateTo", "To Date", toInput);

    const weekInput = document.createElement("input");
    weekInput.type = "week";
    weekInput.className = "form-control";
    addField("filterWeek", "Select Week", weekInput);

    const monthInput = document.createElement("input");
    monthInput.type = "month";
    monthInput.className = "form-control";
    addField("filterMonth", "Select Month", monthInput);

    syncPeriodVisibility();
  }

  const syncCascadingOptions = () => {
    const selCourse = controls.filterCourse?.value || "";
    const selDept = controls.filterDepartment?.value || "";
    const selSem = controls.filterSemester?.value || "";
    if (controls.filterDepartment) {
      const depts = selCourse
        ? departments.filter((d) => !d.programId || String(d.programId) === String(selCourse))
        : departments;
      populateOptions(controls.filterDepartment, depts, "All Departments");
    }
    if (controls.filterSemester) {
      const sems = semesters.filter(
        (s) => (!selCourse || !s.programId || String(s.programId) === String(selCourse))
          && (!selDept || !s.departmentId || String(s.departmentId) === String(selDept))
      );
      populateOptions(controls.filterSemester, sems, "All Semesters");
    }
    if (controls.filterSubject) {
      const subjs = subjects.filter(
        (s) => (!selCourse || !s.programId || String(s.programId) === String(selCourse))
          && (!selSem || !s.termId || String(s.termId) === String(selSem))
      );
      populateOptions(controls.filterSubject, subjs, "All Subjects");
    }
  };

  const resetBtn = document.createElement("button");
  resetBtn.type = "button";
  resetBtn.className = "btn btn-outline-secondary sc-touch-target";
  resetBtn.textContent = "Reset Filters";

  const btnWrap = document.createElement("div");
  btnWrap.appendChild(resetBtn);
  form.appendChild(btnWrap);

  const readValues = () => {
    let dateFrom = controls.filterDateFrom?.value || "";
    let dateTo = controls.filterDateTo?.value || "";
    let month = controls.filterMonth?.value || "";
    if (showPeriodMode) {
      const mode = controls.filterPeriodMode?.value || "session";
      if (mode === "session") {
        dateFrom = "";
        dateTo = "";
        month = "";
      } else if (mode === "date") {
        month = "";
      } else if (mode === "weekly") {
        const range = weekToDateRange(controls.filterWeek?.value || "");
        dateFrom = range.dateFrom;
        dateTo = range.dateTo;
        month = "";
      } else if (mode === "monthly") {
        dateFrom = "";
        dateTo = "";
      }
    }
    return {
      dateFrom,
      dateTo,
      month,
      programId: controls.filterCourse?.value || "",
      departmentId: controls.filterDepartment?.value || "",
      semester: controls.filterSemester?.value || "",
      subject: controls.filterSubject?.value || ""
    };
  };

  Object.values(controls).forEach((el) => {
    el.addEventListener("change", () => {
      syncCascadingOptions();
      syncPeriodVisibility();
      if (typeof onChange === "function") onChange(readValues());
    });
  });

  resetBtn.addEventListener("click", () => {
    form.reset();
    if (controls.filterPeriodMode) controls.filterPeriodMode.value = "session";
    syncCascadingOptions();
    syncPeriodVisibility();
    if (typeof onReset === "function") onReset();
    if (typeof onChange === "function") onChange(readValues());
  });

  container.replaceChildren(form);
  return { getValues: readValues };
}
