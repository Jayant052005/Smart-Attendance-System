/**
 * Authentication UI Handler
 * Validates login inputs, prevents GET credential submission,
 * disables submit while pending, and routes to the role dashboard in dev mode.
 */

import { MOCK_CONFIG } from "./mock-data.js";
import { apiRequest } from "./api.js";

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("sc-login-form");
  if (!form) return;

  const userIdInput = document.getElementById("userId");
  const passwordInput = document.getElementById("password");
  const submitBtn = form.querySelector('button[type="submit"]');
  const errorBanner = document.getElementById("sc-login-error");
  const role = form.dataset.role || "student";

  const showFieldError = (input, message) => {
    input.classList.add("is-invalid");
    const feedback = input.parentElement.querySelector(".invalid-feedback");
    if (feedback) feedback.textContent = message;
  };

  const clearFieldError = (input) => {
    input.classList.remove("is-invalid");
  };

  [userIdInput, passwordInput].forEach((input) => {
    input?.addEventListener("input", () => clearFieldError(input));
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (errorBanner) errorBanner.classList.add("d-none");

    let isValid = true;
    const userId = userIdInput.value.trim();
    const password = passwordInput.value;

    if (!userId) {
      showFieldError(userIdInput, "Please enter your institutional ID or email.");
      isValid = false;
    }

    if (!password) {
      showFieldError(passwordInput, "Please enter your password.");
      isValid = false;
    }

    if (!isValid) return;

    const originalText = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = "Signing in...";

    try {
      if (MOCK_CONFIG.enabled) {
        window.location.href = "dashboard.html";
        return;
      }

      await apiRequest("/auth/login", {
        method: "POST",
        body: JSON.stringify({ role, userId, password })
      });
      window.location.href = "dashboard.html";
    } catch (err) {
      if (errorBanner) {
        errorBanner.textContent = err.message || "Unable to sign in. Please try again.";
        errorBanner.classList.remove("d-none");
      }
      submitBtn.disabled = false;
      submitBtn.textContent = originalText;
    }
  });
});
