/**
 * Shared Shell Component
 * Renders consistent institutional header, role-based sidebar navigation,
 * mobile bottom navigation, and page footer using safe DOM APIs.
 */

import { MOCK_CONFIG } from "../mock-data.js";

const ROLE_CONFIG = {
  student: {
    label: "Student Portal",
    home: "dashboard.html",
    nav: [
      { id: "dashboard", label: "Dashboard", href: "dashboard.html", icon: "bi-grid-fill" },
      { id: "timetable", label: "Timetable", href: "timetable.html", icon: "bi-calendar3" },
      { id: "attendance", label: "Attendance", href: "attendance.html", icon: "bi-check2-square" },
      { id: "reports", label: "Reports", href: "reports.html", icon: "bi-bar-chart-line" },
      { id: "profile", label: "Profile", href: "profile.html", icon: "bi-person-circle" }
    ],
    bottomNavIds: ["dashboard", "timetable", "reports", "profile"]
  },
  teacher: {
    label: "Teacher Portal",
    home: "dashboard.html",
    nav: [
      { id: "dashboard", label: "Dashboard", href: "dashboard.html", icon: "bi-grid-fill" },
      { id: "timetable", label: "Timetable", href: "timetable.html", icon: "bi-calendar3" },
      { id: "take-attendance", label: "Take Attendance", href: "take-attendance.html", icon: "bi-qr-code-scan" },
      { id: "students", label: "Students", href: "students.html", icon: "bi-people" },
      { id: "reports", label: "Reports", href: "reports.html", icon: "bi-bar-chart-line" },
      { id: "profile", label: "Profile", href: "profile.html", icon: "bi-person-circle" }
    ],
    bottomNavIds: ["dashboard", "timetable", "take-attendance", "reports"]
  },
  admin: {
    label: "Super Admin Portal",
    home: "dashboard.html",
    nav: [
      { id: "dashboard", label: "Dashboard", href: "dashboard.html", icon: "bi-grid-fill" },
      { id: "students", label: "Students", href: "students.html", icon: "bi-mortarboard" },
      { id: "teachers", label: "Teachers", href: "teachers.html", icon: "bi-person-badge" },
      { id: "classes", label: "Classes", href: "classes.html", icon: "bi-diagram-3" },
      { id: "subjects", label: "Subjects", href: "subjects.html", icon: "bi-book" },
      { id: "timetable", label: "Timetable", href: "timetable.html", icon: "bi-calendar3" },
      { id: "holidays", label: "Holidays", href: "holidays.html", icon: "bi-calendar-x" },
      { id: "reports", label: "Reports", href: "reports.html", icon: "bi-bar-chart-line" },
      { id: "settings", label: "Settings", href: "settings.html", icon: "bi-gear" }
    ],
    bottomNavIds: ["dashboard", "students", "reports", "settings"]
  }
};

function createEl(tag, className, textContent = null) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (textContent !== null) el.textContent = textContent;
  return el;
}

function buildHeader(roleMeta, user) {
  const header = createEl("header", "sc-header");
  const inner = createEl("div", "sc-header-inner");

  const brand = createEl("a", "sc-brand");
  brand.href = roleMeta.home;

  const mark = createEl("span", "sc-brand-mark");
  mark.setAttribute("aria-hidden", "true");
  mark.appendChild(createEl("i", "bi bi-mortarboard-fill"));

  const textWrap = createEl("span", "sc-brand-text");
  textWrap.textContent = MOCK_CONFIG.institutionName;
  const sub = createEl("span", "sc-brand-subtitle", roleMeta.label);
  textWrap.appendChild(sub);

  brand.append(mark, textWrap);

  const actions = createEl("div", "sc-header-actions");

  const notifBtn = createEl("button", "sc-icon-btn");
  notifBtn.type = "button";
  notifBtn.setAttribute("aria-label", "Notifications");
  notifBtn.appendChild(createEl("i", "bi bi-bell"));
  if (user && user.unreadNotifications > 0) {
    notifBtn.appendChild(createEl("span", "sc-notif-dot"));
  }

  const profileLink = createEl("a", "sc-icon-btn");
  profileLink.href = roleMeta.nav.some((n) => n.id === "profile")
    ? "profile.html"
    : "settings.html";
  profileLink.setAttribute("aria-label", user ? `Profile: ${user.name}` : "Profile");
  profileLink.appendChild(createEl("i", "bi bi-person-circle"));

  const switchLink = createEl("a", "sc-icon-btn");
  switchLink.href = "../index.html";
  switchLink.setAttribute("aria-label", "Switch Portal");
  switchLink.title = "Switch Portal";
  switchLink.appendChild(createEl("i", "bi bi-box-arrow-left"));

  actions.append(notifBtn, profileLink, switchLink);
  inner.append(brand, actions);
  header.appendChild(inner);
  return header;
}

