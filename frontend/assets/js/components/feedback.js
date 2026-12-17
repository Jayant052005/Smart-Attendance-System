/**
 * Feedback, Modal, Toast, and State Components
 * Provides accessible toasts, confirmation dialogs, and loading/empty/error states.
 */

let toastHost = null;

function ensureToastHost() {
  if (toastHost && document.body.contains(toastHost)) return toastHost;
  toastHost = document.createElement("div");
  toastHost.className = "sc-toast-container";
  toastHost.setAttribute("aria-live", "polite");
  toastHost.setAttribute("aria-atomic", "true");
  document.body.appendChild(toastHost);
  return toastHost;
}

/**
 * Displays a dismissible alert/toast message.
 * @param {{ message: string, type?: "success"|"danger"|"warning"|"info", title?: string, durationMs?: number }} opts
 */
export function showToast({ message, type = "info", title = "", durationMs = 4500 }) {
  const host = ensureToastHost();
  const alertEl = document.createElement("div");
  alertEl.className = `alert alert-${type} alert-dismissible fade show shadow-sm mb-0`;
  alertEl.setAttribute("role", "alert");

  if (title) {
    const strong = document.createElement("strong");
    strong.className = "d-block";
    strong.textContent = title;
    alertEl.appendChild(strong);
  }

  alertEl.appendChild(document.createTextNode(message));

  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "btn-close";
  closeBtn.setAttribute("aria-label", "Close");
  closeBtn.addEventListener("click", () => alertEl.remove());

  alertEl.appendChild(closeBtn);
  host.appendChild(alertEl);

  if (durationMs > 0) {
    setTimeout(() => {
      if (alertEl.parentNode) alertEl.remove();
    }, durationMs);
  }
}

/**
 * Opens an accessible confirmation modal and resolves to true/false.
 * @param {{ title: string, message: string, confirmText?: string, cancelText?: string, variant?: "primary"|"danger" }} opts
 * @returns {Promise<boolean>}
 */
export function showConfirmModal({
  title,
  message,
  confirmText = "Confirm",
  cancelText = "Cancel",
  variant = "primary"
}) {
  return new Promise((resolve) => {
    const previousFocus = document.activeElement;
    const modalEl = document.createElement("div");
    modalEl.className = "modal fade";
    modalEl.tabIndex = -1;
    modalEl.setAttribute("aria-modal", "true");
    modalEl.setAttribute("role", "dialog");

    const dialog = document.createElement("div");
    dialog.className = "modal-dialog modal-dialog-centered";

    const content = document.createElement("div");
    content.className = "modal-content";

    const header = document.createElement("div");
    header.className = "modal-header";
    const heading = document.createElement("h2");
    heading.className = "modal-title fs-5";
    heading.textContent = title;
    const closeX = document.createElement("button");
    closeX.type = "button";
    closeX.className = "btn-close";
    closeX.setAttribute("aria-label", "Close");
    header.append(heading, closeX);

    const body = document.createElement("div");
    body.className = "modal-body";
    const bodyText = document.createElement("p");
    bodyText.className = "mb-0";
    bodyText.textContent = message;
    body.appendChild(bodyText);

    const footer = document.createElement("div");
    footer.className = "modal-footer";

    const cancelBtn = document.createElement("button");
    cancelBtn.type = "button";
    cancelBtn.className = "btn btn-outline-secondary sc-touch-target";
    cancelBtn.textContent = cancelText;

    const confirmBtn = document.createElement("button");
    confirmBtn.type = "button";
    confirmBtn.className = `btn btn-${variant} sc-touch-target`;
    confirmBtn.textContent = confirmText;

    footer.append(cancelBtn, confirmBtn);
    content.append(header, body, footer);
    dialog.appendChild(content);
    modalEl.appendChild(dialog);
    document.body.appendChild(modalEl);

    let settled = false;
    let finalized = false;
    const bsModal = window.bootstrap ? new window.bootstrap.Modal(modalEl) : null;

    const finalize = () => {
      if (finalized) return;
      finalized = true;
      if (bsModal) bsModal.dispose();
      modalEl.remove();
      if (previousFocus && typeof previousFocus.focus === "function" && document.activeElement !== previousFocus) {
        previousFocus.focus();
      }
    };

    const cleanup = (result) => {
      if (settled) return;
      settled = true;
      resolve(result);
      if (bsModal && modalEl.classList.contains("show")) {
        modalEl.inert = true;
        modalEl.addEventListener("hidden.bs.modal", finalize, { once: true });
        bsModal.hide();
        setTimeout(finalize, 400);
      } else {
        finalize();
      }
    };

    confirmBtn.addEventListener("click", () => cleanup(true));
    cancelBtn.addEventListener("click", () => cleanup(false));
    closeX.addEventListener("click", () => cleanup(false));
    modalEl.addEventListener("hidden.bs.modal", () => cleanup(false));

    if (bsModal) {
      bsModal.show();
    } else {
      modalEl.classList.add("show", "d-block");
    }
  });
}

/**
 * Renders a loading skeleton inside `container`.
 */
export function renderLoadingState(container, lines = 4) {
  if (!container) return;
  const wrap = document.createElement("div");
  wrap.className = "sc-surface-card d-flex flex-column gap-3";
  wrap.setAttribute("aria-busy", "true");
  wrap.setAttribute("aria-label", "Loading content");

  for (let i = 0; i < lines; i += 1) {
    const line = document.createElement("div");
    line.className = "sc-skeleton-line";
    wrap.appendChild(line);
  }
  container.replaceChildren(wrap);
}

/**
 * Renders an empty state inside `container`.
 */
export function renderEmptyState(container, message = "No data available.", iconClass = "bi-inbox") {
  if (!container) return;
  const box = document.createElement("div");
  box.className = "sc-state-box";

  const icon = document.createElement("i");
  icon.className = `bi ${iconClass} sc-state-icon d-block`;
  icon.setAttribute("aria-hidden", "true");

  const text = document.createElement("p");
  text.className = "sc-label-muted mb-0";
  text.textContent = message;

  box.append(icon, text);
  container.replaceChildren(box);
}

/**
 * Renders an error state with an optional retry button inside `container`.
 */
export function renderErrorState(container, message = "Unable to load data.", onRetry = null) {
  if (!container) return;
  const box = document.createElement("div");
  box.className = "sc-state-box";
  box.setAttribute("role", "alert");

  const icon = document.createElement("i");
  icon.className = "bi bi-exclamation-triangle sc-state-icon sc-state-icon-error d-block";
  icon.setAttribute("aria-hidden", "true");

  const text = document.createElement("p");
  text.className = "mb-3";
  text.textContent = message;

  box.append(icon, text);

  if (typeof onRetry === "function") {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-outline-primary sc-touch-target";
    btn.textContent = "Try Again";
    btn.addEventListener("click", onRetry);
    box.appendChild(btn);
  }

  container.replaceChildren(box);
}
