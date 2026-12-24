/** M03 Policy-as-Code Engine + M04 Enforcement Points, Dry-Run Simulator & Break-Glass. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDateTime, statusBadge } from "../core/formatters.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

export async function renderPolicies(container) {
  const data = await apiGet("/api/policies");
  let lastEval = null;

  const draw = () => {
    container.innerHTML = `
      <div class="page-header">
        <div class="page-title-wrap">
          <div class="page-eyebrow">Modules M03 &amp; M04 · FR-010..FR-017 · OPA/Rego, Lakeflow &amp; CI/CD Gates</div>
          <h1 class="page-title">Policy-as-Code &amp; Enforcement Gates</h1>
          <p class="page-subtitle">Express testable compliance controls as versioned machine-readable policies, simulate dry-run impact, enforce inline gates with waiver resolution, and capture every decision as SHA-256 evidence.</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-danger-soft" id="btn-break-glass">Emergency Break-Glass Bypass (FR-017)</button>
        </div>
      </div>

      <!-- Interactive Policy Simulator & Enforcement Workbench -->
      <div class="card" style="margin-bottom:10px;">
        <div class="card-header">
          <div>
            <h2 class="card-title">Interactive Policy-as-Code Evaluator &amp; Dry-Run Simulator (FR-011..013)</h2>
            <p class="card-desc">Test policies against real EDP assets, purpose tags, DQ scores, or GenAI prompts. Active waivers from M08 (e.g., <span class="mono">EXC-001</span> for <span class="mono">service_outreach_pilot_q4</span>) are resolved automatically.</p>
          </div>
          <span class="badge badge-blue">Inline Latency &lt; 10ms</span>
        </div>
        <div class="card-body">
          <div class="form-grid" style="margin-bottom:10px;">
            <div class="form-field">
              <label>Select Policy (M03)</label>
              <select class="select" id="sim-policy">
                ${data.policies.map((p) => `<option value="${esc(p.id)}">${esc(p.id)} — ${esc(p.name)} (${esc(p.severity.toUpperCase())})</option>`).join("")}
              </select>
            </div>
            <div class="form-field">
              <label>Target EDP Asset</label>
              <select class="select" id="sim-asset">
                ${data.assets.map((a) => `<option value="${esc(a.name)}">${esc(a.name)} (${esc(a.residency)})</option>`).join("")}
              </select>
            </div>
            <div class="form-field">
              <label>Purpose Tag / Prompt / Context Parameter</label>
              <input class="input" id="sim-param" value="service_outreach_pilot_q4" placeholder="e.g., service_outreach_pilot_q4 (waived) or marketing_ai (blocked) or SSN prompt" />
            </div>
            <div class="form-field">
              <label>Execution Mode</label>
              <select class="select" id="sim-mode">
                <option value="enforce">Enforce Gate &amp; Record SHA-256 Evidence (M04 + M07)</option>
                <option value="dry_run">Dry-Run Simulation Only (FR-012 — No Block/Write)</option>
              </select>
            </div>
          </div>

          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
            <button class="btn btn-primary" id="btn-run-eval">Evaluate Policy</button>
            <button class="btn btn-soft-blue btn-sm" data-preset="purpose_waiver">Preset: Purpose Waiver (UAT-04)</button>
            <button class="btn btn-soft-blue btn-sm" data-preset="purpose_block">Preset: Purpose Mismatch Block</button>
            <button class="btn btn-soft-blue btn-sm" data-preset="rag_block">Preset: Unapproved RAG Source (UAT-08)</button>
            <button class="btn btn-soft-blue btn-sm" data-preset="dq_fail">Preset: Critical DQ Fail (UAT-03)</button>
            <button class="btn btn-soft-blue btn-sm" data-preset="dlp_block">Preset: GenAI Prompt SSN DLP</button>
          </div>

          ${lastEval ? `
            <div style="margin-top:10px;padding:9px 12px;border-radius:8px;border:1px solid #BFDBFE;background:#F8FAFC;">
              <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:6px;">
                <div>
                  <span class="mono" style="font-weight:700;">${esc(lastEval.decision_id)}</span> ·
                  <strong>${esc(lastEval.policy_name)}</strong> on <span class="mono">${esc(lastEval.asset)}</span>
                  ${lastEval.dry_run ? `<span class="badge badge-slate" style="margin-left:6px;">DRY-RUN</span>` : ""}
                </div>
                <div>${statusBadge(lastEval.outcome)}</div>
              </div>
              <div style="font-size:13px;color:#0F172A;">${esc(lastEval.reason)}</div>
              <div style="font-size:11.5px;color:#64748B;margin-top:6px;">
                Enforcement Point: ${esc(lastEval.enforcement_point)} · Latency: ${lastEval.latency_ms}ms
                ${lastEval.waiver_ref ? ` · Waiver Applied: <strong class="mono text-blue">${esc(lastEval.waiver_ref)}</strong>` : ""}
                ${lastEval.evidence_id ? ` · Evidence Logged: <strong class="mono text-emerald">${esc(lastEval.evidence_id)}</strong>` : ""}
                ${lastEval.created_issue_id ? ` · Auto-Raised Issue: <strong class="mono text-rose">${esc(lastEval.created_issue_id)}</strong>` : ""}
              </div>
            </div>
          ` : ""}
        </div>
      </div>

      <!-- Machine-Readable Policy Library -->
      <div class="grid-2" style="margin-bottom:10px;">
        ${data.policies.map((p) => `
          <div class="card">
            <div class="card-header">
              <div>
                <span class="mono text-blue" style="font-weight:700;">${esc(p.id)}</span>
                <span class="mono muted">v${esc(p.version)} · ${esc(p.control_id)}</span>
                <h3 class="card-title" style="margin-top:2px;">${esc(p.name)}</h3>
              </div>
              <div style="display:flex;gap:6px;align-items:center;">
                <span class="badge badge-slate">${esc(p.rule_language)}</span>
                ${statusBadge(p.severity)}
              </div>
            </div>
            <div class="card-body">
              <pre class="code-block">${esc(p.rule_definition)}</pre>
              <div style="margin-top:10px;display:flex;justify-content:space-between;font-size:12px;color:#64748B;">
                <span>Gates: <strong>${esc(p.enforcement_points)}</strong></span>
                <span>Evaluated: ${fmtDateTime(p.last_evaluated_at)}</span>
              </div>
            </div>
          </div>
        `).join("")}
      </div>

      <!-- Live Gate Decisions Ledger -->
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Enforcement Gate Decisions Ledger (M04 · FR-014..017)</h2>
            <p class="card-desc">Every inline allow, warn, quarantine, block, waiver override, and break-glass decision linked to immutable evidence</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Decision &amp; Policy</th>
                <th>Enforcement Point</th>
                <th>Subject &amp; Asset</th>
                <th>Outcome</th>
                <th>Reason &amp; Waiver</th>
                <th>Evidence</th>
              </tr>
            </thead>
            <tbody>
              ${data.gate_decisions.map((d) => `
                <tr>
                  <td><span class="mono" style="font-weight:700;">${esc(d.id)}</span><span class="cell-sub mono">${esc(d.policy_id)} v${esc(d.policy_version)}</span></td>
                  <td>${esc(d.enforcement_point)}<span class="cell-sub tnum">${d.latency_ms}ms · ${fmtDateTime(d.timestamp)}</span></td>
                  <td><span class="cell-title mono">${esc(d.object_asset)}</span><span class="cell-sub">${esc(d.subject)}</span></td>
                  <td>${statusBadge(d.outcome)}</td>
                  <td style="max-width:340px;">${esc(d.reason)}${d.waiver_ref ? `<span class="cell-sub mono text-blue">Ref: ${esc(d.waiver_ref)}</span>` : ""}</td>
                  <td class="mono">${esc(d.evidence_id || "—")}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    const runEval = async (override = null) => {
      const pid = override?.policy_id || document.getElementById("sim-policy").value;
      const asset = override?.asset || document.getElementById("sim-asset").value;
      const param = override?.param ?? document.getElementById("sim-param").value;
      const dryRun = override?.dry_run ?? (document.getElementById("sim-mode").value === "dry_run");
      const payload = {
        policy_id: pid,
        asset,
        dry_run: dryRun,
        requested_purpose: param,
        prompt_text: param,
        dq_score: override?.dq_score ?? 94.5,
        criticality: override?.criticality ?? "critical",
        breaking_change: true,
        source_region: "US-East",
        target_region: "EU-West",
      };
      lastEval = await apiPost("/api/policies/evaluate", payload);
      toast(`Policy ${pid} evaluated: ${lastEval.outcome}`, lastEval.outcome === "BLOCK" ? "warning" : "success");
      const refreshed = await apiGet("/api/policies");
      data.gate_decisions = refreshed.gate_decisions;
      draw();
    };

    document.getElementById("btn-run-eval")?.addEventListener("click", () => runEval());

    container.querySelectorAll("[data-preset]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = btn.dataset.preset;
        if (p === "purpose_waiver") runEval({ policy_id: "POL-002", asset: "product_registrations_curated", param: "service_outreach_pilot_q4", dry_run: false });
        if (p === "purpose_block") runEval({ policy_id: "POL-002", asset: "product_registrations_curated", param: "unauthorized_marketing_ai", dry_run: false });
        if (p === "rag_block") runEval({ policy_id: "POL-004", asset: "unapproved_supplier_export_tmp", param: "", dry_run: false });
        if (p === "dq_fail") runEval({ policy_id: "POL-003", asset: "doe_efficiency_cert_gold", dq_score: 94.2, criticality: "critical", dry_run: false });
        if (p === "dlp_block") runEval({ policy_id: "POL-007", asset: "service_assistant_gw", param: "Summarize warranty case for SSN 000-00-0000", dry_run: false });
      });
    });

    // Break-glass modal (FR-017)
    document.getElementById("btn-break-glass")?.addEventListener("click", () => {
      openModal({
        title: "Controlled Break-Glass Bypass (FR-017)",
        bodyHtml: `
          <p class="muted" style="margin-top:0;">Break-glass bypasses require a named independent approver (SoD enforced), mandatory justification, and automatically create a high-severity 2nd-line post-review task in M09.</p>
          <div class="form-grid">
            <div class="form-field">
              <label>Policy to Bypass</label>
              <select class="select" id="bg-pol">${data.policies.map((p) => `<option value="${esc(p.id)}">${esc(p.id)} — ${esc(p.name)}</option>`).join("")}</select>
            </div>
            <div class="form-field">
              <label>Target Asset</label>
              <input class="input" id="bg-asset" value="doe_efficiency_cert_gold" />
            </div>
            <div class="form-field full">
              <label>Authorizing Approver (Cannot be yourself — SoD)</label>
              <input class="input" id="bg-approver" value="Elena Vance" />
            </div>
            <div class="form-field full">
              <label>Emergency Justification</label>
              <textarea class="textarea" id="bg-just" placeholder="Describe regulatory deadline or P1 production incident justifying temporary bypass..."></textarea>
            </div>
          </div>
        `,
        footerHtml: `<button class="btn btn-secondary" id="bg-cancel">Cancel</button><button class="btn btn-danger-soft" id="bg-submit">Invoke Break-Glass &amp; Alert 2nd Line</button>`,
        onMount: () => {
          document.getElementById("bg-cancel").onclick = closeModal;
          document.getElementById("bg-submit").onclick = async () => {
            const res = await apiPost("/api/gates/break-glass", {
              policy_id: document.getElementById("bg-pol").value,
              asset: document.getElementById("bg-asset").value,
              approver: document.getElementById("bg-approver").value,
              justification: document.getElementById("bg-just").value,
            });
            closeModal();
            toast(`Break-glass ${res.decision_id} recorded. Mandatory 2nd-line review task ${res.review_issue_id} created.`, "warning");
            renderPolicies(container);
          };
        },
      });
    });
  };

  draw();
}
