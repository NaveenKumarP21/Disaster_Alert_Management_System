/**
 * Shared API client, UI helpers, toast alerts, confirmation modal, and formatters.
 */

window.AegisUI = (() => {
  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function getCsrfToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") : "";
  }

  async function apiFetch(url, options = {}) {
    const method = (options.method || "GET").toUpperCase();
    const headers = { ...(options.headers || {}) };
    if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
      const csrf = getCsrfToken();
      if (csrf && !headers["X-CSRFToken"]) {
        headers["X-CSRFToken"] = csrf;
      }
    }

    const config = {
      credentials: "same-origin",
      ...options,
      headers,
    };

    const isFormData = config.body instanceof FormData;
    if (!isFormData && config.body && typeof config.body === "object") {
      config.body = JSON.stringify(config.body);
      config.headers["Content-Type"] = config.headers["Content-Type"] || "application/json";
    }

    const response = await fetch(url, config);
    let data = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }

    if (!response.ok) {
      const message =
        (data && data.error) ||
        `Request failed with status ${response.status}.`;
      const err = new Error(message);
      err.status = response.status;
      err.data = data;
      throw err;
    }
    return data;
  }

  function showToast(message, type = "success") {
    const container = document.getElementById("toastContainer");
    if (!container) return;

    const palette = {
      success: "text-bg-success",
      danger: "text-bg-danger",
      warning: "text-bg-warning",
      info: "text-bg-info",
    };
    const toastClass = palette[type] || "text-bg-dark";

    const toastEl = document.createElement("div");
    toastEl.className = `toast align-items-center ${toastClass} border-0 shadow`;
    toastEl.setAttribute("role", "alert");
    toastEl.setAttribute("aria-live", "assertive");
    toastEl.setAttribute("aria-atomic", "true");
    toastEl.innerHTML = `
      <div class="d-flex">
        <div class="toast-body fw-medium">${escapeHtml(message)}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
      </div>
    `;
    container.appendChild(toastEl);

    const toast = new bootstrap.Toast(toastEl, { delay: 4200 });
    toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
    toast.show();
  }

  function confirmAction({
    title = "Confirm Action",
    message = "Are you sure you want to proceed?",
    confirmText = "Confirm",
    confirmVariant = "btn-danger",
  }) {
    return new Promise((resolve) => {
      const modalEl = document.getElementById("globalConfirmModal");
      if (!modalEl) {
        resolve(window.confirm(message));
        return;
      }

      const titleEl = modalEl.querySelector("[data-confirm-title]");
      const msgEl = modalEl.querySelector("[data-confirm-message]");
      const okBtn = modalEl.querySelector("[data-confirm-ok]");

      titleEl.textContent = title;
      msgEl.textContent = message;
      okBtn.textContent = confirmText;
      okBtn.className = `btn ${confirmVariant}`;

      const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
      let resolved = false;

      const onConfirm = () => {
        resolved = true;
        cleanup();
        modal.hide();
        resolve(true);
      };

      const onHidden = () => {
        if (!resolved) {
          cleanup();
          resolve(false);
        }
      };

      function cleanup() {
        okBtn.removeEventListener("click", onConfirm);
        modalEl.removeEventListener("hidden.bs.modal", onHidden);
      }

      okBtn.addEventListener("click", onConfirm);
      modalEl.addEventListener("hidden.bs.modal", onHidden);
      modal.show();
    });
  }

  function formatDateTime(isoString) {
    if (!isoString) return "N/A";
    const dt = new Date(isoString);
    if (Number.isNaN(dt.getTime())) return escapeHtml(isoString);
    return dt.toLocaleString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function toDatetimeLocalValue(isoString) {
    const dt = isoString ? new Date(isoString) : new Date();
    if (Number.isNaN(dt.getTime())) return "";
    const pad = (n) => String(n).padStart(2, "0");
    return `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}T${pad(
      dt.getHours()
    )}:${pad(dt.getMinutes())}`;
  }

  function severityBadge(severity) {
    const map = {
      Critical: { cls: "severity-critical", icon: "bi-exclamation-octagon-fill" },
      High: { cls: "severity-high", icon: "bi-exclamation-triangle-fill" },
      Moderate: { cls: "severity-moderate", icon: "bi-exclamation-circle-fill" },
      Low: { cls: "severity-low", icon: "bi-info-circle-fill" },
    };
    const item = map[severity] || map.Moderate;
    return `<span class="severity-badge ${item.cls}"><i class="bi ${item.icon}"></i> ${escapeHtml(
      severity
    )}</span>`;
  }

  function severityAccentClass(severity) {
    const map = {
      Critical: "alert-accent-critical",
      High: "alert-accent-high",
      Moderate: "alert-accent-moderate",
      Low: "alert-accent-low",
    };
    return map[severity] || "alert-accent-moderate";
  }

  function statusBadge(status) {
    const key = String(status || "").toLowerCase();
    const cls = `status-${key}`;
    return `<span class="status-badge ${escapeHtml(cls)}">${escapeHtml(status)}</span>`;
  }

  function disasterIcon(disasterType) {
    const map = {
      Flood: "bi-water",
      Earthquake: "bi-activity",
      Cyclone: "bi-tornado",
      "Fire Emergency": "bi-fire",
      Landslide: "bi-cone-striped",
    };
    return map[disasterType] || "bi-shield-exclamation";
  }

  function setButtonLoading(btn, isLoading, loadingText = "Processing...") {
    if (!btn) return;
    if (isLoading) {
      btn.dataset.originalHtml = btn.innerHTML;
      btn.disabled = true;
      btn.innerHTML = `<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>${escapeHtml(
        loadingText
      )}`;
    } else {
      btn.disabled = false;
      if (btn.dataset.originalHtml) {
        btn.innerHTML = btn.dataset.originalHtml;
      }
    }
  }

  return {
    escapeHtml,
    apiFetch,
    showToast,
    confirmAction,
    formatDateTime,
    toDatetimeLocalValue,
    severityBadge,
    severityAccentClass,
    statusBadge,
    disasterIcon,
    setButtonLoading,
  };
})();
