/** Sidebar navigation component with top-level GRCA menus (Governance, Compliance, Risk, Audit) and live KPI badges. */
import { esc } from "../core/formatters.js";
import { state } from "../core/state.js";
import { starButton } from "./favourites.js";
import { ICONS } from "./icons.js";

const CHEVRON_SVG = `<svg class="nav-group-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>`;

export const NAV_TOP = [
  { id: "home", label: "Home", icon: "home", badgeKey: null },
];

export const NAV_GROUPS = [
  {
    key: "governance",
    label: "Governance",
    icon: "landmark",
    sections: [
      {
        label: "Oversight",
        items: [
          { id: "edp-governance", label: "Governance Controls", icon: "shield", badgeKey: "governance_controls" },
          { id: "gov-councils", label: "Councils & Charters", icon: "landmark", badgeKey: "councils" },
        ],
      },
      {
        label: "Data Ownership",
        items: [
          { id: "gov-domains", label: "Domain Stewardship", icon: "layers", badgeKey: "domains" },
          { id: "edp-areas", label: "EDP Areas (A01–A10)", icon: "layers", badgeKey: "areas" },
        ],
      },
    ],
  },
  {
    key: "compliance",
    label: "Compliance",
    icon: "shield",
    sections: [
      {
        label: "Requirements & Controls",
        items: [
          { id: "obligations", label: "Obligations Register", icon: "book", badgeKey: "obligations" },
          { id: "controls", label: "Controls & Mapping", icon: "shield", badgeKey: "controls" },
        ],
      },
      {
        label: "Enforcement & Monitoring",
        items: [
          { id: "policies", label: "Policy-as-Code & Gates", icon: "code", badgeKey: null },
          { id: "monitoring", label: "Monitoring & Measures", icon: "activity", badgeKey: null },
          { id: "configuration", label: "Compliance Config", icon: "sliders", badgeKey: "framework" },
        ],
      },
    ],
  },
  {
    key: "risk",
    label: "Risk",
    icon: "alert",
    sections: [
      {
        label: "Risk Decisions",
        items: [
          { id: "risks", label: "Risk Register", icon: "activity", badgeKey: "risks" },
          { id: "exceptions", label: "Exceptions & Waivers", icon: "key", badgeKey: "pending_waivers" },
        ],
      },
      {
        label: "Response",
        items: [
          { id: "incidents", label: "Incidents & Breaches", icon: "clock", badgeKey: "breaches" },
          { id: "issues", label: "Issues & Remediation", icon: "alert", badgeKey: "open_issues" },
        ],
      },
    ],
  },
  {
    key: "audit",
    label: "Audit",
    icon: "award",
    sections: [
      {
        label: "Audit Work",
        items: [
          { id: "audit-flow", label: "Process Flow", icon: "activity", badgeKey: null },
          { id: "audit-findings", label: "Audit Findings", icon: "alert", badgeKey: "audit_findings" },
          { id: "audit-heatmap", label: "Heatmap", icon: "dashboard", badgeKey: null },
        ],
      },
      {
        label: "Reports",
        items: [
          { id: "audit-report-executive", label: "Executive Report", icon: "landmark", badgeKey: null },
          { id: "audit-report-technology", label: "Technology Report", icon: "code", badgeKey: null },
        ],
      },
      {
        label: "Evidence & Assurance",
        items: [
          { id: "evidence", label: "Evidence Repository", icon: "archive", badgeKey: "stale_evidence" },
          { id: "assurance", label: "Assurance & Maturity", icon: "award", badgeKey: null },
          { id: "governance", label: "Audit Trail", icon: "lock", badgeKey: null },
        ],
      },
    ],
  },
];

/** Every page in a menu, in the order shown. */
export const pagesIn = (group) => group.sections.flatMap((section) => section.items);

/** Closed branches: a menu by its key, a group inside it by branchKey(). The menus start closed. */
const collapsed = new Set(NAV_GROUPS.map((group) => group.key));
const branchKey = (group, section) => `${group.key}/${section.label}`;
let shownRoute = null;

export const NAV_PLATFORM = [
  { id: "admin", label: "Admin (IAM)", icon: "users", badgeKey: null },
  { id: "connectors", label: "Connectors", icon: "plug", badgeKey: null },
  { id: "logs", label: "Logs", icon: "list", badgeKey: null },
];

