/**
 * Emergency Contacts Directory - Fetch and display verified/demo emergency numbers.
 */

document.addEventListener("DOMContentLoaded", async () => {
  const { apiFetch, escapeHtml, showToast } = window.AegisUI;

  const loadingEl = document.getElementById("contactsLoading");
  const primaryGrid = document.getElementById("primaryContactsGrid");
  const secondarySection = document.getElementById("secondaryContactsSection");
  const secondaryGrid = document.getElementById("secondaryContactsGrid");

  try {
    const data = await apiFetch("/api/contacts");
    const contacts = data.contacts || [];
    const primary = contacts.filter((c) => c.is_primary);
    const secondary = contacts.filter((c) => !c.is_primary);

    primaryGrid.innerHTML = primary
      .map(
        (c) => `
        <div class="col-sm-6 col-lg-3">
          <div class="card-modern card-hover contact-card-primary p-4 h-100 d-flex flex-column">
            <span class="badge bg-danger bg-opacity-10 text-danger align-self-start mb-2">
              ${escapeHtml(c.category)}
            </span>
            <div class="emergency-number-pill mb-1">${escapeHtml(c.phone_number)}</div>
            <h2 class="h6 fw-bold mb-2">${escapeHtml(c.name)}</h2>
            <p class="small text-secondary mb-3 flex-grow-1">${escapeHtml(c.description)}</p>
            <div class="small text-muted border-top pt-2">
              <i class="bi bi-geo-alt me-1"></i>${escapeHtml(c.region)}
            </div>
          </div>
        </div>
      `
      )
      .join("");

    primaryGrid.classList.remove("d-none");

    if (secondary.length > 0) {
      secondaryGrid.innerHTML = secondary
        .map(
          (c) => `
          <div class="col-md-6">
            <div class="card-modern p-4 h-100">
              <div class="d-flex justify-content-between align-items-start gap-3">
                <div>
                  <span class="badge bg-info bg-opacity-10 text-info mb-2">${escapeHtml(c.category)}</span>
                  <h3 class="h5 fw-bold mb-1">${escapeHtml(c.name)}</h3>
                  <p class="small text-secondary mb-2">${escapeHtml(c.description)}</p>
                  <div class="small text-muted"><i class="bi bi-info-circle me-1"></i>${escapeHtml(c.region)}</div>
                </div>
                <div class="text-end">
                  <span class="badge bg-dark fs-5 px-3 py-2">${escapeHtml(c.phone_number)}</span>
                </div>
              </div>
            </div>
          </div>
        `
        )
        .join("");
      secondarySection.classList.remove("d-none");
    }
  } catch (err) {
    showToast(err.message || "Failed to load emergency contacts.", "danger");
  } finally {
    loadingEl.classList.add("d-none");
  }
});
