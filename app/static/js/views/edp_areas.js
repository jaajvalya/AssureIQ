/** All 10 EDP Areas (A01–A10), 45 Elements, Assets, Lineage Impact DAG & RoPA. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, statusBadge, fmtQuality } from "../core/formatters.js";
import { state } from "../core/state.js";
import { renderLineageDAG } from "../components/charts.js";
import { toast } from "../components/toast.js";

const AREAS = [
  { code: "A01", name: "Platform Management" },
  { code: "A02", name: "Data Architecture" },
  { code: "A03", name: "Transformations" },
  { code: "A04", name: "Pipelines & Monitoring" },
  { code: "A05", name: "Data Quality" },
  { code: "A06", name: "Lineage" },
  { code: "A07", name: "Metadata & RoPA" },
  { code: "A08", name: "Business Context" },
  { code: "A09", name: "Context Layer (AI)" },
  { code: "A10", name: "Data Modeling" },
];

export async function renderEdpAreas(container) {
  const data = await apiGet("/api/edp-areas");
  let activeArea = state.selectedEdpArea || "A01";
  // Start from the first linked asset; a new workspace has no lineage yet.
  let selectedLineageAsset = data.lineage_edges[0]?.target_asset_id || null;
  let impactResult = selectedLineageAsset ? await apiGet(`/api/assets/${selectedLineageAsset}/impact`) : null;

  const draw = () => {
    const areaElements = data.elements.filter((e) => e.area_code === activeArea);
    const areaName = areaElements[0]?.area_name || activeArea;
    const avgScore = (areaElements.reduce((s, e) => s + e.score, 0) / Math.max(1, areaElements.length)).toFixed(1);

    container.innerHTML = `
      <div class="page-header">
        <div class="page-title-wrap">
          <div class="page-eyebrow">EDP Coverage · Areas A01–A10 (FR-049..FR-183 · RPT-05, RPT-09..13)</div>
          <h1 class="page-title">Enterprise Data Platform Areas &amp; Asset Governance</h1>
          <p class="page-subtitle">Inspect all 45 compliance elements across the 10 EDP areas—each tracking enforcement point, SP 800-55 measure, and evidence—plus interactive lineage impact and retention enforcement.</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-secondary" id="btn-discovery-scan">Run Catalog Discovery Scan (UAT-14)</button>
        </div>
      </div>

      <!-- 10 Area Selector Grid -->
      <div class="area-pill-grid">
        ${AREAS.map((a) => {
          const els = data.elements.filter((e) => e.area_code === a.code);
          const sc = (els.reduce((s, x) => s + x.score, 0) / Math.max(1, els.length)).toFixed(1);
          const active = a.code === activeArea;
          return `
            <button class="area-pill ${active ? "active" : ""}" data-area="${a.code}">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <span class="mono" style="font-weight:700;color:#1D4ED8;">${a.code}</span>
                <span class="tnum" style="font-size:12px;font-weight:700;">${sc}%</span>
              </div>
              <div style="font-size:12px;font-weight:600;color:#0F172A;margin-top:4px;">${esc(a.name)}</div>
              <div style="font-size:11px;color:#64748B;margin-top:2px;">${els.length} elements</div>
            </button>
          `;
        }).join("")}
      </div>

      <!-- Selected Area Elements Table -->
      <div class="card" style="margin-bottom:10px;">
        <div class="card-header">
          <div>
            <h2 class="card-title">${esc(activeArea)} — ${esc(areaName)}</h2>
            <p class="card-desc">Enforce → Measure → Evidence requirements mapped to official regulatory anchors</p>
          </div>
          <span class="badge badge-blue tnum">Area Score: ${avgScore}%</span>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Element</th>
                <th>Enforce &amp; Gate Point</th>
                <th>Measure (SP 800-55)</th>
                <th>Evidence Retained</th>
                <th>Anchor</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              ${areaElements.map((el) => `
                <tr>
                  <td style="min-width:170px;"><span class="cell-title">${esc(el.element_name)}</span><span class="cell-sub tnum">Score: ${el.score}%</span></td>
                  <td style="max-width:250px;"><div>${esc(el.enforce_summary)}</div><span class="cell-sub text-blue">Gate: ${esc(el.enforced_at)}</span></td>
                  <td style="max-width:230px;">${esc(el.measure_summary)}</td>
                  <td>${esc(el.evidence_summary)}</td>
                  <td style="font-size:12px;">${esc(el.anchor)}</td>
                  <td>${statusBadge(el.status)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>

      <!-- End-to-End Lineage & Change Impact Blast Radius (A06 & UAT-05) -->
      <div class="card" style="margin-bottom:10px;">
        <div class="card-header">
          <div>
            <h2 class="card-title">End-to-End Lineage &amp; Change Impact Analyzer (A06 / UAT-05)</h2>
            <p class="card-desc">Click any asset node to compute downstream blast radius across curated tables, certification tables, RAG vector indexes, and AI models.</p>
          </div>
          ${!impactResult ? "" : `<span class="badge ${impactResult.breaking_change_risk === "HIGH" ? "badge-rose" : "badge-blue"}">
            Breaking Change Risk: ${esc(impactResult.breaking_change_risk)} (${impactResult.downstream_count} downstream)
          </span>`}
        </div>
        ${!impactResult ? `<div class="card-body muted">No lineage recorded yet.</div>` : `<div class="card-body">
          <div class="lineage-canvas" id="lineage-svg-wrap">
            ${renderLineageDAG(data.assets, data.lineage_edges, selectedLineageAsset)}
          </div>
          <div style="margin-top:8px;padding:8px 12px;background:#EFF6FF;border:1px solid #BFDBFE;border-radius:8px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
            <div>
              <div style="font-size:12.5px;font-weight:700;color:#1E3A8A;">
                Selected Root Asset: <span class="mono">${esc(impactResult.root_asset.name)}</span> (${esc(impactResult.root_asset.asset_type)})
              </div>
              <div style="font-size:12px;color:#334155;margin-top:3px;">
                Downstream Impacted Assets: ${impactResult.downstream_assets.length
                  ? impactResult.downstream_assets.map((d) => `<span class="badge badge-blue" style="margin-right:4px;">${esc(d.name)} (hop ${d.hop_distance})</span>`).join("")
                  : "<span class='muted'>Terminal consumption node (0 downstream assets)</span>"}
              </div>
            </div>
          </div>
        </div>`}
      </div>

      <!-- Platform Asset Inventory & Retention Enforcement (A01, A07, A09, UAT-06) -->
      <div class="card" style="margin-bottom:10px;">
        <div class="card-header">
          <div>
            <h2 class="card-title">Unified Asset Inventory, Classification &amp; Retention Enforcement (A01 / A07 / A09)</h2>
            <p class="card-desc">Every data &amp; AI asset tracked with URN, residency, ABAC protection, AI context allowlist, and GDPR Art. 5(1)(e) retention status</p>
          </div>
          <span class="badge badge-slate">${data.assets.length} Assets</span>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Asset &amp; URN</th>
                <th>Owner &amp; Domain</th>
                <th>Classification &amp; Purpose</th>
                <th>Residency / ABAC</th>
                <th>AI Context</th>
                <th>Retention &amp; Action</th>
              </tr>
            </thead>
            <tbody>
              ${data.assets.map((a) => `
                <tr>
                  <td>
                    <span class="cell-title">${esc(a.name)}</span>
                    <span class="cell-sub mono" style="font-size:11px;">${esc(a.urn)}</span>
                  </td>
                  <td>
                    <div>${esc(a.owner)}</div>
                    <span class="cell-sub">${esc(a.domain)} · ${esc(a.asset_type)}</span>
                  </td>
                  <td>
                    <div><span class="badge ${a.registered ? "badge-blue" : "badge-rose"}">${esc(a.classification_tags)}</span></div>
                    <span class="cell-sub">Purpose: ${esc(a.purpose_tags)}</span>
                  </td>
                  <td>
                    <div>${esc(a.residency)}</div>
                    <span class="cell-sub">${a.abac_protected ? "<span class='text-emerald'>ABAC Enforced</span>" : "<span class='text-rose'>No ABAC</span>"} · DQ ${fmtQuality(a.dq_score)}</span>
                  </td>
                  <td>
                    ${a.ai_context_approved ? '<span class="badge badge-emerald">Approved Source</span>' : '<span class="badge badge-slate">Not Allowlisted</span>'}
                  </td>
                  <td>
                    ${a.days_past_retention > 0
                      ? a.legal_hold
                        ? `<span class="badge badge-amber">Legal Hold (${a.days_past_retention}d past)</span>`
                        : `<div style="display:flex;flex-direction:column;gap:5px;">
                             <span class="badge badge-rose">${a.days_past_retention}d Past Retention</span>
                             <div style="display:flex;gap:4px;">
                               <button class="btn btn-danger-soft btn-xs" data-ret-purge="${esc(a.id)}">Purge</button>
                               <button class="btn btn-secondary btn-xs" data-ret-hold="${esc(a.id)}">Legal Hold</button>
                             </div>
                           </div>`
                      : a.retention_days
                        ? `<span class="badge badge-emerald">Within ${a.retention_days}d</span>`
                        : `<span class="badge badge-slate">Not set</span>`}
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>

      <!-- GDPR Art. 30 Records of Processing Activities (RoPA) -->
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Records of Processing Activities (GDPR Art. 30 RoPA Linkage — A07)</h2>
            <p class="card-desc">Processing activities directly linked to catalog assets, lawful basis, transfers, and DPIA status</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>RoPA Activity</th>
                <th>Lawful Basis &amp; Purpose</th>
                <th>Data Categories</th>
                <th>Transfers &amp; Retention</th>
                <th>Linked Assets</th>
              </tr>
            </thead>
            <tbody>
              ${data.ropa.map((r) => `
                <tr>
                  <td><span class="mono muted">${esc(r.id)}</span><span class="cell-title">${esc(r.name)}</span></td>
                  <td><div>${esc(r.legal_basis)}</div><span class="cell-sub">${esc(r.purposes)}</span></td>
                  <td>${esc(r.data_categories)}</td>
                  <td><div>${esc(r.transfers)}</div><span class="cell-sub">Retention: ${esc(r.retention_period)}</span></td>
                  <td><span class="mono">${esc(r.linked_assets)}</span></td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    // Bind events
    container.querySelectorAll("[data-area]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeArea = btn.dataset.area;
        state.selectedEdpArea = activeArea;
        draw();
      });
    });

    container.querySelectorAll(".lineage-node").forEach((node) => {
      node.addEventListener("click", async () => {
        selectedLineageAsset = node.dataset.assetId;
        impactResult = await apiGet(`/api/assets/${selectedLineageAsset}/impact`);
        draw();
      });
    });

    document.getElementById("btn-discovery-scan")?.addEventListener("click", async () => {
      const res = await apiPost("/api/assets/discovery-scan", {});
      toast(`Discovery scan detected unregistered shadow table '${res.asset_name}' and auto-raised Issue ${res.created_issue_id}.`, "warning");
      renderEdpAreas(container);
    });

    container.querySelectorAll("[data-ret-purge]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const res = await apiPost(`/api/assets/${btn.dataset.retPurge}/retention-action`, { action: "purge" });
        toast(`${res.message} Evidence ${res.evidence_id} stored.`, "success");
        renderEdpAreas(container);
      });
    });

    container.querySelectorAll("[data-ret-hold]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const res = await apiPost(`/api/assets/${btn.dataset.retHold}/retention-action`, { action: "legal_hold" });
        toast(`${res.message} Evidence ${res.evidence_id} stored.`, "info");
        renderEdpAreas(container);
      });
    });
  };

  draw();
}
