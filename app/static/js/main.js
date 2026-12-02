/**
 * Global navigation, Light/Dark theme persistence, and logout behavior.
 */

document.addEventListener("DOMContentLoaded", () => {
  const themeBtn = document.getElementById("themeToggleBtn");
  const themeIcon = document.getElementById("themeToggleIcon");

  function syncThemeIcon(theme) {
    if (!themeIcon) return;
    if (theme === "dark") {
      themeIcon.className = "bi bi-sun-fill text-warning";
    } else {
      themeIcon.className = "bi bi-moon-stars-fill";
    }
  }

  const initialTheme = document.documentElement.getAttribute("data-theme") || "light";
  syncThemeIcon(initialTheme);

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") || "light";
      const next = current === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("aegis-theme", next);
      syncThemeIcon(next);
      window.dispatchEvent(new CustomEvent("aegis:theme-changed", { detail: { theme: next } }));
    });
  }

  const logoutButtons = document.querySelectorAll("[data-action='logout']");
  logoutButtons.forEach((btn) => {
    btn.addEventListener("click", async (event) => {
      event.preventDefault();
      const redirectTo = btn.dataset.redirect || "/";
      try {
        await window.AegisUI.apiFetch("/api/auth/logout", { method: "POST" });
        window.location.href = redirectTo;
      } catch (err) {
        window.AegisUI.showToast(err.message || "Logout failed.", "danger");
      }
    });
  });
});
