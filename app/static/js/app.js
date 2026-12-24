/** Pramaan Main Application Bootstrap — Signed-in User, Global Search, Audit Pack & Router. */
import { apiGet } from "./core/api.js";
import { navigate } from "./core/router.js";
import { state } from "./core/state.js";
import { initAccountMenu } from "./components/account_menu.js";
import { initGlobalSearch } from "./components/search.js";
import { toast } from "./components/toast.js";

async function bootstrap() {
  // Redirects to the sign-in page when nobody is signed in.
  const { user, workspace } = await apiGet("/api/auth/me");
  state.user = user;
  if (state.user.must_change_password) {
    window.location.replace("/login.html");
    return;
  }
  initAccountMenu();
  document.getElementById("sample-badge")?.classList.toggle("hidden", !workspace.sample_data);
  document.getElementById("readonly-banner")?.classList.toggle("hidden", !state.user.readonly_management);
  document.getElementById("app-shell").classList.remove("hidden");

  document.getElementById("btn-export-pack")?.addEventListener("click", () => {
    window.location.href = "/api/assurance/audit-pack?format=zip&period=2026-Q4";
    toast("Generating & downloading RPT-15 Audit Pack ZIP…", "success");
  });

  initGlobalSearch(navigate);

  // Preload dashboard KPIs for sidebar badges
  try {
    state.dashboardCache = await apiGet("/api/dashboard");
  } catch {
    // Handled inside active view
  }

  document.querySelector(".brand-header")?.addEventListener("click", () => navigate("home"));

  window.addEventListener("hashchange", () => {
    const next = (window.location.hash || "#home").replace("#", "");
    if (next !== state.route) navigate(next);
  });

  const initial = (window.location.hash || "#home").replace("#", "");
  navigate(initial);
}

// Browsers can restore a page from memory after sign-out; reload so the session is checked again.
window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});

bootstrap();