export function renderSidebar(onNavigate) {
  const nav = document.getElementById("sidebar-nav");
  if (!nav) return;
  const k = state.dashboardCache?.kpis;
  const badgeVal = (key) => {
    if (!key) return "";
    if (key === "areas") return `<span class="nav-badge">10</span>`;
    if (key === "framework") return `<span class="nav-badge">12</span>`;
    if (!k) return "";
    if (key === "governance_controls") return `<span class="nav-badge">${k.governance_controls ?? 8}</span>`;
    if (key === "councils") return `<span class="nav-badge">${k.councils}</span>`;
    if (key === "domains") return `<span class="nav-badge">${k.domains}</span>`;
    if (key === "obligations") return `<span class="nav-badge">${k.total_obligations}</span>`;
    if (key === "controls") return `<span class="nav-badge">${k.total_controls}</span>`;
    if (key === "risks") return `<span class="nav-badge">${state.dashboardCache.risk_summary.total}</span>`;
    if (key === "stale_evidence" && k.stale_evidence > 0) return `<span class="nav-badge alert">${k.stale_evidence}</span>`;
    if (key === "pending_waivers" && k.pending_waivers > 0) return `<span class="nav-badge">${k.pending_waivers}</span>`;
    if (key === "open_issues" && k.open_issues > 0) return `<span class="nav-badge alert">${k.open_issues}</span>`;
    if (key === "audit_findings" && k.open_audit_findings > 0) return `<span class="nav-badge alert">${k.open_audit_findings}</span>`;
    if (key === "breaches" && k.active_breach_clocks > 0) return `<span class="nav-badge alert">72h</span>`;
    return "";
  };

  // Open the branches leading to a page when it is first shown; they can still be closed afterwards.
  if (state.route !== shownRoute) {
    shownRoute = state.route;
    for (const g of NAV_GROUPS) {
      const section = g.sections.find((sec) => sec.items.some((it) => it.id === state.route));
      if (section) [g.key, branchKey(g, section)].forEach((key) => collapsed.delete(key));
    }
  }

  const renderItem = (it) => `
    <button class="nav-item ${state.route === it.id ? "active" : ""}" data-route="${it.id}" ${state.route === it.id ? `aria-current="page"` : ""}>
      ${ICONS[it.icon] || ""}
      <span>${esc(it.label)}</span>
      ${badgeVal(it.badgeKey)}
    </button>
  `;

  const renderPage = (it) => `<div class="nav-row">${renderItem(it)}${starButton(it)}</div>`;

  const renderBranch = (key, className, heading, children) => `
    <li class="${className} ${collapsed.has(key) ? "collapsed" : ""}">
      <button class="${className}-toggle" type="button" data-toggle-branch="${esc(key)}" aria-expanded="${!collapsed.has(key)}">
        ${heading}
        ${CHEVRON_SVG}
      </button>
      <ul class="nav-tree">${children}</ul>
    </li>
  `;

  const renderSection = (g, section) => renderBranch(
    branchKey(g, section), "nav-section", `<span>${esc(section.label)}</span>`,
    section.items.map((it) => `<li>${renderPage(it)}</li>`).join(""),
  );

  const renderGroup = (g) => renderBranch(
    g.key, "nav-group", `<span class="nav-group-icon">${ICONS[g.icon] || ""}</span><span>${esc(g.label)}</span>`,
    g.sections.map((section) => renderSection(g, section)).join(""),
  );

  const pages = [...NAV_GROUPS.flatMap(pagesIn), ...NAV_PLATFORM];
  const favourites = state.favourites.map((id) => pages.find((it) => it.id === id)).filter(Boolean);
  const favouritesBranch = renderBranch(
    "favourites", "nav-group", `<span class="nav-group-icon">${ICONS.star}</span><span>Favourites</span>`,
    favourites.map((it) => `<li>${renderPage(it)}</li>`).join("")
      || `<li class="nav-hint">Select the star on a page to keep it here.</li>`,
  );

  nav.innerHTML = `
    <div class="nav-top-group">
      ${NAV_TOP.map(renderItem).join("")}
      <ul class="nav-groups nav-favourites">${favouritesBranch}</ul>
    </div>
    <ul class="nav-groups">${NAV_GROUPS.map(renderGroup).join("")}</ul>
    ${state.user?.can_manage_admin ? `
      <div class="nav-bottom-group">
        ${NAV_PLATFORM.map(renderPage).join("")}
      </div>
    ` : ""}
  `;

  nav.querySelectorAll("[data-route]").forEach((btn) => {
    btn.addEventListener("click", () => onNavigate(btn.dataset.route));
  });

  nav.querySelectorAll("[data-toggle-branch]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const isCollapsed = btn.parentElement.classList.toggle("collapsed");
      btn.setAttribute("aria-expanded", String(!isCollapsed));
      if (isCollapsed) collapsed.add(btn.dataset.toggleBranch);
      else collapsed.delete(btn.dataset.toggleBranch);
    });
  });
}
