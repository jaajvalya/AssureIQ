/** M05 Continuous Control Monitoring & M06 NIST SP 800-55v1 Measurement Store. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { renderSparkline } from "../components/charts.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

export async function renderMonitoring(container) {
  const data = await apiGet("/api/monitoring");
  let tab = "measures";

  const draw = () => {
    container.innerHTML = `
      <div class="page-header">
        <div class="page-title-wrap">
          <div class="page-eyebrow">Modules M05 &amp; M06 · FR-018..FR-025 · COSO Monitoring &amp; NIST SP 800-55v1</div>
          <h1 class="page-title">Continuous Control Monitoring &amp; Metric Store</h1>
          <p class="page-subtitle">Measure implementation, effectiveness, efficiency, and impact with deterministic SP 800-55 reproducibility, and run ongoing/periodic control evaluations that auto-raise deficiencies.</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-primary" id="btn-run-ccm-modal">+ Run Control Evaluation (M05)</button>
        </div>
      </div>

      <div class="tabs">
        <button class="tab-btn ${tab === "measures" ? "active" : ""}" data-tab="measures">SP 800-55 Measures Scorecard (${data.measures.length})</button>
        <button class="tab-btn ${tab === "tests" ? "active" : ""}" data-tab="tests">CCM &amp; Periodic Control Tests (${data.control_tests.length})</button>
      </div>

      ${tab === "measures" ? `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">NIST SP 800-55v1 Measurement &amp; Metric Store (RPT-04)</h2>
              <p class="card-desc">Every measure includes full SP 800-55 template fields, owner/collector separation (FR-025), and verifiable deterministic recomputation (NFR-10 / UAT-13)</p>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Measure &amp; Goal</th>
                  <th>Type &amp; Area</th>
                  <th>Current vs Target</th>
                  <th>6-Month Trend</th>
                  <th>Owner / Collector</th>
                  <th>Status &amp; Recompute</th>
                </tr>
              </thead>
              <tbody>
                ${data.measures.map((m) => `
                  <tr>
                    <td style="max-width:300px;">
                      <span class="mono text-blue" style="font-weight:700;">${esc(m.id)}</span>
                      <span class="cell-title">${esc(m.name)}</span>
                      <span class="cell-sub">${esc(m.goal)}</span>
                      <span class="cell-sub mono" style="font-size:11px;">Formula: ${esc(m.formula)}</span>
                    </td>
                    <td>
                      <span class="badge badge-blue" style="text-transform:capitalize;">${esc(m.measure_type)}</span>
                      <div style="margin-top:5px;"><span class="badge badge-slate">${esc(m.platform_area)}</span></div>
                      <span class="cell-sub">${esc(m.frequency)}</span>
                    </td>
                    <td class="tnum">
                      <div style="font-size:18px;font-weight:700;color:#0F172A;">${m.current_value} <span style="font-size:12px;color:#64748B;font-weight:500;">${esc(m.unit)}</span></div>
                      <span class="cell-sub">Interim: ${m.interim_target}${esc(m.unit)} · Final: ${m.final_target}${esc(m.unit)}</span>
                    </td>
                    <td>${renderSparkline((m.history || []).map((h) => h.value), m.status)}</td>
                    <td style="font-size:12px;">
                      <div>Owner: <strong>${esc(m.owner)}</strong></div>
                      <div class="muted">Collector: ${esc(m.collector)}</div>
                      <div class="muted">Source: ${esc(m.data_source)}</div>
                    </td>
                    <td>
                      <div style="margin-bottom:6px;">${statusBadge(m.status)}</div>
                      <button class="btn btn-soft-blue btn-xs" data-recompute="${esc(m.id)}">Recompute (NFR-10)</button>
                    </td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Ongoing (CCM) &amp; Separate Control Evaluation History (M05)</h2>
              <p class="card-desc">Deficient test outcomes automatically generate remediation issues in M09 and capture tamper-evident proof in M07</p>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Test ID &amp; Control</th>
                  <th>Type &amp; Source</th>
                  <th>Tester &amp; Timestamp</th>
                  <th>Result</th>
                  <th>Evaluation Summary</th>
                  <th>Evidence</th>
                </tr>
              </thead>
              <tbody>
                ${data.control_tests.map((t) => `
                  <tr>
                    <td><span class="mono" style="font-weight:700;">${esc(t.id)}</span><span class="cell-sub mono text-blue">${esc(t.control_id)}</span></td>
                    <td><span class="badge badge-slate" style="text-transform:capitalize;">${esc(t.test_type)}</span><span class="cell-sub">${esc(t.telemetry_source)}</span></td>
                    <td><div>${esc(t.tester)}</div><span class="cell-sub">${fmtDateTime(t.tested_at)}</span></td>
                    <td>${statusBadge(t.result)}</td>
                    <td style="max-width:340px;">${esc(t.summary)}</td>
                    <td class="mono">${esc(t.evidence_refs)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      `}
    `;

    container.querySelectorAll("[data-tab]").forEach((b) => {
      b.addEventListener("click", () => { tab = b.dataset.tab; draw(); });
    });

    container.querySelectorAll("[data-recompute]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const mid = btn.dataset.recompute;
        const res = await apiPost(`/api/measures/${mid}/recompute`, {});
        toast(
          `${mid} recomputed deterministically: ${res.recomputed_value}${res.unit} — Identical Match: ${res.reproducible_identical ? "VERIFIED" : "DIFF"} (${res.snapshot_hash.slice(0, 12)}...).`,
          "success"
        );
      });
    });

    document.getElementById("btn-run-ccm-modal")?.addEventListener("click", () => {
      openModal({
        title: "Execute CCM or Periodic Control Evaluation (FR-018..020)",
        bodyHtml: `
          <p class="muted" style="margin-top:0;">Selecting <strong>Deficient</strong> automatically logs a remediation issue in M09 and updates control health (UAT-09).</p>
          <div class="form-grid">
            <div class="form-field full">
              <label>Control to Evaluate</label>
              <select class="select" id="ct-ctl">${data.controls.map((c) => `<option value="${esc(c.id)}">${esc(c.id)} — ${esc(c.title)}</option>`).join("")}</select>
            </div>
            <div class="form-field">
              <label>Evaluation Type</label>
              <select class="select" id="ct-type"><option value="ongoing">Ongoing (Automated CCM)</option><option value="separate">Separate (Periodic Evaluation)</option></select>
            </div>
            <div class="form-field">
              <label>Test Outcome</label>
              <select class="select" id="ct-res"><option value="effective">Effective (Pass)</option><option value="warning">Warning (Partial)</option><option value="deficient">Deficient (Fail → Auto-Raise Issue)</option></select>
            </div>
            <div class="form-field full">
              <label>Evaluation Findings / Telemetry Notes</label>
              <textarea class="textarea" id="ct-sum" placeholder="Describe automated scan telemetry or sample test observations..."></textarea>
            </div>
          </div>
        `,
        footerHtml: `<button class="btn btn-secondary" id="ct-cancel">Cancel</button><button class="btn btn-primary" id="ct-run">Execute &amp; Store Evidence</button>`,
        onMount: () => {
          document.getElementById("ct-cancel").onclick = closeModal;
          document.getElementById("ct-run").onclick = async () => {
            const cid = document.getElementById("ct-ctl").value;
            const res = await apiPost(`/api/controls/${cid}/run-test`, {
              test_type: document.getElementById("ct-type").value,
              result: document.getElementById("ct-res").value,
              summary: document.getElementById("ct-sum").value || "Control evaluation executed via workbench.",
            });
            closeModal();
            toast(`Test ${res.test_id} (${res.result.toUpperCase()}) logged with Evidence ${res.evidence_id}${res.created_issue_id ? ` & auto-raised Issue ${res.created_issue_id}` : ""}.`, res.result === "deficient" ? "warning" : "success");
            renderMonitoring(container);
          };
        },
      });
    });
  };

  draw();
}
