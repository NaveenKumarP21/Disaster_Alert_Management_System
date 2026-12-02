/**
 * Disaster Reporting Page - Submit report with optional image and track status.
 */

document.addEventListener("DOMContentLoaded", () => {
  const {
    apiFetch,
    escapeHtml,
    formatDateTime,
    statusBadge,
    disasterIcon,
    toDatetimeLocalValue,
    setButtonLoading,
    showToast,
  } = window.AegisUI;

  const form = document.getElementById("disasterReportForm");
  const feedbackEl = document.getElementById("reportFormFeedback");
  const submitBtn = document.getElementById("submitReportBtn");
  const dateTimeInput = document.getElementById("reportDateTime");
  const refreshBtn = document.getElementById("refreshMyReportsBtn");

  const loadingEl = document.getElementById("myReportsLoading");
  const listEl = document.getElementById("myReportsList");
  const emptyEl = document.getElementById("myReportsEmpty");

  if (dateTimeInput && !dateTimeInput.value) {
    dateTimeInput.value = toDatetimeLocalValue();
  }

  function setFormFeedback(message, type) {
    feedbackEl.className = `alert alert-${type}`;
    feedbackEl.textContent = message;
    feedbackEl.classList.remove("d-none");
  }

  async function loadMyReports() {
    loadingEl.classList.remove("d-none");
    listEl.classList.add("d-none");
    emptyEl.classList.add("d-none");

    try {
      const data = await apiFetch("/api/reports/my");
      const reports = data.reports || [];

      if (reports.length === 0) {
        listEl.innerHTML = "";
        emptyEl.classList.remove("d-none");
        return;
      }

      listEl.innerHTML = reports
        .map((r) => {
          const icon = disasterIcon(r.disaster_type);
          const imageHtml = r.image_url
            ? `<a href="${escapeHtml(r.image_url)}" target="_blank" rel="noopener">
                 <img src="${escapeHtml(r.image_url)}" alt="Incident Photo" class="report-thumb">
               </a>`
            : "";

          const remarksHtml = r.admin_remarks
            ? `<div class="mt-2 p-2 rounded bg-light border small">
                 <strong>Admin Remarks:</strong> ${escapeHtml(r.admin_remarks)}
               </div>`
            : "";

          const convertedHtml = r.converted_alert_id
            ? `<a href="/alerts/${r.converted_alert_id}" class="btn btn-sm btn-outline-primary mt-2">
                 <i class="bi bi-broadcast me-1"></i>View Published Alert #${r.converted_alert_id}
               </a>`
            : "";

          return `
            <div class="p-3 rounded border bg-white">
              <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
                <div>
                  <span class="font-mono small fw-bold text-primary me-2">REPORT #${r.id}</span>
                  <span class="fw-bold text-dark">
                    <i class="bi ${icon} text-primary me-1"></i>${escapeHtml(r.disaster_type)}
                  </span>
                  <div class="small text-secondary">
                    <i class="bi bi-geo-alt me-1"></i>${escapeHtml(r.location)}
                  </div>
                </div>
                ${statusBadge(r.status)}
              </div>
              <div class="d-flex gap-3 align-items-start">
                ${imageHtml}
                <p class="small text-secondary mb-1 flex-grow-1">${escapeHtml(r.description)}</p>
              </div>
              <div class="small text-muted mt-1">
                <i class="bi bi-clock me-1"></i>Observed: ${formatDateTime(r.reported_at)}
              </div>
              ${remarksHtml}
              ${convertedHtml}
            </div>
          `;
        })
        .join("");

      listEl.classList.remove("d-none");
    } catch (err) {
      showToast(err.message || "Unable to fetch your submitted reports.", "danger");
    } finally {
      loadingEl.classList.add("d-none");
    }
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    feedbackEl.classList.add("d-none");

    const disasterType = document.getElementById("reportDisasterType").value.trim();
    const location = document.getElementById("reportLocation").value.trim();
    const reportedAt = dateTimeInput.value.trim();
    const description = document.getElementById("reportDescription").value.trim();
    const imageInput = document.getElementById("reportImage");

    if (!disasterType || !location || !reportedAt || !description) {
      setFormFeedback("Please fill in all required fields before submitting.", "danger");
      return;
    }

    const formData = new FormData();
    formData.append("disaster_type", disasterType);
    formData.append("location", location);
    formData.append("reported_at", reportedAt);
    formData.append("description", description);
    if (imageInput.files && imageInput.files[0]) {
      formData.append("image", imageInput.files[0]);
    }

    setButtonLoading(submitBtn, true, "Submitting...");
    try {
      const result = await apiFetch("/api/reports", {
        method: "POST",
        body: formData,
      });
      setFormFeedback(result.message || "Disaster report submitted successfully.", "success");
      showToast("Report submitted and saved to database.", "success");
      form.reset();
      dateTimeInput.value = toDatetimeLocalValue();
      await loadMyReports();
    } catch (err) {
      setFormFeedback(err.message || "Failed to submit report.", "danger");
    } finally {
      setButtonLoading(submitBtn, false);
    }
  });

  refreshBtn.addEventListener("click", loadMyReports);
  loadMyReports();
});
