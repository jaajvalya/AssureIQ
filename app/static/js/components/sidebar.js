/** Sidebar navigation component with live KPI badges. */
import { esc } from "../core/formatters.js";
import { state } from "../core/state.js";
import { ICONS } from "./icons.js";

export const NAV_GROUPS = [
  {
    label: "Overview",
    items: [
      { id: "home", label: "Home", icon: "home", badgeKey: null },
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
  {
    label: "Administration",
    items: [
      { id: "configuration", label: "Compliance Config", icon: "sliders", badgeKey: "framework" },
      { id: "admin", label: "Admin (IAM)", icon: "users", badgeKey: null },
    ],
  },
];

export function renderSidebar(onNavigate) {
  const nav = document.getElementById("sidebar-nav");
  if (!nav) return;
  const k = state.dashboardCache?.kpis;
  const badgeVal = (key) => {
    if (!k || !key) return "";
    if (key === "areas") return `<span class="nav-badge">10</span>`;
    if (key === "framework") return `<span class="nav-badge">12</span>`;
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
    btn.addEventListener("click", () => onNavigate(btn.dataset.route));
  });
}
