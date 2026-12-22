/** M13 Independent Assurance Interface (3rd Line) + M14 NIST CSF 2.0 Maturity Heatmap. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate, fmtDateTime, statusBadge } from "../core/formatters.js";
import { state } from "../core/state.js";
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
        <p class="page-subtitle">Logically separated 3rd-line Internal Audit findings and downloadable RPT-15 Audit Packs, alongside NIST CSF 2.0 maturity heatmaps with automated gap action plan generation.</p>
      </div>
      <div class="page-actions">
        <a class="btn btn-secondary" href="/api/assurance/audit-pack?format=json&period=2026-Q4" target="_blank" rel="noopener">Preview Audit Pack JSON</a>
        <a class="btn btn-soft-blue" href="/api/assurance/audit-pack?format=zip&period=2026-Q4">Download Audit Pack ZIP (RPT-15)</a>
        <button class="btn btn-primary" id="btn-new-aud-finding">+ Record Auditor Finding (3rd Line)</button>
      </div>
    </div>

    <!-- M13 Separate Auditor Findings (NFR-18) -->
    <div class="card" style="margin-bottom:10px;">
      <div class="card-header">
        <div>
          <h2 class="card-title">Independent 3rd-Line Auditor Findings &amp; Workpapers (M13 · FR-045 / NFR-18)</h2>
          <p class="card-desc">Stored in a logically separated, auditor-owned table. Only <strong>Internal Auditor (3rd Line)</strong> persona can record findings here; management roles have read-only visibility.</p>
        </div>
        <span class="badge ${state.user.can_write_auditor_findings ? "badge-emerald" : "badge-slate"}">
          ${state.user.can_write_auditor_findings ? "Auditor Write Enabled (3rd Line)" : "Only Internal Audit Can Add Findings"}
        </span>
      </div>
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Finding &amp; Workpaper</th>
              <th>Control</th>
              <th>Independent Rating</th>
              <th>Auditor Observation</th>
              <th>Recorded By</th>
            </tr>
          </thead>
          <tbody>
            ${data.auditor_findings.map((f) => `
              <tr>
                <td style="max-width:250px;">
                  <span class="mono text-blue" style="font-weight:700;">${esc(f.id)}</span>
                  <span class="mono muted">· ${esc(f.workpaper_ref)}</span>
                  <span class="cell-title">${esc(f.title)}</span>
                  <span class="cell-sub">${esc(f.engagement)}</span>
                </td>
                <td class="mono">${esc(f.control_id || "—")}</td>
                <td>${statusBadge(f.rating)}</td>
                <td style="max-width:360px;font-size:12.5px;">${esc(f.finding_detail)}</td>
                <td style="font-size:12px;"><div>${esc(f.auditor)}</div><span class="cell-sub">${fmtDateTime(f.recorded_at)}</span></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </div>

    <!-- M14 NIST CSF 2.0 Maturity Heatmap (FR-046 / RPT-14 / UAT-15) -->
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

  document.getElementById("btn-new-aud-finding")?.addEventListener("click", () => {
    openModal({
      title: "Record Independent Auditor Finding (M13 · 3rd Line Only)",
      bodyHtml: `
        <p class="muted" style="margin-top:0;">Enforces NFR-18 logical separation: this endpoint only accepts writes from users whose role is <strong>Internal Auditor (3rd Line)</strong>.</p>
        <div class="form-grid">
          <div class="form-field full"><label>Finding Title</label><input class="input" id="af-title" placeholder="e.g., Independent sampling identified delayed access recertification" /></div>
          <div class="form-field"><label>Control Tested</label><select class="select" id="af-ctl">${data.controls.map((c) => `<option value="${esc(c.id)}">${esc(c.id)} — ${esc(c.title.slice(0, 34))}</option>`).join("")}</select></div>
          <div class="form-field"><label>Assurance Rating</label><select class="select" id="af-rat"><option value="satisfactory">Satisfactory</option><option value="needs_improvement" selected>Needs Improvement</option><option value="unsatisfactory">Unsatisfactory</option></select></div>
          <div class="form-field full"><label>Workpaper Reference</label><input class="input" id="af-wp" value="WP-2026-Q4-09" /></div>
          <div class="form-field full"><label>Independent Audit Observation</label><textarea class="textarea" id="af-det" placeholder="Document independent re-performance test steps and conclusion..."></textarea></div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="af-cancel">Cancel</button><button class="btn btn-primary" id="af-save">Commit Independent Finding</button>`,
      onMount: () => {
        document.getElementById("af-cancel").onclick = closeModal;
        document.getElementById("af-save").onclick = async () => {
          const res = await apiPost("/api/assurance/findings", {
            title: document.getElementById("af-title").value,
            control_id: document.getElementById("af-ctl").value,
            rating: document.getElementById("af-rat").value,
            workpaper_ref: document.getElementById("af-wp").value,
            finding_detail: document.getElementById("af-det").value,
          });
          closeModal();
          toast(`Independent auditor finding ${res.id} recorded in separated M13 store.`, "success");
          renderAssurance(container);
        };
      },
    });
  });

  container.querySelectorAll("[data-edit-mat]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const area = btn.dataset.editMat;
      const cur = Number(btn.dataset.cur);
      const tgt = Number(btn.dataset.tgt);
      const gaps = btn.dataset.gaps;
      openModal({
        title: `Maturity Assessment & Gap Action Plan — ${area} (UAT-15)`,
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
