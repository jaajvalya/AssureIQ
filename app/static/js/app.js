/** Pramaan Main Application Bootstrap — Persona RBAC, Global Search, Audit Pack & Router. */
import { apiGet } from "./core/api.js";
import { navigate } from "./core/router.js";
import { ROLE_META, state } from "./core/state.js";
import { initGlobalSearch } from "./components/search.js";
import { toast } from "./components/toast.js";

function syncPersonaUI() {
  const meta = ROLE_META[state.role] || ROLE_META.compliance;
  const dot = document.getElementById("persona-dot");
  if (dot) dot.style.background = meta.color;
  const banner = document.getElementById("readonly-banner");
  if (banner) banner.classList.toggle("hidden", !meta.readonly);
}

async function bootstrap() {
  const personaSelect = document.getElementById("persona-select");
  if (personaSelect) {
    personaSelect.value = state.role;
    personaSelect.addEventListener("change", () => {
      state.role = personaSelect.value;
      syncPersonaUI();
      toast(`Switched active persona to ${ROLE_META[state.role].label}`, "info");
      navigate(state.route);
    });
  }

  document.getElementById("btn-export-pack")?.addEventListener("click", () => {
    window.location.href = "/api/assurance/audit-pack?format=zip&period=2026-Q4";
    toast("Generating & downloading RPT-15 Audit Pack ZIP…", "success");
  });

  syncPersonaUI();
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

bootstrap();
