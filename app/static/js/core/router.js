/** Client-side hash router mapping module routes to view renderers. */
import { esc } from "./formatters.js";
import { state } from "./state.js";
import { renderBreadcrumbs } from "../components/breadcrumbs.js";
import { renderSidebar } from "../components/sidebar.js";

import { renderHome } from "../views/home.js";
import { renderEdpAreas } from "../views/edp_areas.js";
import { renderEdpGovernance } from "../views/edp_governance.js";
import { renderConfiguration } from "../views/configuration.js";
import { renderAdmin } from "../views/admin.js";
import { renderObligations } from "../views/obligations.js";
import { renderControls } from "../views/controls.js";
import { renderPolicies } from "../views/policies.js";
import { renderMonitoring } from "../views/monitoring.js";
import { renderEvidence } from "../views/evidence.js";
import { renderExceptions } from "../views/exceptions.js";
import { renderIssues } from "../views/issues.js";
import { renderIncidents } from "../views/incidents.js";
import { renderRisks } from "../views/risks.js";
import { renderAssurance } from "../views/assurance.js";
import { renderAuditFindings } from "../views/audit_findings.js";
import { renderAuditFlow } from "../views/audit_flow.js";
import { renderAuditHeatmap } from "../views/audit_heatmap.js";
import { renderAuditReport } from "../views/audit_report.js";
import { renderGovernance } from "../views/governance.js";
import { renderConnectors } from "../views/connectors.js";
import { renderLogs } from "../views/logs.js";

export const VIEW_MAP = {
  home: renderHome,
  "edp-areas": renderEdpAreas,
  "edp-governance": (main, nav) => renderEdpGovernance(main, nav, "controls"),
  "gov-councils": (main, nav) => renderEdpGovernance(main, nav, "councils"),
  "gov-domains": (main, nav) => renderEdpGovernance(main, nav, "domains"),
  configuration: renderConfiguration,
  admin: renderAdmin,
  obligations: renderObligations,
  controls: renderControls,
  policies: renderPolicies,
  monitoring: renderMonitoring,
  evidence: renderEvidence,
  exceptions: renderExceptions,
  issues: renderIssues,
  risks: renderRisks,
  incidents: renderIncidents,
  "audit-flow": renderAuditFlow,
  "audit-findings": renderAuditFindings,
  "audit-heatmap": renderAuditHeatmap,
  "audit-report-executive": (main) => renderAuditReport(main, "executive"),
  "audit-report-technology": (main) => renderAuditReport(main, "technology"),
  assurance: renderAssurance,
  governance: renderGovernance,
  connectors: renderConnectors,
  logs: renderLogs,
};

/** Draw the sidebar and breadcrumbs for the current page. */
export function renderMenus() {
  renderSidebar(navigate);
  renderBreadcrumbs(state.route, navigate);
}

export async function navigate(routeId) {
  const id = VIEW_MAP[routeId] ? routeId : "home";
  state.route = id;
  if (window.location.hash !== `#${id}`) {
    window.history.replaceState(null, "", `#${id}`);
  }
  renderMenus();
  const main = document.getElementById("main-content");
  if (!main) return;
  main.innerHTML = `<div style="padding:24px 0;text-align:center;color:#64748B;">Loading workspace…</div>`;
  try {
    await VIEW_MAP[id](main, navigate);
    renderSidebar(navigate);
  } catch (err) {
    main.innerHTML = `<div class="card"><div class="card-body text-rose">Failed to load view: ${esc(err.message)}</div></div>`;
  }
}
