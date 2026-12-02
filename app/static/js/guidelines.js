/**
 * Safety Guidelines Page - Interactive disaster tabs with numbered Before/During/After protocols.
 */

document.addEventListener("DOMContentLoaded", async () => {
  const { apiFetch, escapeHtml, disasterIcon, showToast } = window.AegisUI;

  const loadingEl = document.getElementById("guidelinesLoading");
  const wrapperEl = document.getElementById("guidelinesWrapper");
  const tabsEl = document.getElementById("guidelineTabs");
  const contentEl = document.getElementById("guidelineTabContent");

  function renderChecklist(steps, badgeClass) {
    return steps
      .map(
        (step, idx) => `
        <li class="d-flex align-items-start gap-2 mb-3">
          <span class="step-index-badge ${badgeClass} mt-1">${idx + 1}</span>
          <span>${escapeHtml(step)}</span>
        </li>
      `
      )
      .join("");
  }

  try {
    const data = await apiFetch("/api/guidelines");
    const guidelines = data.guidelines || [];

    tabsEl.innerHTML = guidelines
      .map((g, idx) => {
        const activeCls = idx === 0 ? "active" : "";
        const icon = disasterIcon(g.disaster_type);
        return `
          <li class="nav-item" role="presentation">
            <button class="nav-link fw-semibold ${activeCls}" id="tab-${g.id}"
                    data-bs-toggle="pill" data-bs-target="#pane-${g.id}" type="button" role="tab">
              <i class="bi ${icon} me-1"></i>${escapeHtml(g.disaster_type)}
            </button>
          </li>
        `;
      })
      .join("");

    contentEl.innerHTML = guidelines
      .map((g, idx) => {
        const showCls = idx === 0 ? "show active" : "";
        return `
          <div class="tab-pane fade ${showCls}" id="pane-${g.id}" role="tabpanel">
            <div class="card-modern p-4 mb-4">
              <h2 class="h4 fw-bold mb-1">${escapeHtml(g.title)}</h2>
              <p class="text-secondary mb-0">${escapeHtml(g.summary)}</p>
            </div>
            <div class="row g-4">
              <div class="col-lg-4">
                <div class="card-modern phase-before p-4 h-100">
                  <div class="d-flex align-items-center gap-2 mb-3">
                    <span class="badge bg-info text-dark">Phase 1</span>
                    <h3 class="h5 fw-bold mb-0">Before</h3>
                  </div>
                  <ul class="list-unstyled small text-secondary mb-0">
                    ${renderChecklist(g.before_steps || [], "bg-info bg-opacity-25 text-dark")}
                  </ul>
                </div>
              </div>
              <div class="col-lg-4">
                <div class="card-modern phase-during p-4 h-100">
                  <div class="d-flex align-items-center gap-2 mb-3">
                    <span class="badge bg-danger">Phase 2</span>
                    <h3 class="h5 fw-bold mb-0">During</h3>
                  </div>
                  <ul class="list-unstyled small text-secondary mb-0">
                    ${renderChecklist(g.during_steps || [], "bg-danger bg-opacity-25 text-danger")}
                  </ul>
                </div>
              </div>
              <div class="col-lg-4">
                <div class="card-modern phase-after p-4 h-100">
                  <div class="d-flex align-items-center gap-2 mb-3">
                    <span class="badge bg-success">Phase 3</span>
                    <h3 class="h5 fw-bold mb-0">After</h3>
                  </div>
                  <ul class="list-unstyled small text-secondary mb-0">
                    ${renderChecklist(g.after_steps || [], "bg-success bg-opacity-25 text-success")}
                  </ul>
                </div>
              </div>
            </div>
          </div>
        `;
      })
      .join("");

    wrapperEl.classList.remove("d-none");
  } catch (err) {
    showToast(err.message || "Failed to load safety guidelines.", "danger");
  } finally {
    loadingEl.classList.add("d-none");
  }
});