function buildSidebar(roleMeta, activePage) {
  const aside = createEl("aside", "sc-sidebar");
  aside.setAttribute("aria-label", "Primary navigation");

  const nav = createEl("nav");
  const list = createEl("ul", "sc-nav-list");

  roleMeta.nav.forEach((item) => {
    const li = createEl("li");
    const link = createEl("a", `sc-nav-link${item.id === activePage ? " active" : ""}`);
    link.href = item.href;
    if (item.id === activePage) {
      link.setAttribute("aria-current", "page");
    }

    const icon = createEl("i", `bi ${item.icon}`);
    icon.setAttribute("aria-hidden", "true");
    link.append(icon, document.createTextNode(item.label));
    li.appendChild(link);
    list.appendChild(li);
  });

  nav.appendChild(list);

  const metaNote = createEl(
    "div",
    "sc-label-muted px-2 pt-3 border-top",
    `Timezone: ${MOCK_CONFIG.timezone}`
  );

  aside.append(nav, metaNote);
  return aside;
}

function buildBottomNav(roleMeta, activePage) {
  const nav = createEl("nav", "sc-bottom-nav");
  nav.setAttribute("aria-label", "Mobile navigation");

  const list = createEl("ul", "sc-bottom-nav-list");
  const items = roleMeta.nav.filter((n) => roleMeta.bottomNavIds.includes(n.id));

  items.forEach((item) => {
    const li = createEl("li");
    const link = createEl(
      "a",
      `sc-bottom-nav-link${item.id === activePage ? " active" : ""}`
    );
    link.href = item.href;
    if (item.id === activePage) {
      link.setAttribute("aria-current", "page");
    }

    const icon = createEl("i", `bi ${item.icon}`);
    icon.setAttribute("aria-hidden", "true");
    const label = createEl("span", null, item.label);
    link.append(icon, label);
    li.appendChild(link);
    list.appendChild(li);
  });

  nav.appendChild(list);
  return nav;
}

function buildFooter() {
  const footer = createEl("footer", "sc-footer");
  const left = createEl(
    "span",
    null,
    `${MOCK_CONFIG.institutionName} Attendance Management System`
  );
  const right = createEl("span", null, `Timezone: ${MOCK_CONFIG.timezone}`);
  footer.append(left, right);
  return footer;
}

/**
 * Wraps the existing `<main id="sc-page-content">` inside the shared portal shell.
 */
export function mountAppShell({ role, activePage, user }) {
  const roleMeta = ROLE_CONFIG[role];
  const mainEl = document.getElementById("sc-page-content");
  if (!roleMeta || !mainEl) return;

  mainEl.classList.add("sc-main");

  if (MOCK_CONFIG.enabled) {
    const banner = createEl(
      "div",
      "sc-dev-banner",
      "Development Mode: Displaying illustrative mock data. Connect backend APIs for live records."
    );
    mainEl.prepend(banner);
  }

  mainEl.appendChild(buildFooter());

  const shell = createEl("div", "sc-app-shell");
  const bodyWrapper = createEl("div", "sc-body-wrapper");

  bodyWrapper.append(buildSidebar(roleMeta, activePage), mainEl);
  shell.append(
    buildHeader(roleMeta, user),
    bodyWrapper,
    buildBottomNav(roleMeta, activePage)
  );

  document.body.prepend(shell);
}
