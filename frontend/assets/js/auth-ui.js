/**
 * Authentication UI Handler
 * Validates login inputs, prevents GET credential submission,
 * disables submit while pending, displays session-expiry/API errors,
 * and routes to the role dashboard.
 */

import { APP_CONFIG } from "./config.js";
import { apiRequest, handleApiError } from "./api.js";
import { showFieldError, clearFieldErrors, setFormPending } from "./forms.js";

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("sc-login-form");
  if (!form) return;

  const userIdInput = document.getElementById("userId");
  const passwordInput = document.getElementById("password");
  const submitBtn = form.querySelector('button[type="submit"]');
  const errorBanner = document.getElementById("sc-login-error");
  const role = form.dataset.role || "student";

  const params = new URLSearchParams(window.location.search);
  if (params.get("reason") === "session-expired" && errorBanner) {
    errorBanner.textContent = "Your session has expired. Please sign in again.";
    errorBanner.classList.remove("d-none");
  }

  [userIdInput, passwordInput].forEach((input) => {
    input?.addEventListener("input", () => input.classList.remove("is-invalid"));
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearFieldErrors(form);
    if (errorBanner) errorBanner.classList.add("d-none");

    let isValid = true;
    const userId = userIdInput.value.trim();
    const password = passwordInput.value;

    if (!userId) {
      showFieldError(userIdInput, "Please enter your institutional ID or email.");
      isValid = false;
    }

    if (!password.trim()) {
      showFieldError(passwordInput, "Please enter your password.");
      isValid = false;
    }

    if (!isValid) return;

    setFormPending(submitBtn, true, "Signing in...");

    try {
      if (APP_CONFIG.useMockData) {
        window.location.href = "dashboard.html";
        return;
      }

      await apiRequest("/auth/login", {
        method: "POST",
        redirectOn401: false,
        body: JSON.stringify({ role, userId, password })
      });
      window.location.href = "dashboard.html";
    } catch (err) {
      handleApiError(err, { form, title: "Sign In Failed" });
      if (errorBanner) {
        errorBanner.textContent = err.message || "Unable to sign in. Please try again.";
        errorBanner.classList.remove("d-none");
      }
      setFormPending(submitBtn, false);
    }
  });
});
