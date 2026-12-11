/**
 * Application Bootstrapper
 * Initializes the shared portal shell, resolves the active user session,
 * handles logout, notifications, and 401/403 session protection.
 */

import { APP_CONFIG } from "./config.js";
import { getCurrentUser, getNotifications, logoutSession } from "./data-service.js";
import { mountAppShell } from "./components/shell.js";
import { renderErrorState, showToast } from "./components/feedback.js";

document.addEventListener("DOMContentLoaded", async () => {
  const { role, page } = document.body.dataset;
  if (!role || !page) return;

  let user = null;
  try {
    user = await getCurrentUser(role);
  } catch (err) {
    mountAppShell({ role, activePage: page, user: null });
    const mainEl = document.getElementById("sc-page-content");
    if (err.status === 403 && mainEl) {
      renderErrorState(mainEl, "Access denied. Your account does not have permission for this portal.");
    }
    return;
  }

  if (!APP_CONFIG.useMockData && user && user.role && user.role !== role) {
    mountAppShell({ role, activePage: page, user });
    const mainEl = document.getElementById("sc-page-content");
    if (mainEl) {
      renderErrorState(mainEl, "Access denied. Signed-in role does not match this portal.");
    }
    return;
  }

  mountAppShell({
    role,
    activePage: page,
    user,
    onNotifications: async () => {
      try {
        const items = await getNotifications();
        showToast({
          title: "Notifications",
          message: items.length
            ? items.slice(0, 2).map((n) => n.title).join(" • ")
            : "No unread notifications.",
          type: "info"
        });
      } catch (err) {
        showToast({ title: "Notifications", message: err.message, type: "danger" });
      }
    },
    onLogout: async () => {
      try {
        await logoutSession();
      } catch {
        // Proceed to login screen even if session already expired
      } finally {
        window.location.href = "login.html";
      }
    }
  });
});
