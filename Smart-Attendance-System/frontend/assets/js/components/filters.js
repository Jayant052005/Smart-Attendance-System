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
export function createFilterBar({
  container,
  showDateRange = true,
  showMonth = true,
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

  if (semesters.length > 0) {
    const select = document.createElement("select");
    select.className = "form-select";
    const allOpt = document.createElement("option");
    allOpt.value = "";
    allOpt.textContent = "All Semesters";
    select.appendChild(allOpt);

    semesters.forEach((s) => {
      const opt = document.createElement("option");
      opt.value = s.value;
      opt.textContent = s.label;
      select.appendChild(opt);
    });
    addField("filterSemester", "Semester", select);
  }

  if (subjects.length > 0) {
    const select = document.createElement("select");
    select.className = "form-select";
    const allOpt = document.createElement("option");
    allOpt.value = "";
    allOpt.textContent = "All Subjects";
    select.appendChild(allOpt);

    subjects.forEach((s) => {
      const opt = document.createElement("option");
      opt.value = s.value;
      opt.textContent = s.label;
      select.appendChild(opt);
    });
    addField("filterSubject", "Subject", select);
  }

  const resetBtn = document.createElement("button");
  resetBtn.type = "button";
  resetBtn.className = "btn btn-outline-secondary sc-touch-target";
  resetBtn.textContent = "Reset Filters";

  const btnWrap = document.createElement("div");
  btnWrap.appendChild(resetBtn);
  form.appendChild(btnWrap);

  const readValues = () => ({
    dateFrom: controls.filterDateFrom?.value || "",
    dateTo: controls.filterDateTo?.value || "",
    month: controls.filterMonth?.value || "",
    semester: controls.filterSemester?.value || "",
    subject: controls.filterSubject?.value || ""
  });

  Object.values(controls).forEach((el) => {
    el.addEventListener("change", () => {
      if (typeof onChange === "function") onChange(readValues());
    });
  });

  resetBtn.addEventListener("click", () => {
    form.reset();
    if (typeof onReset === "function") onReset();
    if (typeof onChange === "function") onChange(readValues());
  });

  container.replaceChildren(form);
  return { getValues: readValues };
}
