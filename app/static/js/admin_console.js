/**
 * Unified Admin Command Console Controller
 * Manages Overview analytics & activity logs, Alert CRUD + Publish/Close,
 * Citizen Report triage + search/filters, User governance,
 * Emergency Contact CRUD, and Safety Guidelines CRUD.
 */

document.addEventListener("DOMContentLoaded", () => {
  const {
    apiFetch,
    escapeHtml,
    formatDateTime,
    toDatetimeLocalValue,
    severityBadge,
    statusBadge,
    confirmAction,
    setButtonLoading,
    showToast,
  } = window.AegisUI;

  const TAB_META = {
    overview: {
      title: "Operations Overview",
      subtitle: "Live database telemetry, charts, recent reports, and administrative audit trail",
      path: "/admin/dashboard",
    },
    alerts: {
      title: "Disaster Alert Management",
      subtitle: "Create, edit, publish/unpublish, activate/deactivate, and resolve alerts",
      path: "/admin/alerts",
    },
    reports: {
      title: "Disaster Report Management",
      subtitle: "Search, filter, approve/reject citizen reports, and convert verified incidents into alerts",
      path: "/admin/reports",
    },
    users: {
      title: "User Management",
      subtitle: "Inspect registered citizens and administrators and manage account status",
      path: "/admin/users",
    },
    contacts: {
      title: "Emergency Contact Management",
      subtitle: "Add, edit, delete, and organize emergency response numbers",
      path: "/admin/emergency-contacts",
    },
    guidelines: {
      title: "Safety Guidelines Management",
      subtitle: "Create, update, publish/unpublish Before, During, and After preparedness protocols",
      path: "/admin/safety-guidelines",
    },
  };

  let currentTab = document.body.dataset.initialTab || "overview";
  const sidebarEl = document.getElementById("adminSidebar");
  const backdropEl = document.getElementById("adminSidebarBackdrop");
  const openSidebarBtn = document.getElementById("openSidebarBtn");
  const closeSidebarBtn = document.getElementById("closeSidebarBtn");
  const navButtons = document.querySelectorAll("[data-admin-tab]");
  const panels = document.querySelectorAll(".admin-panel");

  const sectionTitleEl = document.getElementById("consoleSectionTitle");
  const sectionSubtitleEl = document.getElementById("consoleSectionSubtitle");
  const topbarRefreshBtn = document.getElementById("topbarRefreshBtn");
  const topbarNewAlertBtn = document.getElementById("topbarNewAlertBtn");
  const quickPendingJumpBtn = document.getElementById("quickPendingJumpBtn");

  const chartInstances = { severity: null, type: null, reports: null };
  let lastOverviewCharts = null;

  let cachedAlerts = [];
  let cachedReports = [];
  let cachedUsers = [];
  let cachedContacts = [];
  let cachedGuidelines = [];
  let activeReportFilter = "all";
  let activeReviewReportId = null;

  const alertModal = bootstrap.Modal.getOrCreateInstance(document.getElementById("alertFormModal"));
  const reviewModal = bootstrap.Modal.getOrCreateInstance(document.getElementById("reviewReportModal"));
  const convertModal = bootstrap.Modal.getOrCreateInstance(document.getElementById("convertReportModal"));
  const userDetailModal = bootstrap.Modal.getOrCreateInstance(document.getElementById("userDetailModal"));
  const contactModal = bootstrap.Modal.getOrCreateInstance(document.getElementById("contactFormModal"));
  const guidelineModal = bootstrap.Modal.getOrCreateInstance(document.getElementById("guidelineFormModal"));

  function closeMobileSidebar() {
    sidebarEl.classList.remove("open");
    backdropEl.classList.remove("show");
  }

  openSidebarBtn?.addEventListener("click", () => {
    sidebarEl.classList.add("open");
    backdropEl.classList.add("show");
  });
  closeSidebarBtn?.addEventListener("click", closeMobileSidebar);
  backdropEl?.addEventListener("click", closeMobileSidebar);

  function switchTab(tabName, pushHistory = true) {
    if (!TAB_META[tabName]) tabName = "overview";
    currentTab = tabName;

    navButtons.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.adminTab === tabName);
    });
    panels.forEach((panel) => {
      panel.classList.toggle("d-none", panel.id !== `panel-${tabName}`);
    });

    sectionTitleEl.textContent = TAB_META[tabName].title;
    sectionSubtitleEl.textContent = TAB_META[tabName].subtitle;

    if (pushHistory && window.location.pathname !== TAB_META[tabName].path) {
      window.history.pushState({ tab: tabName }, "", TAB_META[tabName].path);
    }

    closeMobileSidebar();
    loadTabData(tabName);
  }

  window.addEventListener("popstate", (event) => {
    const tab = event.state?.tab || "overview";
    switchTab(tab, false);
  });

  navButtons.forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.adminTab));
  });

  document.querySelectorAll("[data-jump-tab]").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.jumpTab));
  });

  quickPendingJumpBtn.addEventListener("click", () => {
    activeReportFilter = "Pending";
    syncReportFilterButtons();
    switchTab("reports");
  });

  topbarRefreshBtn.addEventListener("click", () => loadTabData(currentTab));

  async function refreshSidebarBadges() {
    try {
      const data = await apiFetch("/api/admin/overview");
      const c = data.counts;
      document.getElementById("sidebarActiveAlertsBadge").textContent = c.active_alerts;
      document.getElementById("sidebarPendingReportsBadge").textContent = c.pending_reports;
      document.getElementById("sidebarUsersBadge").textContent = c.total_users;
      document.getElementById("sidebarContactsBadge").textContent = c.total_contacts;
      document.getElementById("sidebarGuidelinesBadge").textContent = c.total_guidelines;
      document.getElementById("topbarPendingCount").textContent = c.pending_reports;
      return data;
    } catch {
      return null;
    }
  }

  async function loadTabData(tabName) {
    if (tabName === "overview") await loadOverview();
    else if (tabName === "alerts") await loadAdminAlerts();
    else if (tabName === "reports") await loadAdminReports();
    else if (tabName === "users") await loadAdminUsers();
    else if (tabName === "contacts") await loadAdminContacts();
    else if (tabName === "guidelines") await loadAdminGuidelines();
  }

  // =========================================================================
  // PANEL 1: OVERVIEW + CHARTS + RECENT REPORTS + ACTIVITY LOGS
  // =========================================================================
  async function loadOverview() {
    const loadingEl = document.getElementById("overviewLoading");
    const contentEl = document.getElementById("overviewContent");
    loadingEl.classList.remove("d-none");

    try {
      const overview = await apiFetch("/api/admin/overview");
      const c = overview.counts;

      document.getElementById("statTotalUsers").textContent = c.total_users;
      document.getElementById("statTotalAlerts").textContent = c.total_alerts;
      document.getElementById("statActiveAlerts").textContent = c.active_alerts;
      document.getElementById("statPendingReports").textContent = c.pending_reports;
      document.getElementById("statApprovedReports").textContent = c.approved_reports;
      document.getElementById("statRejectedReports").textContent = c.rejected_reports;

      document.getElementById("sidebarActiveAlertsBadge").textContent = c.active_alerts;
      document.getElementById("sidebarPendingReportsBadge").textContent = c.pending_reports;
      document.getElementById("sidebarUsersBadge").textContent = c.total_users;
      document.getElementById("sidebarContactsBadge").textContent = c.total_contacts;
      document.getElementById("sidebarGuidelinesBadge").textContent = c.total_guidelines;
      document.getElementById("topbarPendingCount").textContent = c.pending_reports;

      lastOverviewCharts = overview.charts;
      renderCharts(overview.charts);
      renderOverviewQueues(overview.recent_reports || [], overview.recent_activity || []);
      contentEl.classList.remove("d-none");
    } catch (err) {
      showToast(err.message || "Failed to load admin overview.", "danger");
    } finally {
      loadingEl.classList.add("d-none");
    }
  }

  function renderCharts(charts) {
    if (typeof Chart === "undefined" || !charts) return;

    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const textColor = isDark ? "#cbd5e1" : "#334155";
    const gridColor = isDark ? "rgba(148, 163, 184, 0.14)" : "rgba(15, 23, 42, 0.08)";

    Object.keys(chartInstances).forEach((k) => {
      if (chartInstances[k]) {
        chartInstances[k].destroy();
        chartInstances[k] = null;
      }
    });

    const sev = charts.alerts_by_severity || {};
    chartInstances.severity = new Chart(document.getElementById("severityChart"), {
      type: "doughnut",
      data: {
        labels: ["Low", "Moderate", "High", "Critical"],
        datasets: [
          {
            data: [sev.Low || 0, sev.Moderate || 0, sev.High || 0, sev.Critical || 0],
            backgroundColor: ["#2563eb", "#d97706", "#ea580c", "#dc2626"],
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { color: textColor } } },
      },
    });

    const types = charts.alerts_by_type || {};
    chartInstances.type = new Chart(document.getElementById("typeChart"), {
      type: "bar",
      data: {
        labels: Object.keys(types),
        datasets: [
          {
            label: "Alerts",
            data: Object.values(types),
            backgroundColor: isDark ? "#38bdf8" : "#2563eb",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: textColor }, grid: { color: gridColor } },
          y: { beginAtZero: true, ticks: { precision: 0, color: textColor }, grid: { color: gridColor } },
        },
      },
    });

    const reps = charts.reports_by_status || {};
    chartInstances.reports = new Chart(document.getElementById("reportsChart"), {
      type: "bar",
      data: {
        labels: ["Pending", "Approved", "Rejected"],
        datasets: [
          {
            label: "Reports",
            data: [reps.Pending || 0, reps.Approved || 0, reps.Rejected || 0],
            backgroundColor: ["#f59e0b", "#10b981", "#ef4444"],
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: textColor }, grid: { color: gridColor } },
          y: { beginAtZero: true, ticks: { precision: 0, color: textColor }, grid: { color: gridColor } },
        },
      },
    });
  }

  window.addEventListener("aegis:theme-changed", () => {
    if (lastOverviewCharts && currentTab === "overview") {
      renderCharts(lastOverviewCharts);
    }
  });

  function renderOverviewQueues(recentReports, recentActivity) {
    const reportsEl = document.getElementById("overviewRecentReportsList");
    const activityEl = document.getElementById("overviewActivityList");

    if (recentReports.length === 0) {
      reportsEl.innerHTML = `<div class="p-3 rounded bg-light text-secondary small text-center">No disaster reports submitted yet.</div>`;
    } else {
      reportsEl.innerHTML = recentReports
        .map(
          (r) => `
          <div class="p-3 rounded border bg-light d-flex justify-content-between align-items-center gap-2">
            <div class="min-w-0">
              <div class="fw-bold small text-truncate">
                <span class="font-mono text-primary me-1">#${r.id}</span>
                ${escapeHtml(r.disaster_type)} &mdash; ${escapeHtml(r.location)}
              </div>
              <div class="text-muted" style="font-size: 0.78rem;">
                By ${escapeHtml(r.reporter?.full_name || "Citizen")} &bull; ${formatDateTime(r.created_at)}
              </div>
            </div>
            <div class="d-flex align-items-center gap-2 flex-shrink-0">
              ${statusBadge(r.status)}
              <button type="button" class="btn btn-sm btn-navy" data-overview-review="${r.id}">
                Review
              </button>
            </div>
          </div>
        `
        )
        .join("");
    }

    if (recentActivity.length === 0) {
      activityEl.innerHTML = `<div class="p-3 rounded bg-light text-secondary small text-center">No administrative actions logged yet.</div>`;
    } else {
      activityEl.innerHTML = recentActivity
        .map(
          (act) => `
          <div class="p-3 rounded border bg-light d-flex justify-content-between align-items-start gap-2">
            <div class="min-w-0">
              <div class="fw-bold small text-truncate">
                <span class="badge bg-dark me-1">${escapeHtml(act.action)}</span>
                ${escapeHtml(act.details)}
              </div>
              <div class="text-muted mt-1" style="font-size: 0.76rem;">
                By ${escapeHtml(act.admin_name || "Admin")} &bull; ${formatDateTime(act.created_at)}
              </div>
            </div>
          </div>
        `
        )
        .join("");
    }
  }

  document.getElementById("clearOverviewReports").addEventListener("click", () => {
    document.getElementById("overviewRecentReportsList").innerHTML =
      `<div class="p-3 rounded bg-light text-secondary small text-center">Overview list cleared. Reports remain in Disaster Reports.</div>`;
  });

  document.getElementById("clearOverviewActivity").addEventListener("click", () => {
    document.getElementById("overviewActivityList").innerHTML =
      `<div class="p-3 rounded bg-light text-secondary small text-center">Activity list cleared.</div>`;
  });

  document.getElementById("overviewRecentReportsList").addEventListener("click", async (event) => {
    const btn = event.target.closest("[data-overview-review]");
    if (!btn) return;
    const reportId = Number(btn.dataset.overviewReview);
    try {
      const res = await apiFetch("/api/admin/reports");
      cachedReports = res.reports || [];
      const found = cachedReports.find((r) => r.id === reportId);
      if (found) openReviewModal(found);
    } catch (err) {
      showToast(err.message || "Unable to load report details.", "danger");
    }
  });

  // =========================================================================
  // PANEL 2: DISASTER ALERT MANAGEMENT
  // =========================================================================
  const alertSearchEl = document.getElementById("adminAlertSearch");
  const alertSevEl = document.getElementById("adminAlertSeverityFilter");
  const alertStatusEl = document.getElementById("adminAlertStatusFilter");
  const alertsTbody = document.getElementById("adminAlertsTbody");
  const alertForm = document.getElementById("adminAlertForm");
  const alertModalError = document.getElementById("alertModalError");
  const saveAlertBtn = document.getElementById("saveAlertBtn");

  async function loadAdminAlerts() {
    const loadingEl = document.getElementById("adminAlertsLoading");
    const tableCard = document.getElementById("adminAlertsTableCard");
    const emptyEl = document.getElementById("adminAlertsEmpty");

    loadingEl.classList.remove("d-none");
    tableCard.classList.add("d-none");
    emptyEl.classList.add("d-none");

    const params = new URLSearchParams();
    if (alertSearchEl.value.trim()) params.set("search", alertSearchEl.value.trim());
    if (alertSevEl.value !== "all") params.set("severity", alertSevEl.value);
    if (alertStatusEl.value !== "all") params.set("status", alertStatusEl.value);

    try {
      const data = await apiFetch(`/api/admin/alerts?${params.toString()}`);
      cachedAlerts = data.alerts || [];
      if (cachedAlerts.length === 0) {
        alertsTbody.innerHTML = "";
        emptyEl.classList.remove("d-none");
      } else {
        alertsTbody.innerHTML = cachedAlerts
          .map(
            (a) => `
            <tr>
              <td>
                <div class="fw-bold text-dark">${escapeHtml(a.title)}</div>
                <div class="small font-mono text-muted">#${a.id}</div>
              </td>
              <td><span class="badge bg-light text-dark border">${escapeHtml(a.disaster_type)}</span></td>
              <td class="small">${escapeHtml(a.location)}</td>
              <td>${severityBadge(a.severity)}</td>
              <td>
                <div class="d-flex flex-wrap gap-1 align-items-center">
                  ${statusBadge(a.status)}
                  <span class="badge ${a.is_published ? "bg-primary bg-opacity-10 text-primary" : "bg-secondary bg-opacity-25 text-secondary"}">
                    ${a.is_published ? "Published" : "Unpublished"}
                  </span>
                </div>
                <div class="small text-muted mt-1">${a.is_active ? "Active Feed" : "Inactive"}</div>
              </td>
              <td class="small text-secondary">${formatDateTime(a.occurred_at)}</td>
              <td class="text-end">
                <div class="btn-group btn-group-sm">
                  <button type="button" class="btn btn-outline-primary" data-edit-alert="${a.id}" title="Edit Alert">
                    <i class="bi bi-pencil"></i>
                  </button>
                  <button type="button" class="btn ${a.is_published ? "btn-outline-secondary" : "btn-outline-info"}"
                          data-publish-alert="${a.id}" title="${a.is_published ? "Unpublish" : "Publish"}">
                    <i class="bi ${a.is_published ? "bi-eye-slash" : "bi-eye"}"></i>
                  </button>
                  <button type="button" class="btn ${a.is_active ? "btn-outline-warning" : "btn-outline-success"}"
                          data-toggle-alert="${a.id}" title="${a.is_active ? "Deactivate" : "Activate"}">
                    <i class="bi ${a.is_active ? "bi-pause-circle" : "bi-play-circle"}"></i>
                  </button>
                  <button type="button" class="btn btn-outline-success" data-resolve-alert="${a.id}" title="Close / Mark Resolved"
                          ${a.status === "Resolved" ? "disabled" : ""}>
                    <i class="bi bi-check2-all"></i>
                  </button>
                  <button type="button" class="btn btn-outline-danger" data-delete-alert="${a.id}" title="Delete Alert">
                    <i class="bi bi-trash"></i>
                  </button>
                </div>
              </td>
            </tr>
          `
          )
          .join("");
        tableCard.classList.remove("d-none");
      }
      refreshSidebarBadges();
    } catch (err) {
      showToast(err.message || "Failed to load alerts.", "danger");
    } finally {
      loadingEl.classList.add("d-none");
    }
  }

  function openAlertModal(alert = null) {
    alertModalError.classList.add("d-none");
    if (alert) {
      document.getElementById("alertModalTitle").textContent = `Edit Disaster Alert #${alert.id}`;
      document.getElementById("alertIdField").value = alert.id;
      document.getElementById("alertTitleField").value = alert.title;
      document.getElementById("alertTypeField").value = alert.disaster_type;
      document.getElementById("alertSeverityField").value = alert.severity;
      document.getElementById("alertStatusField").value = alert.status;
      document.getElementById("alertLocationField").value = alert.location;
      document.getElementById("alertOccurredAtField").value = toDatetimeLocalValue(alert.occurred_at);
      document.getElementById("alertDescriptionField").value = alert.description;
      document.getElementById("alertSafetyField").value = alert.safety_instructions;
      document.getElementById("alertIsActiveField").checked = Boolean(alert.is_active);
      document.getElementById("alertIsPublishedField").checked = Boolean(alert.is_published);
    } else {
      document.getElementById("alertModalTitle").textContent = "Create New Disaster Alert";
      alertForm.reset();
      document.getElementById("alertIdField").value = "";
      document.getElementById("alertOccurredAtField").value = toDatetimeLocalValue();
      document.getElementById("alertIsActiveField").checked = true;
      document.getElementById("alertIsPublishedField").checked = true;
    }
    alertModal.show();
  }

  document.getElementById("openCreateAlertBtn").addEventListener("click", () => openAlertModal(null));
  topbarNewAlertBtn.addEventListener("click", () => openAlertModal(null));

  alertForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    alertModalError.classList.add("d-none");
    const alertId = document.getElementById("alertIdField").value;

    const payload = {
      title: document.getElementById("alertTitleField").value.trim(),
      disaster_type: document.getElementById("alertTypeField").value,
      severity: document.getElementById("alertSeverityField").value,
      status: document.getElementById("alertStatusField").value,
      location: document.getElementById("alertLocationField").value.trim(),
      occurred_at: document.getElementById("alertOccurredAtField").value,
      description: document.getElementById("alertDescriptionField").value.trim(),
      safety_instructions: document.getElementById("alertSafetyField").value.trim(),
      is_active: document.getElementById("alertIsActiveField").checked,
      is_published: document.getElementById("alertIsPublishedField").checked,
    };

    setButtonLoading(saveAlertBtn, true, "Saving...");
    try {
      if (alertId) {
        await apiFetch(`/api/admin/alerts/${alertId}`, { method: "PUT", body: payload });
        showToast("Disaster alert updated.", "success");
      } else {
        await apiFetch("/api/admin/alerts", { method: "POST", body: payload });
        showToast("Disaster alert created.", "success");
      }
      alertModal.hide();
      await loadTabData(currentTab);
    } catch (err) {
      alertModalError.textContent = err.message || "Failed to save alert.";
      alertModalError.classList.remove("d-none");
    } finally {
      setButtonLoading(saveAlertBtn, false);
    }
  });

  alertsTbody.addEventListener("click", async (event) => {
    const editBtn = event.target.closest("[data-edit-alert]");
    const publishBtn = event.target.closest("[data-publish-alert]");
    const toggleBtn = event.target.closest("[data-toggle-alert]");
    const resolveBtn = event.target.closest("[data-resolve-alert]");
    const deleteBtn = event.target.closest("[data-delete-alert]");

    if (editBtn) {
      const found = cachedAlerts.find((a) => a.id === Number(editBtn.dataset.editAlert));
      if (found) openAlertModal(found);
    } else if (publishBtn) {
      const found = cachedAlerts.find((a) => a.id === Number(publishBtn.dataset.publishAlert));
      if (!found) return;
      const nextPublished = !found.is_published;
      try {
        await apiFetch(`/api/admin/alerts/${found.id}/status`, {
          method: "PATCH",
          body: { is_published: nextPublished },
        });
        showToast(`Alert ${nextPublished ? "published" : "unpublished"}.`, "success");
        await loadAdminAlerts();
      } catch (err) {
        showToast(err.message || "Failed to update publish status.", "danger");
      }
    } else if (toggleBtn) {
      const found = cachedAlerts.find((a) => a.id === Number(toggleBtn.dataset.toggleAlert));
      if (!found) return;
      const nextActive = !found.is_active;
      try {
        await apiFetch(`/api/admin/alerts/${found.id}/status`, {
          method: "PATCH",
          body: { is_active: nextActive, status: nextActive ? "Active" : "Inactive" },
        });
        showToast(`Alert ${nextActive ? "activated" : "deactivated"}.`, "success");
        await loadAdminAlerts();
      } catch (err) {
        showToast(err.message || "Failed to update alert status.", "danger");
      }
    } else if (resolveBtn) {
      const id = Number(resolveBtn.dataset.resolveAlert);
      const ok = await confirmAction({
        title: "Close & Resolve Alert",
        message: `Mark alert #${id} as Resolved and close active warning status?`,
        confirmText: "Close Alert",
        confirmVariant: "btn-success",
      });
      if (!ok) return;
      try {
        await apiFetch(`/api/admin/alerts/${id}/status`, {
          method: "PATCH",
          body: { status: "Resolved", is_active: false },
        });
        showToast("Alert marked as Resolved.", "success");
        await loadAdminAlerts();
      } catch (err) {
        showToast(err.message || "Failed to close alert.", "danger");
      }
    } else if (deleteBtn) {
      const id = Number(deleteBtn.dataset.deleteAlert);
      const ok = await confirmAction({
        title: "Delete Disaster Alert",
        message: `Permanently delete alert #${id}? This action cannot be undone.`,
        confirmText: "Delete Alert",
        confirmVariant: "btn-danger",
      });
      if (!ok) return;
      try {
        await apiFetch(`/api/admin/alerts/${id}`, { method: "DELETE" });
        showToast("Disaster alert deleted.", "success");
        await loadAdminAlerts();
      } catch (err) {
        showToast(err.message || "Failed to delete alert.", "danger");
      }
    }
  });

  let alertDebounce = null;
  alertSearchEl.addEventListener("input", () => {
    clearTimeout(alertDebounce);
    alertDebounce = setTimeout(loadAdminAlerts, 250);
  });
  [alertSevEl, alertStatusEl].forEach((el) => el.addEventListener("change", loadAdminAlerts));

  // =========================================================================
  // PANEL 3: DISASTER REPORT MANAGEMENT
  // =========================================================================
  const reportSearchEl = document.getElementById("adminReportSearch");
  const reportTypeEl = document.getElementById("adminReportTypeFilter");
  const reportLocationEl = document.getElementById("adminReportLocationFilter");
  const reportFilterBtns = document.querySelectorAll("[data-report-filter]");
  const reportsTbody = document.getElementById("adminReportsTbody");
  const reviewBody = document.getElementById("reviewReportBody");
  const approveBtn = document.getElementById("approveReportBtn");
  const rejectBtn = document.getElementById("rejectReportBtn");
  const convertForm = document.getElementById("convertReportForm");
  const convertError = document.getElementById("convertModalError");
  const confirmConvertBtn = document.getElementById("confirmConvertBtn");

  function syncReportFilterButtons() {
    reportFilterBtns.forEach((btn) => {
      const isMatch = btn.dataset.reportFilter === activeReportFilter;
      btn.classList.toggle("btn-navy", isMatch);
      btn.classList.toggle("active", isMatch);
      btn.classList.toggle("btn-outline-secondary", !isMatch);
    });
  }

  reportFilterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeReportFilter = btn.dataset.reportFilter;
      syncReportFilterButtons();
      loadAdminReports();
    });
  });

  async function loadAdminReports() {
    const loadingEl = document.getElementById("adminReportsLoading");
    const tableCard = document.getElementById("adminReportsTableCard");
    const emptyEl = document.getElementById("adminReportsEmpty");
    const countEl = document.getElementById("adminReportsCount");

    loadingEl.classList.remove("d-none");
    tableCard.classList.add("d-none");
    emptyEl.classList.add("d-none");

    const params = new URLSearchParams();
    if (activeReportFilter !== "all") params.set("status", activeReportFilter);
    if (reportSearchEl.value.trim()) params.set("search", reportSearchEl.value.trim());
    if (reportTypeEl.value !== "all") params.set("type", reportTypeEl.value);
    if (reportLocationEl.value.trim()) params.set("location", reportLocationEl.value.trim());

    try {
      const data = await apiFetch(`/api/admin/reports?${params.toString()}`);
      cachedReports = data.reports || [];
      countEl.textContent = `${cachedReports.length} report${cachedReports.length === 1 ? "" : "s"} shown`;

      if (cachedReports.length === 0) {
        reportsTbody.innerHTML = "";
        emptyEl.classList.remove("d-none");
      } else {
        reportsTbody.innerHTML = cachedReports
          .map((r) => {
            const convertBtn =
              r.status !== "Rejected" && !r.converted_alert_id
                ? `<button type="button" class="btn btn-sm btn-outline-primary" data-convert-report="${r.id}">
                     <i class="bi bi-broadcast me-1"></i>Convert
                   </button>`
                : r.converted_alert_id
                ? `<a href="/alerts/${r.converted_alert_id}" class="btn btn-sm btn-light border font-mono">Alert #${r.converted_alert_id}</a>`
                : "";

            return `
              <tr>
                <td>
                  <div class="fw-bold">${escapeHtml(r.disaster_type)}</div>
                  <div class="small font-mono text-muted">#${r.id}</div>
                </td>
                <td>
                  <div class="fw-medium">${escapeHtml(r.reporter?.full_name || "Citizen")}</div>
                  <div class="small text-muted">${escapeHtml(r.reporter?.email || "")}</div>
                </td>
                <td class="small">${escapeHtml(r.location)}</td>
                <td class="small text-secondary">${formatDateTime(r.reported_at)}</td>
                <td>${statusBadge(r.status)}</td>
                <td class="text-end">
                  <div class="d-inline-flex flex-wrap gap-1 justify-content-end">
                    <button type="button" class="btn btn-sm btn-navy" data-review-report="${r.id}">
                      <i class="bi bi-eye me-1"></i>Details / Review
                    </button>
                    ${convertBtn}
                    <button type="button" class="btn btn-sm btn-outline-danger" data-delete-report="${r.id}">
                      <i class="bi bi-trash me-1"></i>Delete
                    </button>
                  </div>
                </td>
              </tr>
            `;
          })
          .join("");
        tableCard.classList.remove("d-none");
      }
      refreshSidebarBadges();
    } catch (err) {
      showToast(err.message || "Failed to load reports.", "danger");
    } finally {
      loadingEl.classList.add("d-none");
    }
  }

  let reportDebounce = null;
  [reportSearchEl, reportLocationEl].forEach((el) => {
    el.addEventListener("input", () => {
      clearTimeout(reportDebounce);
      reportDebounce = setTimeout(loadAdminReports, 250);
    });
  });
  reportTypeEl.addEventListener("change", loadAdminReports);

  function openReviewModal(report) {
    activeReviewReportId = report.id;
    const imageSection = report.image_url
      ? `<div class="mb-3">
           <label class="form-label small fw-bold text-secondary">Uploaded Evidence Photo</label>
           <div><img src="${escapeHtml(report.image_url)}" alt="Report Image" class="img-fluid rounded border" style="max-height: 250px;"></div>
         </div>`
      : "";

    reviewBody.innerHTML = `
      <div class="d-flex justify-content-between align-items-center mb-3">
        <div>
          <span class="badge bg-dark me-2">${escapeHtml(report.disaster_type)}</span>
          ${statusBadge(report.status)}
        </div>
        <span class="small font-mono text-muted">REPORT #${report.id}</span>
      </div>
      <div class="row g-2 small mb-3">
        <div class="col-md-6"><strong>Reporter:</strong> ${escapeHtml(report.reporter?.full_name || "N/A")} (${escapeHtml(report.reporter?.email || "")})</div>
        <div class="col-md-6"><strong>Observed:</strong> ${formatDateTime(report.reported_at)}</div>
        <div class="col-12"><strong>Location:</strong> ${escapeHtml(report.location)}</div>
      </div>
      <div class="p-3 rounded bg-light border mb-3">
        <div class="small fw-bold text-secondary mb-1">Description</div>
        <div style="white-space: pre-line;">${escapeHtml(report.description)}</div>
      </div>
      ${imageSection}
      <div class="mb-2">
        <label for="adminRemarksInput" class="form-label fw-semibold">Administrative Remarks</label>
        <textarea id="adminRemarksInput" class="form-control" rows="2" placeholder="Add verification notes or guidance...">${escapeHtml(
          report.admin_remarks || ""
        )}</textarea>
      </div>
    `;
    reviewModal.show();
  }

  async function submitReportDecision(decision) {
    if (!activeReviewReportId) return;
    const ok = await confirmAction({
      title: `${decision === "Approved" ? "Approve" : "Reject"} Disaster Report`,
      message: `Confirm marking Report #${activeReviewReportId} as ${decision}?`,
      confirmText: decision === "Approved" ? "Approve Report" : "Reject Report",
      confirmVariant: decision === "Approved" ? "btn-success" : "btn-danger",
    });
    if (!ok) return;

    const remarks = document.getElementById("adminRemarksInput")?.value.trim() || "";
    const targetBtn = decision === "Approved" ? approveBtn : rejectBtn;
    setButtonLoading(targetBtn, true, "Saving...");
    try {
      await apiFetch(`/api/admin/reports/${activeReviewReportId}/review`, {
        method: "PATCH",
        body: { status: decision, admin_remarks: remarks },
      });
      showToast(`Report marked as ${decision}.`, "success");
      reviewModal.hide();
      await loadTabData(currentTab);
    } catch (err) {
      showToast(err.message || "Failed to review report.", "danger");
    } finally {
      setButtonLoading(targetBtn, false);
    }
  }

  approveBtn.addEventListener("click", () => submitReportDecision("Approved"));
  rejectBtn.addEventListener("click", () => submitReportDecision("Rejected"));

  function openConvertModal(report) {
    convertError.classList.add("d-none");
    document.getElementById("convertReportIdField").value = report.id;
    document.getElementById("convertTitleField").value = `[DEMO] ${report.disaster_type} Alert - ${report.location}`;
    document.getElementById("convertLocationField").value = report.location;
    document.getElementById("convertDescriptionField").value = report.description;
    document.getElementById("convertSafetyField").value =
      "Avoid the affected area, follow local responder guidance, and keep emergency contacts (112 / 108 / 101 / 100) accessible.";
    convertModal.show();
  }

  convertForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    convertError.classList.add("d-none");
    const reportId = document.getElementById("convertReportIdField").value;

    setButtonLoading(confirmConvertBtn, true, "Publishing...");
    try {
      await apiFetch(`/api/admin/reports/${reportId}/convert`, {
        method: "POST",
        body: {
          title: document.getElementById("convertTitleField").value.trim(),
          severity: document.getElementById("convertSeverityField").value,
          status: document.getElementById("convertStatusField").value,
          location: document.getElementById("convertLocationField").value.trim(),
          description: document.getElementById("convertDescriptionField").value.trim(),
          safety_instructions: document.getElementById("convertSafetyField").value.trim(),
        },
      });
      showToast("Report converted into a live disaster alert!", "success");
      convertModal.hide();
      await loadTabData(currentTab);
    } catch (err) {
      convertError.textContent = err.message || "Failed to convert report.";
      convertError.classList.remove("d-none");
    } finally {
      setButtonLoading(confirmConvertBtn, false);
    }
  });

  reportsTbody.addEventListener("click", async (event) => {
    const revBtn = event.target.closest("[data-review-report]");
    const convBtn = event.target.closest("[data-convert-report]");
    const delBtn = event.target.closest("[data-delete-report]");
    if (delBtn) {
      const reportId = Number(delBtn.dataset.deleteReport);
      const ok = await confirmAction({ title: "Delete Disaster Report", message: `Permanently delete report #${reportId}? This cannot be undone.`, confirmText: "Delete", confirmVariant: "btn-danger" });
      if (!ok) return;
      try {
        await apiFetch(`/api/admin/reports/${reportId}`, { method: "DELETE" });
        showToast("Disaster report deleted.", "success");
        await loadAdminReports();
        if (currentTab === "overview") await loadOverview();
      } catch (err) { showToast(err.message || "Failed to delete report.", "danger"); }
    } else if (revBtn) {
      const found = cachedReports.find((r) => r.id === Number(revBtn.dataset.reviewReport));
      if (found) openReviewModal(found);
    } else if (convBtn) {
      const found = cachedReports.find((r) => r.id === Number(convBtn.dataset.convertReport));
      if (found) openConvertModal(found);
    }
  });

  // =========================================================================
  // PANEL 4: USER ACCOUNT GOVERNANCE
  // =========================================================================
  const userSearchEl = document.getElementById("adminUserSearch");
  const userRoleEl = document.getElementById("adminUserRoleFilter");
  const userStatusEl = document.getElementById("adminUserStatusFilter");
  const usersTbody = document.getElementById("adminUsersTbody");
  const userDetailBody = document.getElementById("userDetailBody");

  async function loadAdminUsers() {
    const loadingEl = document.getElementById("adminUsersLoading");
    const tableCard = document.getElementById("adminUsersTableCard");
    const emptyEl = document.getElementById("adminUsersEmpty");

    loadingEl.classList.remove("d-none");
    tableCard.classList.add("d-none");
    emptyEl.classList.add("d-none");

    const params = new URLSearchParams();
    if (userSearchEl.value.trim()) params.set("search", userSearchEl.value.trim());
    if (userRoleEl.value !== "all") params.set("role", userRoleEl.value);
    if (userStatusEl.value !== "all") params.set("status", userStatusEl.value);

    try {
      const data = await apiFetch(`/api/admin/users?${params.toString()}`);
      cachedUsers = data.users || [];
      if (cachedUsers.length === 0) {
        usersTbody.innerHTML = "";
        emptyEl.classList.remove("d-none");
      } else {
        usersTbody.innerHTML = cachedUsers
          .map(
            (u) => `
            <tr>
              <td>
                <div class="fw-bold">${escapeHtml(u.full_name)}</div>
                <div class="small text-muted">${escapeHtml(u.email)}</div>
              </td>
              <td>
                <span class="badge ${u.role === "admin" ? "bg-warning text-dark" : "bg-info text-dark"}">
                  ${escapeHtml(u.role.toUpperCase())}
                </span>
              </td>
              <td class="small font-mono">${u.reports_count ?? 0} reports</td>
              <td>${statusBadge(u.is_active ? "Active" : "Inactive")}</td>
              <td class="small text-secondary">${formatDateTime(u.created_at)}</td>
              <td class="text-end">
                <div class="d-inline-flex gap-1">
                  <button type="button" class="btn btn-sm btn-outline-primary" data-view-user="${u.id}">
                    <i class="bi bi-person-lines-fill me-1"></i>Details
                  </button>
                  <button type="button" class="btn btn-sm ${u.is_active ? "btn-outline-danger" : "btn-outline-success"}"
                          data-toggle-user="${u.id}">
                    ${u.is_active ? "Deactivate" : "Activate"}
                  </button>
                  ${u.role !== "admin" ? `<button type="button" class="btn btn-sm btn-outline-danger" data-delete-user="${u.id}"><i class="bi bi-trash me-1"></i>Delete</button>` : ""}
                </div>
              </td>
            </tr>
          `
          )
          .join("");
        tableCard.classList.remove("d-none");
      }
      refreshSidebarBadges();
    } catch (err) {
      showToast(err.message || "Failed to load users.", "danger");
    } finally {
      loadingEl.classList.add("d-none");
    }
  }

  usersTbody.addEventListener("click", async (event) => {
    const viewBtn = event.target.closest("[data-view-user]");
    const toggleBtn = event.target.closest("[data-toggle-user]");
    const deleteBtn = event.target.closest("[data-delete-user]");

    if (deleteBtn) {
      const userId = Number(deleteBtn.dataset.deleteUser);
      const found = cachedUsers.find((u) => u.id === userId);
      if (!found) return;
      const ok = await confirmAction({ title: "Delete User Account", message: `Permanently delete ${found.full_name} (${found.email}) and their submitted reports? This cannot be undone.`, confirmText: "Delete Account", confirmVariant: "btn-danger" });
      if (!ok) return;
      try {
        await apiFetch(`/api/admin/users/${userId}`, { method: "DELETE" });
        showToast("User account deleted.", "success");
        await loadAdminUsers();
      } catch (err) { showToast(err.message || "Failed to delete user.", "danger"); }
    } else if (viewBtn) {
      const userId = Number(viewBtn.dataset.viewUser);
      try {
        const data = await apiFetch(`/api/admin/users/${userId}`);
        const u = data.user;
        const reportsHtml =
          (u.recent_reports || []).length > 0
            ? u.recent_reports
                .map(
                  (r) => `
                  <li class="list-group-item d-flex justify-content-between align-items-center small">
                    <span><span class="font-mono text-primary me-1">#${r.id}</span><strong>${escapeHtml(r.disaster_type)}</strong> &mdash; ${escapeHtml(r.location)}</span>
                    ${statusBadge(r.status)}
                  </li>
                `
                )
                .join("")
            : `<li class="list-group-item small text-muted">No reports submitted by this user.</li>`;

        userDetailBody.innerHTML = `
          <div class="row g-3 mb-4 small">
            <div class="col-md-6"><strong>Full Name:</strong> ${escapeHtml(u.full_name)}</div>
            <div class="col-md-6"><strong>Email:</strong> ${escapeHtml(u.email)}</div>
            <div class="col-md-6"><strong>Username:</strong> ${escapeHtml(u.username || "Not set")}</div>
            <div class="col-md-6"><strong>Phone:</strong> ${escapeHtml(u.phone || "Not provided")}</div>
            <div class="col-md-6"><strong>Role:</strong> ${escapeHtml(u.role.toUpperCase())}</div>
            <div class="col-md-6"><strong>Account Status:</strong> ${u.is_active ? "Active" : "Inactive"}</div>
            <div class="col-md-12"><strong>Joined:</strong> ${formatDateTime(u.created_at)}</div>
          </div>
          <h6 class="fw-bold mb-2">Submitted Disaster Reports (${u.reports_count || 0} total)</h6>
          <ul class="list-group">${reportsHtml}</ul>
        `;
        userDetailModal.show();
      } catch (err) {
        showToast(err.message || "Failed to load user details.", "danger");
      }
    } else if (toggleBtn) {
      const userId = Number(toggleBtn.dataset.toggleUser);
      const found = cachedUsers.find((u) => u.id === userId);
      if (!found) return;

      const nextActive = !found.is_active;
      const ok = await confirmAction({
        title: `${nextActive ? "Activate" : "Deactivate"} User Account`,
        message: `Are you sure you want to ${nextActive ? "activate" : "deactivate"} ${found.full_name} (${found.email})?`,
        confirmText: nextActive ? "Activate" : "Deactivate",
        confirmVariant: nextActive ? "btn-success" : "btn-danger",
      });
      if (!ok) return;

      try {
        await apiFetch(`/api/admin/users/${userId}/status`, {
          method: "PATCH",
          body: { is_active: nextActive },
        });
        showToast(`User account ${nextActive ? "activated" : "deactivated"}.`, "success");
        await loadAdminUsers();
      } catch (err) {
        showToast(err.message || "Failed to update user account.", "danger");
      }
    }
  });

  let userDebounce = null;
  userSearchEl.addEventListener("input", () => {
    clearTimeout(userDebounce);
    userDebounce = setTimeout(loadAdminUsers, 250);
  });
  [userRoleEl, userStatusEl].forEach((el) => el.addEventListener("change", loadAdminUsers));

  // =========================================================================
  // PANEL 5: EMERGENCY CONTACT MANAGEMENT
  // =========================================================================
  const contactsTbody = document.getElementById("adminContactsTbody");
  const contactForm = document.getElementById("adminContactForm");
  const contactModalError = document.getElementById("contactModalError");
  const saveContactBtn = document.getElementById("saveContactBtn");

  async function loadAdminContacts() {
    const loadingEl = document.getElementById("adminContactsLoading");
    const tableCard = document.getElementById("adminContactsTableCard");
    const emptyEl = document.getElementById("adminContactsEmpty");

    loadingEl.classList.remove("d-none");
    tableCard.classList.add("d-none");
    emptyEl.classList.add("d-none");

    try {
      const data = await apiFetch("/api/admin/contacts");
      cachedContacts = data.contacts || [];
      if (cachedContacts.length === 0) {
        contactsTbody.innerHTML = "";
        emptyEl.classList.remove("d-none");
      } else {
        contactsTbody.innerHTML = cachedContacts
          .map(
            (c) => `
            <tr>
              <td>
                <div class="fw-bold">${escapeHtml(c.name)}</div>
                <div class="small text-muted">${escapeHtml(c.description)}</div>
              </td>
              <td><span class="badge bg-info bg-opacity-10 text-info">${escapeHtml(c.category)}</span></td>
              <td><span class="font-mono fw-bold fs-6">${escapeHtml(c.phone_number)}</span></td>
              <td class="small text-secondary">${escapeHtml(c.region)}</td>
              <td>
                ${c.is_primary ? '<span class="badge bg-danger">Primary</span>' : '<span class="badge bg-secondary">Regional</span>'}
                <span class="small text-muted ms-1">#${c.display_order}</span>
              </td>
              <td class="text-end">
                <div class="btn-group btn-group-sm">
                  <button type="button" class="btn btn-outline-primary" data-edit-contact="${c.id}" title="Edit">
                    <i class="bi bi-pencil"></i>
                  </button>
                  <button type="button" class="btn btn-outline-danger" data-delete-contact="${c.id}" title="Delete">
                    <i class="bi bi-trash"></i>
                  </button>
                </div>
              </td>
            </tr>
          `
          )
          .join("");
        tableCard.classList.remove("d-none");
      }
      refreshSidebarBadges();
    } catch (err) {
      showToast(err.message || "Failed to load emergency contacts.", "danger");
    } finally {
      loadingEl.classList.add("d-none");
    }
  }

  function openContactModal(contact = null) {
    contactModalError.classList.add("d-none");
    if (contact) {
      document.getElementById("contactModalTitle").textContent = "Edit Emergency Contact";
      document.getElementById("contactIdField").value = contact.id;
      document.getElementById("contactNameField").value = contact.name;
      document.getElementById("contactCategoryField").value = contact.category;
      document.getElementById("contactPhoneField").value = contact.phone_number;
      document.getElementById("contactRegionField").value = contact.region;
      document.getElementById("contactOrderField").value = contact.display_order;
      document.getElementById("contactDescriptionField").value = contact.description;
      document.getElementById("contactIsPrimaryField").checked = Boolean(contact.is_primary);
    } else {
      document.getElementById("contactModalTitle").textContent = "Add Emergency Contact";
      contactForm.reset();
      document.getElementById("contactIdField").value = "";
      document.getElementById("contactOrderField").value = cachedContacts.length + 1;
      document.getElementById("contactRegionField").value = "Verify for deployment location";
    }
    contactModal.show();
  }

  document.getElementById("openCreateContactBtn").addEventListener("click", () => openContactModal(null));

  contactForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    contactModalError.classList.add("d-none");
    const contactId = document.getElementById("contactIdField").value;

    const payload = {
      name: document.getElementById("contactNameField").value.trim(),
      category: document.getElementById("contactCategoryField").value.trim(),
      phone_number: document.getElementById("contactPhoneField").value.trim(),
      region: document.getElementById("contactRegionField").value.trim(),
      display_order: Number(document.getElementById("contactOrderField").value || 0),
      description: document.getElementById("contactDescriptionField").value.trim(),
      is_primary: document.getElementById("contactIsPrimaryField").checked,
    };

    setButtonLoading(saveContactBtn, true, "Saving...");
    try {
      if (contactId) {
        await apiFetch(`/api/admin/contacts/${contactId}`, { method: "PUT", body: payload });
        showToast("Emergency contact updated.", "success");
      } else {
        await apiFetch("/api/admin/contacts", { method: "POST", body: payload });
        showToast("Emergency contact added.", "success");
      }
      contactModal.hide();
      await loadAdminContacts();
    } catch (err) {
      contactModalError.textContent = err.message || "Failed to save contact.";
      contactModalError.classList.remove("d-none");
    } finally {
      setButtonLoading(saveContactBtn, false);
    }
  });

  contactsTbody.addEventListener("click", async (event) => {
    const editBtn = event.target.closest("[data-edit-contact]");
    const delBtn = event.target.closest("[data-delete-contact]");

    if (editBtn) {
      const found = cachedContacts.find((c) => c.id === Number(editBtn.dataset.editContact));
      if (found) openContactModal(found);
    } else if (delBtn) {
      const id = Number(delBtn.dataset.deleteContact);
      const ok = await confirmAction({
        title: "Delete Emergency Contact",
        message: "Remove this emergency contact from the directory?",
        confirmText: "Delete Contact",
        confirmVariant: "btn-danger",
      });
      if (!ok) return;
      try {
        await apiFetch(`/api/admin/contacts/${id}`, { method: "DELETE" });
        showToast("Emergency contact deleted.", "success");
        await loadAdminContacts();
      } catch (err) {
        showToast(err.message || "Failed to delete contact.", "danger");
      }
    }
  });

  // =========================================================================
  // PANEL 6: SAFETY GUIDELINES MANAGEMENT
  // =========================================================================
  const guidelinesTbody = document.getElementById("adminGuidelinesTbody");
  const guidelineForm = document.getElementById("adminGuidelineForm");
  const guidelineModalError = document.getElementById("guidelineModalError");
  const saveGuidelineBtn = document.getElementById("saveGuidelineBtn");

  async function loadAdminGuidelines() {
    const loadingEl = document.getElementById("adminGuidelinesLoading");
    const tableCard = document.getElementById("adminGuidelinesTableCard");
    const emptyEl = document.getElementById("adminGuidelinesEmpty");

    loadingEl.classList.remove("d-none");
    tableCard.classList.add("d-none");
    emptyEl.classList.add("d-none");

    try {
      const data = await apiFetch("/api/admin/guidelines");
      cachedGuidelines = data.guidelines || [];
      if (cachedGuidelines.length === 0) {
        guidelinesTbody.innerHTML = "";
        emptyEl.classList.remove("d-none");
      } else {
        guidelinesTbody.innerHTML = cachedGuidelines
          .map(
            (g) => `
            <tr>
              <td><span class="badge bg-dark">${escapeHtml(g.disaster_type)}</span></td>
              <td>
                <div class="fw-bold">${escapeHtml(g.title)}</div>
                <div class="small text-muted">${escapeHtml(g.summary)}</div>
              </td>
              <td class="small font-mono">
                B:${(g.before_steps || []).length} / D:${(g.during_steps || []).length} / A:${(g.after_steps || []).length}
              </td>
              <td>
                <span class="badge ${g.is_published ? "bg-success" : "bg-secondary"}">
                  ${g.is_published ? "Published" : "Unpublished"}
                </span>
              </td>
              <td class="text-end">
                <div class="btn-group btn-group-sm">
                  <button type="button" class="btn btn-outline-primary" data-edit-guideline="${g.id}" title="Edit">
                    <i class="bi bi-pencil"></i>
                  </button>
                  <button type="button" class="btn ${g.is_published ? "btn-outline-warning" : "btn-outline-success"}"
                          data-toggle-guideline="${g.id}" title="${g.is_published ? "Unpublish" : "Publish"}">
                    <i class="bi ${g.is_published ? "bi-eye-slash" : "bi-eye"}"></i>
                  </button>
                  <button type="button" class="btn btn-outline-danger" data-delete-guideline="${g.id}" title="Delete">
                    <i class="bi bi-trash"></i>
                  </button>
                </div>
              </td>
            </tr>
          `
          )
          .join("");
        tableCard.classList.remove("d-none");
      }
      refreshSidebarBadges();
    } catch (err) {
      showToast(err.message || "Failed to load safety guidelines.", "danger");
    } finally {
      loadingEl.classList.add("d-none");
    }
  }

  function openGuidelineModal(guideline = null) {
    guidelineModalError.classList.add("d-none");
    if (guideline) {
      document.getElementById("guidelineModalTitle").textContent = `Edit Safety Guideline — ${guideline.disaster_type}`;
      document.getElementById("guidelineIdField").value = guideline.id;
      document.getElementById("guidelineTypeField").value = guideline.disaster_type;
      document.getElementById("guidelineTitleField").value = guideline.title;
      document.getElementById("guidelineOrderField").value = guideline.display_order;
      document.getElementById("guidelineSummaryField").value = guideline.summary;
      document.getElementById("guidelineBeforeField").value = (guideline.before_steps || []).join("\n");
      document.getElementById("guidelineDuringField").value = (guideline.during_steps || []).join("\n");
      document.getElementById("guidelineAfterField").value = (guideline.after_steps || []).join("\n");
      document.getElementById("guidelineIsPublishedField").checked = Boolean(guideline.is_published);
    } else {
      document.getElementById("guidelineModalTitle").textContent = "Add Safety Guideline";
      guidelineForm.reset();
      document.getElementById("guidelineIdField").value = "";
      document.getElementById("guidelineOrderField").value = cachedGuidelines.length + 1;
      document.getElementById("guidelineIsPublishedField").checked = true;
    }
    guidelineModal.show();
  }

  document.getElementById("openCreateGuidelineBtn").addEventListener("click", () => openGuidelineModal(null));

  guidelineForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    guidelineModalError.classList.add("d-none");
    const guidelineId = document.getElementById("guidelineIdField").value;

    const payload = {
      disaster_type: document.getElementById("guidelineTypeField").value.trim(),
      title: document.getElementById("guidelineTitleField").value.trim(),
      display_order: Number(document.getElementById("guidelineOrderField").value || 0),
      summary: document.getElementById("guidelineSummaryField").value.trim(),
      before_steps: document.getElementById("guidelineBeforeField").value,
      during_steps: document.getElementById("guidelineDuringField").value,
      after_steps: document.getElementById("guidelineAfterField").value,
      is_published: document.getElementById("guidelineIsPublishedField").checked,
    };

    setButtonLoading(saveGuidelineBtn, true, "Saving...");
    try {
      if (guidelineId) {
        await apiFetch(`/api/admin/guidelines/${guidelineId}`, { method: "PUT", body: payload });
        showToast("Safety guideline updated.", "success");
      } else {
        await apiFetch("/api/admin/guidelines", { method: "POST", body: payload });
        showToast("Safety guideline created.", "success");
      }
      guidelineModal.hide();
      await loadAdminGuidelines();
    } catch (err) {
      guidelineModalError.textContent = err.message || "Failed to save guideline.";
      guidelineModalError.classList.remove("d-none");
    } finally {
      setButtonLoading(saveGuidelineBtn, false);
    }
  });

  guidelinesTbody.addEventListener("click", async (event) => {
    const editBtn = event.target.closest("[data-edit-guideline]");
    const toggleBtn = event.target.closest("[data-toggle-guideline]");
    const delBtn = event.target.closest("[data-delete-guideline]");

    if (editBtn) {
      const found = cachedGuidelines.find((g) => g.id === Number(editBtn.dataset.editGuideline));
      if (found) openGuidelineModal(found);
    } else if (toggleBtn) {
      const found = cachedGuidelines.find((g) => g.id === Number(toggleBtn.dataset.toggleGuideline));
      if (!found) return;
      const nextPublished = !found.is_published;
      try {
        await apiFetch(`/api/admin/guidelines/${found.id}/publish`, {
          method: "PATCH",
          body: { is_published: nextPublished },
        });
        showToast(`Safety guideline ${nextPublished ? "published" : "unpublished"}.`, "success");
        await loadAdminGuidelines();
      } catch (err) {
        showToast(err.message || "Failed to update visibility.", "danger");
      }
    } else if (delBtn) {
      const id = Number(delBtn.dataset.deleteGuideline);
      const ok = await confirmAction({
        title: "Delete Safety Guideline",
        message: "Permanently delete this safety guideline?",
        confirmText: "Delete Guideline",
        confirmVariant: "btn-danger",
      });
      if (!ok) return;
      try {
        await apiFetch(`/api/admin/guidelines/${id}`, { method: "DELETE" });
        showToast("Safety guideline deleted.", "success");
        await loadAdminGuidelines();
      } catch (err) {
        showToast(err.message || "Failed to delete guideline.", "danger");
      }
    }
  });

  // Initial console load
  switchTab(currentTab, false);
});
