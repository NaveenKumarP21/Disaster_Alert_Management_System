/**
 * Disaster Alert Dashboard - Live search, severity chips, filters, sorting, and card rendering.
 */

document.addEventListener("DOMContentLoaded", () => {
  const {
    apiFetch,
    escapeHtml,
    formatDateTime,
    severityBadge,
    severityAccentClass,
    statusBadge,
    disasterIcon,
    showToast,
  } = window.AegisUI;

  const searchInput = document.getElementById("searchInput");
  const typeFilter = document.getElementById("typeFilter");
  const severityFilter = document.getElementById("severityFilter");
  const statusFilter = document.getElementById("statusFilter");
  const sortSelect = document.getElementById("sortSelect");
  const resetBtn = document.getElementById("resetFiltersBtn");
  const emptyResetBtn = document.getElementById("emptyResetBtn");
  const chipButtons = document.querySelectorAll("[data-chip-severity]");

  const loadingEl = document.getElementById("alertsLoading");
  const gridEl = document.getElementById("alertsGrid");
  const emptyEl = document.getElementById("alertsEmpty");
  const countEl = document.getElementById("alertsResultCount");

  const urlParams = new URLSearchParams(window.location.search);
  const initialType = urlParams.get("type");
  if (initialType && typeFilter) {
    typeFilter.value = initialType;
  }

  let debounceTimer = null;

  async function refreshSeverityChipCounts() {
    try {
      const allData = await apiFetch("/api/alerts");
      const all = allData.alerts || [];
      const counts = { Critical: 0, High: 0, Moderate: 0, Low: 0 };
      all.forEach((a) => {
        if (counts[a.severity] !== undefined) counts[a.severity] += 1;
      });
      document.getElementById("chipCountCritical").textContent = counts.Critical;
      document.getElementById("chipCountHigh").textContent = counts.High;
      document.getElementById("chipCountModerate").textContent = counts.Moderate;
      document.getElementById("chipCountLow").textContent = counts.Low;
    } catch {
      // Non-blocking summary counts
    }
  }

  function syncChipActiveState() {
    const selected = severityFilter.value;
    chipButtons.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.chipSeverity === selected);
    });
  }

  async function loadAlerts() {
    loadingEl.classList.remove("d-none");
    gridEl.classList.add("d-none");
    emptyEl.classList.add("d-none");
    syncChipActiveState();

    const params = new URLSearchParams();
    if (searchInput.value.trim()) params.set("search", searchInput.value.trim());
    if (typeFilter.value !== "all") params.set("type", typeFilter.value);
    if (severityFilter.value !== "all") params.set("severity", severityFilter.value);
    if (statusFilter.value !== "all") params.set("status", statusFilter.value);
    params.set("sort", sortSelect.value);

    try {
      const data = await apiFetch(`/api/alerts?${params.toString()}`);
      renderAlerts(data.alerts || []);
    } catch (err) {
      showToast(err.message || "Failed to load disaster alerts.", "danger");
      countEl.textContent = "Error loading alerts";
      emptyEl.classList.remove("d-none");
    } finally {
      loadingEl.classList.add("d-none");
    }
  }

  function renderAlerts(alerts) {
    countEl.textContent = `Showing ${alerts.length} disaster alert${alerts.length === 1 ? "" : "s"}`;

    if (alerts.length === 0) {
      gridEl.innerHTML = "";
      emptyEl.classList.remove("d-none");
      return;
    }

    gridEl.innerHTML = alerts
      .map((alert) => {
        const iconClass = disasterIcon(alert.disaster_type);
        const accentClass = severityAccentClass(alert.severity);
        const shortDesc =
          alert.description.length > 170
            ? `${alert.description.slice(0, 170)}...`
            : alert.description;
        const shortSafety =
          alert.safety_instructions.length > 130
            ? `${alert.safety_instructions.slice(0, 130)}...`
            : alert.safety_instructions;

        return `
          <div class="col-md-6">
            <article class="card-modern card-hover h-100 p-4 ${accentClass} d-flex flex-column">
              <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                <div class="d-flex align-items-center gap-2">
                  ${severityBadge(alert.severity)}
                  <span class="badge bg-light text-dark border">
                    <i class="bi ${iconClass} me-1"></i>${escapeHtml(alert.disaster_type)}
                  </span>
                </div>
                ${statusBadge(alert.status)}
              </div>

              <h2 class="h5 fw-bold mb-2">
                <a href="/alerts/${alert.id}" class="text-decoration-none text-dark">
                  ${escapeHtml(alert.title)}
                </a>
              </h2>

              <div class="d-flex flex-wrap gap-3 small text-secondary mb-3">
                <span><i class="bi bi-geo-alt-fill text-danger me-1"></i>${escapeHtml(alert.location)}</span>
                <span><i class="bi bi-clock me-1"></i>${formatDateTime(alert.occurred_at)}</span>
              </div>

              <p class="text-secondary small mb-3">${escapeHtml(shortDesc)}</p>

              <div class="p-3 rounded bg-light border small mb-3 mt-auto">
                <div class="fw-semibold text-success mb-1">
                  <i class="bi bi-shield-check me-1"></i>Recommended Safety Action
                </div>
                <div class="text-dark">${escapeHtml(shortSafety)}</div>
              </div>

              <div class="d-flex justify-content-between align-items-center pt-1">
                <span class="small font-mono text-muted">ALERT #${alert.id}</span>
                <a href="/alerts/${alert.id}" class="btn btn-sm btn-navy fw-semibold">
                  View Full Details <i class="bi bi-arrow-right ms-1"></i>
                </a>
              </div>
            </article>
          </div>
        `;
      })
      .join("");

    gridEl.classList.remove("d-none");
  }

  function resetFilters() {
    searchInput.value = "";
    typeFilter.value = "all";
    severityFilter.value = "all";
    statusFilter.value = "all";
    sortSelect.value = "latest";
    loadAlerts();
  }

  chipButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.chipSeverity;
      severityFilter.value = severityFilter.value === target ? "all" : target;
      loadAlerts();
    });
  });

  searchInput.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(loadAlerts, 250);
  });

  [typeFilter, severityFilter, statusFilter, sortSelect].forEach((el) => {
    el.addEventListener("change", loadAlerts);
  });

  resetBtn.addEventListener("click", resetFilters);
  if (emptyResetBtn) emptyResetBtn.addEventListener("click", resetFilters);

  refreshSeverityChipCounts();
  loadAlerts();
});
