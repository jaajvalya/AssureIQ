/** AssureIQ Main Application Controller — Router, Sidebar, Global Search & Persona RBAC. */
import { apiGet } from "./api.js";
import { ICONS } from "./icons.js";
import { esc, ROLE_META, state, toast } from "./state.js";

import { renderExecutive } from "./views/executive.js";
import { renderEdpAreas } from "./views/edp_areas.js";
import { renderObligations } from "./views/obligations.js";
import { renderControls } from "./views/controls.js";
import { renderPolicies } from "./views/policies.js";
import { renderMonitoring } from "./views/monitoring.js";
import { renderEvidence } from "./views/evidence.js";
import { renderExceptions } from "./views/exceptions.js";
import { renderIssues } from "./views/issues.js";
import { renderRisks } from "./views/risks.js";
import { renderAssurance } from "./views/assurance.js";
import { renderGovernance } from "./views/governance.js";

const NAV_GROUPS = [
  {
    label: "Overview",
    items: [
      { id: "executive", label: "Executive Posture", icon: "dashboard", badgeKey: null },
      { id: "edp-areas", label: "EDP Areas (A01–A10)", icon: "layers", badgeKey: "areas" },
    ],
  },
  {
    label: "Core Compliance (M01–M06)",
    items: [
      { id: "obligations", label: "Obligations Register", icon: "book", badgeKey: "obligations" },
      { id: "controls", label: "Controls & Mapping", icon: "shield", badgeKey: "controls" },
      { id: "policies", label: "Policy-as-Code & Gates", icon: "code", badgeKey: null },
      { id: "monitoring", label: "Monitoring & Measures", icon: "activity", badgeKey: null },
    ],
  },
  {
    label: "Assurance & Operations (M07–M15)",
    items: [
      { id: "evidence", label: "Evidence Repository", icon: "archive", badgeKey: "stale_evidence" },
      { id: "exceptions", label: "Exceptions & Waivers", icon: "key", badgeKey: "pending_waivers" },
      { id: "issues", label: "Issues & Remediation", icon: "alert", badgeKey: "open_issues" },
      { id: "risks", label: "Risks, KRIs & Clocks", icon: "clock", badgeKey: "breaches" },
      { id: "assurance", label: "Assurance & Maturity", icon: "award", badgeKey: null },
      { id: "governance", label: "Governance & UAT", icon: "lock", badgeKey: null },
    ],
  },
];

const VIEW_MAP = {
  executive: renderExecutive,
  "edp-areas": renderEdpAreas,
  obligations: renderObligations,
  controls: renderControls,
  policies: renderPolicies,
  monitoring: renderMonitoring,
  evidence: renderEvidence,
  exceptions: renderExceptions,
  issues: renderIssues,
  risks: renderRisks,
  assurance: renderAssurance,
  governance: renderGovernance,
};

function renderSidebar() {
  const nav = document.getElementById("sidebar-nav");
  if (!nav) return;
  const k = state.dashboardCache?.kpis;
  const badgeVal = (key) => {
    if (!k || !key) return "";
    if (key === "areas") return `<span class="nav-badge">10</span>`;
    if (key === "obligations") return `<span class="nav-badge">${k.total_obligations}</span>`;
    if (key === "controls") return `<span class="nav-badge">${k.total_controls}</span>`;
    if (key === "stale_evidence" && k.stale_evidence > 0) return `<span class="nav-badge alert">${k.stale_evidence}</span>`;
    if (key === "pending_waivers" && k.pending_waivers > 0) return `<span class="nav-badge">${k.pending_waivers}</span>`;
    if (key === "open_issues" && k.open_issues > 0) return `<span class="nav-badge alert">${k.open_issues}</span>`;
    if (key === "breaches" && k.active_breach_clocks > 0) return `<span class="nav-badge alert">72h</span>`;
    return "";
  };

  nav.innerHTML = NAV_GROUPS.map(
    (g) => `
      <div class="nav-group">
        <div class="nav-group-label">${esc(g.label)}</div>
        ${g.items
          .map(
            (it) => `
          <button class="nav-item ${state.route === it.id ? "active" : ""}" data-route="${it.id}">
            ${ICONS[it.icon] || ""}
            <span>${esc(it.label)}</span>
            ${badgeVal(it.badgeKey)}
          </button>
        `
          )
          .join("")}
      </div>
    `
  ).join("");

  nav.querySelectorAll("[data-route]").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.route));
  });
}

function syncPersonaUI() {
  const meta = ROLE_META[state.role] || ROLE_META.compliance;
  const dot = document.getElementById("persona-dot");
  if (dot) dot.style.background = meta.color;
  const banner = document.getElementById("readonly-banner");
  if (banner) banner.classList.toggle("hidden", !meta.readonly);
}

export async function navigate(routeId) {
  const id = VIEW_MAP[routeId] ? routeId : "executive";
  state.route = id;
  if (window.location.hash !== `#${id}`) {
    window.history.replaceState(null, "", `#${id}`);
  }
  renderSidebar();
  const main = document.getElementById("main-content");
  if (!main) return;
  main.innerHTML = `<div style="padding:48px 0;text-align:center;color:#64748B;">Loading workspace…</div>`;
  try {
    await VIEW_MAP[id](main, navigate);
    renderSidebar();
  } catch (err) {
    main.innerHTML = `<div class="card"><div class="card-body text-rose">Failed to load view: ${esc(err.message)}</div></div>`;
  }
}

function initGlobalSearch() {
  const input = document.getElementById("global-search");
  const dd = document.getElementById("search-dropdown");
  if (!input || !dd) return;
  let timer = null;

  input.addEventListener("input", () => {
    clearTimeout(timer);
    const q = input.value.trim();
    if (!q) {
      dd.classList.add("hidden");
      dd.innerHTML = "";
      return;
    }
    timer = setTimeout(async () => {
      const res = await apiGet(`/api/search?q=${encodeURIComponent(q)}`);
      if (!res.results.length) {
        dd.innerHTML = `<div style="padding:12px;font-size:12.5px;color:#64748B;">No matching compliance records for "${esc(q)}"</div>`;
      } else {
        dd.innerHTML = res.results
          .map(
            (r) => `
          <div class="search-result-item" data-goto="${esc(r.route)}">
            <div style="min-width:0;">
              <div style="font-size:13px;font-weight:600;color:#0F172A;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(r.title)}</div>
              <div style="font-size:11.5px;color:#64748B;">${esc(r.id)} · ${esc(r.subtitle)}</div>
            </div>
            <span class="badge badge-blue">${esc(r.type)}</span>
          </div>
        `
          )
          .join("");
        dd.querySelectorAll("[data-goto]").forEach((el) => {
          el.addEventListener("click", () => {
            dd.classList.add("hidden");
            input.value = "";
            navigate(el.dataset.goto);
          });
        });
      }
      dd.classList.remove("hidden");
    }, 160);
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-box")) dd.classList.add("hidden");
  });

  document.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      input.focus();
    }
    if (e.key === "Escape") dd.classList.add("hidden");
  });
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
  initGlobalSearch();

  // Preload dashboard KPIs for sidebar badges
  try {
    state.dashboardCache = await apiGet("/api/dashboard");
  } catch {
    // handled inside view
  }

  window.addEventListener("hashchange", () => {
    const next = (window.location.hash || "#executive").replace("#", "");
    if (next !== state.route) navigate(next);
  });

  const initial = (window.location.hash || "#executive").replace("#", "");
  navigate(initial);
}

bootstrap();
