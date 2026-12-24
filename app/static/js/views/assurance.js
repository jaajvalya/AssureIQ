/** M13 Audit Pack + M14 NIST CSF 2.0 Maturity Heatmap. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

const TIER_LABELS = { 1: "Tier 1 · Partial", 2: "Tier 2 · Risk Informed", 3: "Tier 3 · Repeatable", 4: "Tier 4 · Adaptive" };

export async function renderAssurance(container) {
  const data = await apiGet("/api/assurance");

  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Modules M13 &amp; M14 · FR-043..FR-046 · Three Lines Independence &amp; CSF 2.0 Maturity</div>
        <h1 class="page-title">Independent Assurance &amp; Maturity Assessment</h1>
        <p class="page-subtitle">Downloadable RPT-15 Audit Packs and NIST CSF 2.0 maturity by EDP area. Findings are on the Audit Findings page.</p>
      </div>
      <div class="page-actions">
        <a class="btn btn-secondary" href="/api/assurance/audit-pack?format=json&period=2026-Q4" target="_blank" rel="noopener">Preview Audit Pack JSON</a>
        <a class="btn btn-soft-blue" href="/api/assurance/audit-pack?format=zip&period=2026-Q4">Download Audit Pack ZIP (RPT-15)</a>
      </div>
    </div>

    <!-- M14 NIST CSF 2.0 Maturity Heatmap (FR-046 / RPT-14) -->
    <div class="card">
      <div class="card-header">
        <div>
          <h2 class="card-title">NIST CSF 2.0 Maturity Heatmap Across All 10 EDP Areas (M14 · RPT-14)</h2>
          <p class="card-desc">Current vs Target tier (1 Partial → 4 Adaptive). Click <strong>Assess / Generate Gap Plan</strong> to update tiers and auto-create M09 backlog issues.</p>
        </div>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>EDP Area</th>
              <th>Current vs Target Tier</th>
              <th>Visual Profile</th>
              <th>Gap Summary</th>
              <th>Linked Backlog</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            ${data.maturity.map((m) => {
              const gap = m.target_tier - m.current_tier;
              return `
                <tr>
                  <td><span class="mono text-blue" style="font-weight:700;">${esc(m.area_code)}</span><span class="cell-title">${esc(m.area_name)}</span></td>
                  <td>
                    <div><strong>${TIER_LABELS[m.current_tier]}</strong></div>
                    <span class="cell-sub">Target: ${TIER_LABELS[m.target_tier]} (${gap > 0 ? `<span class="text-amber">-${gap} tier gap</span>` : `<span class="text-emerald">At Target</span>`})</span>
                  </td>
                  <td>
                    <div class="tier-bar" title="Current ${m.current_tier} / Target ${m.target_tier}">
                      ${[1, 2, 3, 4].map((t) => `<span class="tier-seg ${t <= m.current_tier ? "filled" : t <= m.target_tier ? "gap" : ""}"></span>`).join("")}
                    </div>
                    <span class="cell-sub">Assessed ${fmtDate(m.assessed_at)}</span>
                  </td>
                  <td style="max-width:300px;font-size:12.5px;">${esc(m.gaps)}</td>
                  <td class="mono">${m.gap_issue_id ? `<span class="badge badge-blue">${esc(m.gap_issue_id)}</span>` : `<span class="muted">—</span>`}</td>
                  <td>
                    <button class="btn btn-soft-blue btn-xs" data-edit-mat="${esc(m.area_code)}" data-cur="${m.current_tier}" data-tgt="${m.target_tier}" data-gaps="${esc(m.gaps)}">Assess / Gap Plan</button>
                  </td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  container.querySelectorAll("[data-edit-mat]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const area = btn.dataset.editMat;
      const cur = Number(btn.dataset.cur);
      const tgt = Number(btn.dataset.tgt);
      const gaps = btn.dataset.gaps;
      openModal({
        title: `Maturity Assessment & Gap Action Plan — ${area}`,
        bodyHtml: `
          <div class="form-grid">
            <div class="form-field"><label>Current CSF 2.0 Tier</label><select class="select" id="mt-cur">${[1,2,3,4].map((t)=>`<option value="${t}" ${t===cur?"selected":""}>${TIER_LABELS[t]}</option>`).join("")}</select></div>
            <div class="form-field"><label>Target CSF 2.0 Tier</label><select class="select" id="mt-tgt">${[1,2,3,4].map((t)=>`<option value="${t}" ${t===tgt?"selected":""}>${TIER_LABELS[t]}</option>`).join("")}</select></div>
            <div class="form-field full"><label>Gap Analysis &amp; Action Plan</label><textarea class="textarea" id="mt-gaps">${esc(gaps)}</textarea></div>
            <div class="form-field full">
              <label style="display:flex;align-items:center;gap:8px;cursor:pointer;">
                <input type="checkbox" id="mt-gen" checked />
                <span>Automatically generate Gap Closure Issue in M09 Backlog if Target &gt; Current</span>
              </label>
            </div>
          </div>
        `,
        footerHtml: `<button class="btn btn-secondary" id="mt-cancel">Cancel</button><button class="btn btn-primary" id="mt-save">Save Assessment</button>`,
        onMount: () => {
          document.getElementById("mt-cancel").onclick = closeModal;
          document.getElementById("mt-save").onclick = async () => {
            const res = await apiPost(`/api/maturity/${area}`, {
              current_tier: Number(document.getElementById("mt-cur").value),
              target_tier: Number(document.getElementById("mt-tgt").value),
              gaps: document.getElementById("mt-gaps").value,
              generate_gap_plan: document.getElementById("mt-gen").checked,
            });
            closeModal();
            toast(`Updated ${area} maturity (Tier ${res.current_tier} → ${res.target_tier})${res.gap_issue_id ? `. Created gap action item ${res.gap_issue_id}.` : "."}`, "success");
            renderAssurance(container);
          };
        },
      });
    });
  });
}
