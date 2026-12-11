/**
 * Application Bootstrapper
 * Initializes the shared portal shell for role-based pages.
 */

import { MOCK_USERS } from "./mock-data.js";
import { mountAppShell } from "./components/shell.js";

document.addEventListener("DOMContentLoaded", () => {
  const { role, page } = document.body.dataset;
  if (role && page) {
    const user = MOCK_USERS[role] || null;
    mountAppShell({ role, activePage: page, user });
  }
});
