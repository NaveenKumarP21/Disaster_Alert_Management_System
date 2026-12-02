/**
 * User Profile settings update handler.
 */

document.addEventListener("DOMContentLoaded", () => {
  const { apiFetch, setButtonLoading, showToast } = window.AegisUI;

  const form = document.getElementById("profileForm");
  const feedbackEl = document.getElementById("profileFeedback");
  const submitBtn = document.getElementById("saveProfileBtn");

  function setFeedback(msg, type) {
    feedbackEl.className = `alert alert-${type}`;
    feedbackEl.textContent = msg;
    feedbackEl.classList.remove("d-none");
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    feedbackEl.classList.add("d-none");

    const fullName = document.getElementById("profileFullName").value.trim();
    const phone = document.getElementById("profilePhone").value.trim();
    const currentPassword = document.getElementById("profileCurrentPassword").value;
    const newPassword = document.getElementById("profileNewPassword").value;
    const confirmPassword = document.getElementById("profileConfirmPassword").value;

    if (!fullName) {
      setFeedback("Full name is required.", "danger");
      return;
    }

    if (newPassword || confirmPassword || currentPassword) {
      if (!currentPassword) {
        setFeedback("Enter your current password to set a new password.", "danger");
        return;
      }
      if (newPassword.length < 6) {
        setFeedback("New password must be at least 6 characters long.", "danger");
        return;
      }
      if (newPassword !== confirmPassword) {
        setFeedback("New passwords do not match.", "danger");
        return;
      }
    }

    setButtonLoading(submitBtn, true, "Saving...");
    try {
      const res = await apiFetch("/api/auth/profile", {
        method: "PUT",
        body: {
          full_name: fullName,
          phone,
          current_password: currentPassword || null,
          new_password: newPassword || null,
        },
      });
      document.getElementById("profileDisplayName").textContent = res.user.full_name;
      document.getElementById("profileCurrentPassword").value = "";
      document.getElementById("profileNewPassword").value = "";
      document.getElementById("profileConfirmPassword").value = "";
      setFeedback(res.message || "Profile updated successfully.", "success");
      showToast("Profile saved.", "success");
    } catch (err) {
      setFeedback(err.message || "Failed to update profile.", "danger");
    } finally {
      setButtonLoading(submitBtn, false);
    }
  });
});
