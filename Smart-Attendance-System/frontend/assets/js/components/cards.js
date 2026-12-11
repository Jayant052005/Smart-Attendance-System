/**
 * Shared Card, Status Badge & Attendance Progress Ring Components
 * Uses safe DOM APIs and CSS classes (no inline styles).
 */

const STATUS_META = {
  present: {
    label: "Present",
    badgeClass: "sc-badge-present",
    icon: "bi-check-circle-fill"
  },
  absent: {
    label: "Absent",
    badgeClass: "sc-badge-absent",
    icon: "bi-x-circle-fill"
  },
  "not-marked": {
    label: "Not Marked",
    badgeClass: "sc-badge-not-marked",
    icon: "bi-dash-circle"
  },
  cancelled: {
    label: "Cancelled",
    badgeClass: "sc-badge-cancelled",
    icon: "bi-slash-circle"
  },
  "not-conducted": {
    label: "Not Conducted",
    badgeClass: "sc-badge-cancelled",
    icon: "bi-slash-circle"
  }
};

/**
 * Creates a summary statistic card.
 * @param {{ label: string, value: string|number, icon?: string, accent?: string, subtitle?: string }} opts
 */
export function createStatCard({ label, value, icon = "bi-bar-chart", accent = "primary", subtitle = "" }) {
  const card = document.createElement("article");
  card.className = "sc-stat-card";

  const info = document.createElement("div");
  const labelEl = document.createElement("div");
  labelEl.className = "sc-stat-label";
  labelEl.textContent = label;

  const valueEl = document.createElement("div");
  valueEl.className = "sc-stat-value";
  valueEl.textContent = String(value);

  info.append(labelEl, valueEl);

  if (subtitle) {
    const subEl = document.createElement("div");
    subEl.className = "sc-stat-subtitle";
    subEl.textContent = subtitle;
    info.appendChild(subEl);
  }

  const iconWrap = document.createElement("div");
  iconWrap.className = `sc-stat-icon sc-accent-${accent}`;
  iconWrap.setAttribute("aria-hidden", "true");
  const iconEl = document.createElement("i");
  iconEl.className = `bi ${icon}`;
  iconWrap.appendChild(iconEl);

  card.append(info, iconWrap);
  return card;
}

/**
 * Creates an accessible attendance status badge (color + icon + text).
 * @param {string} status - "present" | "absent" | "not-marked" | "cancelled" | "not-conducted"
 */
export function createStatusBadge(status) {
  const normalized = String(status || "not-marked").toLowerCase().replace(/\s+/g, "-");
  const meta = STATUS_META[normalized] || STATUS_META["not-marked"];

  const badge = document.createElement("span");
  badge.className = `sc-badge ${meta.badgeClass}`;

  const icon = document.createElement("i");
  icon.className = `bi ${meta.icon}`;
  icon.setAttribute("aria-hidden", "true");

  badge.append(icon, document.createTextNode(meta.label));
  return badge;
}

/**
 * Creates an SVG attendance progress ring with optional Present/Absent/Not Marked legend.
 * @param {{ percentage: number|null, caption?: string, breakdown?: Array<{ key: string, label: string, count: number }> }} opts
 */
export function createProgressRing({ percentage, caption = "Attendance", breakdown = [] }) {
  const safePct = typeof percentage === "number" ? Math.max(0, Math.min(100, percentage)) : 0;
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - safePct / 100);

  const wrapper = document.createElement("div");
  wrapper.className = "sc-ring-layout";

  const ringBox = document.createElement("div");
  ringBox.className = "sc-progress-ring";
  ringBox.setAttribute("role", "img");
  ringBox.setAttribute("aria-label", `${caption}: ${typeof percentage === "number" ? `${safePct}%` : "N/A"}`);

  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNS, "svg");
  svg.setAttribute("viewBox", "0 0 128 128");
  svg.setAttribute("class", "sc-progress-ring-svg");

  const track = document.createElementNS(svgNS, "circle");
  track.setAttribute("cx", "64");
  track.setAttribute("cy", "64");
  track.setAttribute("r", String(radius));
  track.setAttribute("class", "sc-progress-ring-track");

  const fill = document.createElementNS(svgNS, "circle");
  fill.setAttribute("cx", "64");
  fill.setAttribute("cy", "64");
  fill.setAttribute("r", String(radius));
  fill.setAttribute("class", "sc-progress-ring-fill");
  fill.setAttribute("stroke-dasharray", circumference.toFixed(2));
  fill.setAttribute("stroke-dashoffset", offset.toFixed(2));

  svg.append(track, fill);

  const center = document.createElement("div");
  center.className = "sc-progress-ring-center";

  const pctEl = document.createElement("span");
  pctEl.className = "sc-progress-ring-pct";
  pctEl.textContent = typeof percentage === "number" ? `${safePct}%` : "N/A";

  const capEl = document.createElement("span");
  capEl.className = "sc-progress-ring-caption";
  capEl.textContent = caption;

  center.append(pctEl, capEl);
  ringBox.append(svg, center);
  wrapper.appendChild(ringBox);

  if (breakdown.length > 0) {
    const legend = document.createElement("ul");
    legend.className = "sc-legend-list";

    breakdown.forEach((item) => {
      const li = document.createElement("li");
      li.className = "sc-legend-item";

      const keyWrap = document.createElement("span");
      keyWrap.className = "sc-legend-key";

      const dot = document.createElement("span");
      dot.className = `sc-legend-dot sc-dot-${item.key}`;
      dot.setAttribute("aria-hidden", "true");

      keyWrap.append(dot, document.createTextNode(item.label));

      const countEl = document.createElement("strong");
      countEl.textContent = String(item.count);

      li.append(keyWrap, countEl);
      legend.appendChild(li);
    });

    wrapper.appendChild(legend);
  }

  return wrapper;
}
