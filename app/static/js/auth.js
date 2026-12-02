/**
 * Authentication pages - User Login and Registration form handling.
 */

document.addEventListener("DOMContentLoaded", () => {
  const { apiFetch, setButtonLoading } = window.AegisUI;

  // Optional password visibility toggles on login/register pages
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const input = document.getElementById(btn.dataset.togglePassword);
      if (!input) return;
      const isPassword = input.type === "password";
      input.type = isPassword ? "text" : "password";
      const icon = btn.querySelector("i");
      if (icon) {
        icon.className = isPassword ? "bi bi-eye-slash" : "bi bi-eye";
      }
    });
  });

  const loginForm = document.getElementById("loginForm");
  if (loginForm) {
    const errorEl = document.getElementById("loginError");
    const submitBtn = document.getElementById("loginSubmitBtn");

    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      errorEl.classList.add("d-none");

      const email = document.getElementById("loginEmail").value.trim();
      const password = document.getElementById("loginPassword").value;

      if (!email || !password) {
        errorEl.textContent = "Please enter both email and password.";
        errorEl.classList.remove("d-none");
        return;
      }

      setButtonLoading(submitBtn, true, "Signing in...");
      try {
        const res = await apiFetch("/api/auth/login", {
          method: "POST",
          body: { email, password },
        });
        const nextUrl = new URLSearchParams(window.location.search).get("next");
        if (nextUrl && nextUrl.startsWith("/")) {
          window.location.href = nextUrl;
        } else {
          window.location.href =
            res.user.role === "admin" ? "/admin/dashboard" : "/dashboard";
        }
      } catch (err) {
        errorEl.textContent = err.message || "Login failed.";
        errorEl.classList.remove("d-none");
        setButtonLoading(submitBtn, false);
      }
    });
  }

  const registerForm = document.getElementById("registerForm");
  if (registerForm) {
    const errorEl = document.getElementById("registerError");
    const submitBtn = document.getElementById("registerSubmitBtn");

    registerForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      errorEl.classList.add("d-none");

      const fullName = document.getElementById("regFullName").value.trim();
      const email = document.getElementById("regEmail").value.trim();
      const phone = document.getElementById("regPhone").value.trim();
      const password = document.getElementById("regPassword").value;
      const confirmPassword = document.getElementById("regConfirmPassword").value;

      if (!fullName || !email || !password || !confirmPassword) {
        errorEl.textContent = "Please complete all required fields.";
        errorEl.classList.remove("d-none");
        return;
      }
      if (password.length < 6) {
        errorEl.textContent = "Password must be at least 6 characters long.";
        errorEl.classList.remove("d-none");
        return;
      }
      if (password !== confirmPassword) {
        errorEl.textContent = "Passwords do not match.";
        errorEl.classList.remove("d-none");
        return;
      }

      setButtonLoading(submitBtn, true, "Creating account...");
      try {
        await apiFetch("/api/auth/register", {
          method: "POST",
          body: {
            full_name: fullName,
            email,
            phone,
            password,
            confirm_password: confirmPassword,
          },
        });
        window.location.href = "/dashboard";
      } catch (err) {
        errorEl.textContent = err.message || "Registration failed.";
        errorEl.classList.remove("d-none");
        setButtonLoading(submitBtn, false);
      }
    });
  }
});
