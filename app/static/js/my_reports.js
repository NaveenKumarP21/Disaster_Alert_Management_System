/**
 * Dedicated My Reports Page - Filter by status and inspect full report details.
 */

document.addEventListener("DOMContentLoaded", () => {
  const {
    apiFetch,
    escapeHtml,
    formatDateTime,
    statusBadge,
    disasterIcon,
    showToast,
  } = window.AegisUI;

  const filterButtons = document.querySelectorAll("[data-my-report-filter]");
  const refreshBtn = document.getElementById("refreshReportsBtn");
  const loadingEl = document.getElementById("reportsLoading");
  const tableCard = document.getElementById("myReportsTableCard");
  const tbody = document.getElementById("myReportsTbody");
  const emptyEl = document.getElementById("reportsEmpty");
  const countEl = document.getElementById("myReportsCount");
  const detailTitleEl = document.getElementById("myReportDetailTitle");
  const detailBodyEl = document.getElementById("myReportDetailBody");
  const detailModal = bootstrap.Modal.getOrCreateInstance(
    document.getElementById("myReportDetailModal")
  );

  let activeFilter = "all";
  let cachedReports = [];

  function syncFilterButtons() {
    filterButtons.forEach((btn) => {
      const matched = btn.dataset.myReportFilter === activeFilter;
      btn.classList.toggle("btn-navy", matched);
      btn.classList.toggle("active", matched);
      btn.classList.toggle("btn-outline-secondary", !matched);
    });
  }

  async function loadReports() {
    loadingEl.classList.remove("d-none");
    tableCard.classList.add("d-none");
    emptyEl.classList.add("d-none");

    const params = new URLSearchParams();
    if (activeFilter !== "all") params.set("status", activeFilter);

    try {
      const data = await apiFetch(`/api/reports/my?${params.toString()}`);
      cachedReports = data.reports || [];
      countEl.textContent = `${cachedReports.length} report${cachedReports.length === 1 ? "" : "s"}`;

      if (cachedReports.length === 0) {
        tbody.innerHTML = "";
        emptyEl.classList.remove("d-none");
        return;
      }

      tbody.innerHTML = cachedReports
        .map((r) => {
          const icon = disasterIcon(r.disaster_type);
          const remarksText = r.admin_remarks
            ? escapeHtml(
                r.admin_remarks.length > 60
                  ? `${r.admin_remarks.slice(0, 60)}...`
                  : r.admin_remarks
              )
            : '<span class="text-muted">No remarks yet</span>';

          return `
            <tr>
              <td><span class="font-mono fw-bold">#${r.id}</span></td>
              <td>
                <span class="badge bg-light text-dark border">
                  <i class="bi ${icon} me-1"></i>${escapeHtml(r.disaster_type)}
                </span>
              </td>
              <td class="small">${escapeHtml(r.location)}</td>
              <td class="small text-secondary">${formatDateTime(r.created_at)}</td>
              <td>${statusBadge(r.status)}</td>
              <td class="small">${remarksText}</td>
              <td class="text-end">
                <button type="button" class="btn btn-sm btn-outline-primary fw-semibold" data-view-report="${r.id}">
                  <i class="bi bi-eye me-1"></i>View Details
                </button>
              </td>
            </tr>
          `;
        })
        .join("");

      tableCard.classList.remove("d-none");
    } catch (err) {
      showToast(err.message || "Failed to load your reports.", "danger");
    } finally {
      loadingEl.classList.add("d-none");
    }
  }

  async function openReportDetail(reportId) {
    try {
      const data = await apiFetch(`/api/reports/${reportId}`);
      const r = data.report;
      detailTitleEl.textContent = `Report #${r.id} — ${r.disaster_type}`;

      const imageHtml = r.image_url
        ? `<div class="mb-3">
             <div class="small fw-bold text-secondary mb-1">Uploaded Photo Evidence</div>
             <img src="${escapeHtml(r.image_url)}" alt="Incident Photo" class="img-fluid rounded border" style="max-height: 280px;">
           </div>`
        : "";

      const remarksHtml = r.admin_remarks
        ? `<div class="p-3 rounded bg-light border mb-3">
             <div class="small fw-bold text-secondary mb-1">Administrator Remarks</div>
             <div>${escapeHtml(r.admin_remarks)}</div>
           </div>`
        : `<div class="p-3 rounded bg-light border mb-3 small text-muted">No administrator remarks have been added yet.</div>`;

      const alertHtml = r.converted_alert_id
        ? `<a href="/alerts/${r.converted_alert_id}" class="btn btn-sm btn-teal fw-semibold">
             <i class="bi bi-broadcast me-1"></i>View Published Alert #${r.converted_alert_id}
           </a>`
        : "";

      detailBodyEl.innerHTML = `
        <div class="d-flex justify-content-between align-items-center mb-3">
          <span class="badge bg-dark">${escapeHtml(r.disaster_type)}</span>
          ${statusBadge(r.status)}
        </div>
        <div class="row g-2 small mb-3">
          <div class="col-md-6"><strong>Report ID:</strong> <span class="font-mono">#${r.id}</span></div>
          <div class="col-md-6"><strong>Submitted:</strong> ${formatDateTime(r.created_at)}</div>
          <div class="col-md-6"><strong>Observed At:</strong> ${formatDateTime(r.reported_at)}</div>
          <div class="col-md-6"><strong>Location:</strong> ${escapeHtml(r.location)}</div>
        </div>
        <div class="p-3 rounded bg-light border mb-3">
          <div class="small fw-bold text-secondary mb-1">Incident Description</div>
          <div style="white-space: pre-line;">${escapeHtml(r.description)}</div>
        </div>
        ${imageHtml}
        ${remarksHtml}
        ${alertHtml}
      `;
      detailModal.show();
    } catch (err) {
      showToast(err.message || "Unable to load report details.", "danger");
    }
  }

  filterButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeFilter = btn.dataset.myReportFilter;
      syncFilterButtons();
      loadReports();
    });
  });

  tbody.addEventListener("click", (event) => {
    const viewBtn = event.target.closest("[data-view-report]");
    if (viewBtn) {
      openReportDetail(Number(viewBtn.dataset.viewReport));
    }
  });

  refreshBtn.addEventListener("click", loadReports);
  loadReports();
});
