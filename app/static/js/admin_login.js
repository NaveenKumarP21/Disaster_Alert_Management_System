/**
 * Dedicated Administrator Login Page Controller.
 */

document.addEventListener("DOMContentLoaded", () => {
  const { apiFetch, setButtonLoading } = window.AegisUI;

  const form = document.getElementById("adminLoginForm");
  const identifierInput = document.getElementById("adminIdentifier");
  const passwordInput = document.getElementById("adminPassword");
  const toggleBtn = document.getElementById("toggleAdminPasswordBtn");
  const toggleIcon = document.getElementById("toggleAdminPasswordIcon");
  const errorEl = document.getElementById("adminLoginError");
  const submitBtn = document.getElementById("adminLoginSubmitBtn");

  toggleBtn.addEventListener("click", () => {
    const isPassword = passwordInput.type === "password";
    passwordInput.type = isPassword ? "text" : "password";
    toggleIcon.className = isPassword ? "bi bi-eye-slash" : "bi bi-eye";
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    errorEl.classList.add("d-none");

    const identifier = identifierInput.value.trim();
    const password = passwordInput.value;

    if (!identifier || !password) {
      errorEl.textContent = "Please enter both administrator email/username and password.";
      errorEl.classList.remove("d-none");
      return;
    }

    setButtonLoading(submitBtn, true, "Verifying credentials...");
    try {
      await apiFetch("/api/auth/admin-login", {
        method: "POST",
        body: { identifier, password },
      });
      const nextUrl = new URLSearchParams(window.location.search).get("next");
      if (nextUrl && nextUrl.startsWith("/admin") && !nextUrl.startsWith("/admin/login")) {
        window.location.href = nextUrl;
      } else {
        window.location.href = "/admin/dashboard";
      }
    } catch (err) {
      errorEl.textContent = err.message || "Invalid administrator credentials.";
      errorEl.classList.remove("d-none");
      setButtonLoading(submitBtn, false);
    }
  });
});
