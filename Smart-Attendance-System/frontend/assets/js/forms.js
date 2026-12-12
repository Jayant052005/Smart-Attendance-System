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
      const label = form.querySelector(`label[for="${input.id}"]`)?.textContent || "This field";
      showFieldError(input, `${label} is required.`);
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
