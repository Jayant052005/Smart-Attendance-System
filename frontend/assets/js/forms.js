/**
 * Reusable Form Controls & Inline Validation Helpers
 */

/**
 * Displays an inline validation error on a Bootstrap form control.
 * @param {HTMLElement} input
 * @param {string} message
 */
export function showFieldError(input, message) {
  if (!input) return;
  input.classList.add("is-invalid");
  const feedback = input.parentElement?.querySelector(".invalid-feedback");
  if (feedback) feedback.textContent = message;

  if (!input.dataset.scClearInvalidBound) {
    input.dataset.scClearInvalidBound = "true";
    const clearIfValid = () => {
      const val = typeof input.value === "string" ? input.value.trim() : "";
      if (val) input.classList.remove("is-invalid");
    };
    input.addEventListener("input", clearIfValid);
    input.addEventListener("change", clearIfValid);
  }
}

/**
 * Clears inline validation errors within a form.
 * @param {HTMLFormElement} form
 */
export function clearFieldErrors(form) {
  if (!form) return;
  form.querySelectorAll(".is-invalid").forEach((el) => {
    el.classList.remove("is-invalid");
  });
}

/**
 * Validates all `[required]` fields inside a form.
 * @param {HTMLFormElement} form
 * @returns {boolean}
 */
export function validateRequiredFields(form) {
  if (!form) return false;
  clearFieldErrors(form);
  let valid = true;

  form.querySelectorAll("[required]").forEach((input) => {
    const value = typeof input.value === "string" ? input.value.trim() : "";
    if (!value) {
      const rawLabel = form.querySelector(`label[for="${input.id}"]`)?.textContent || "This field";
      const label = rawLabel.replace(/\s*\*\s*$/, "").trim() || "This field";
      showFieldError(input, `${label} is required.`);
      valid = false;
    }
  });

  form.querySelectorAll('input[type="number"]').forEach((input) => {
    const raw = input.value.trim();
    if (!raw) return;
    const num = Number(raw);
    const min = input.min !== "" ? Number(input.min) : null;
    const max = input.max !== "" ? Number(input.max) : null;
    if (!Number.isFinite(num)) {
      showFieldError(input, "Please enter a valid number.");
      valid = false;
    } else if (min !== null && num < min) {
      showFieldError(input, max !== null ? `Enter a value between ${min} and ${max}.` : `Must be at least ${min}.`);
      valid = false;
    } else if (max !== null && num > max) {
      showFieldError(input, min !== null ? `Enter a value between ${min} and ${max}.` : `Must be ${max} or less.`);
      valid = false;
    }
  });

  return valid;
}

/**
 * Validates email and phone input formats for non-empty fields inside a form.
 * @param {HTMLFormElement} form
 * @returns {boolean}
 */
export function validateFieldFormats(form) {
  if (!form) return false;
  let valid = true;

  form.querySelectorAll('input[type="email"]').forEach((input) => {
    const value = input.value.trim();
    if (!value) return;
    const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
    if (!emailOk) {
      showFieldError(input, "Please enter a valid email address.");
      valid = false;
    }
  });

  form.querySelectorAll('input[type="tel"]').forEach((input) => {
    const value = input.value.trim();
    if (!value) return;
    const digitCount = (value.match(/\d/g) || []).length;
    const telOk = /^[+\d\s()-]{7,20}$/.test(value) && digitCount >= 7;
    if (!telOk) {
      showFieldError(input, "Please enter a valid phone number (at least 7 digits).");
      valid = false;
    }
  });

  form.querySelectorAll('input[type="number"]').forEach((input) => {
    const raw = input.value.trim();
    if (!raw) return;
    const num = Number(raw);
    const min = input.min !== "" ? Number(input.min) : null;
    const max = input.max !== "" ? Number(input.max) : null;
    if (!Number.isFinite(num)) {
      showFieldError(input, "Please enter a valid number.");
      valid = false;
    } else if (min !== null && num < min) {
      showFieldError(input, max !== null ? `Enter a value between ${min} and ${max}.` : `Must be at least ${min}.`);
      valid = false;
    } else if (max !== null && num > max) {
      showFieldError(input, min !== null ? `Enter a value between ${min} and ${max}.` : `Must be ${max} or less.`);
      valid = false;
    }
  });

  return valid;
}

/**
 * Validates that an end time is strictly after a start time (`HH:MM`).
 * @param {HTMLInputElement} startInput
 * @param {HTMLInputElement} endInput
 * @returns {boolean}
 */
export function validateTimeRange(startInput, endInput) {
  if (!startInput?.value || !endInput?.value) return true;
  if (endInput.value <= startInput.value) {
    showFieldError(endInput, "End time must be after start time.");
    return false;
  }
  return true;
}

/**
 * Prevents duplicate submissions by toggling the submit button state.
 * @param {HTMLButtonElement} submitBtn
 * @param {boolean} isPending
 * @param {string} pendingLabel
 */
export function setFormPending(submitBtn, isPending, pendingLabel = "Saving...") {
  if (!submitBtn) return;
  if (isPending) {
    submitBtn.dataset.originalLabel = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = pendingLabel;
  } else {
    submitBtn.disabled = false;
    if (submitBtn.dataset.originalLabel) {
      submitBtn.textContent = submitBtn.dataset.originalLabel;
    }
  }
}

/**
 * Focuses and scrolls to the first `.is-invalid` field in a form, returning its error message.
 * @param {HTMLFormElement} form
 * @returns {string}
 */
export function focusFirstInvalidField(form) {
  if (!form) return "";
  const firstInvalid = form.querySelector(".is-invalid");
  if (!firstInvalid) return "";
  firstInvalid.scrollIntoView({ behavior: "smooth", block: "center" });
  firstInvalid.focus({ preventScroll: true });
  return firstInvalid.parentElement?.querySelector(".invalid-feedback")?.textContent?.trim()
    || "Please complete all required fields.";
}
