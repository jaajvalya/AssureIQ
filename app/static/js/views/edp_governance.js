/** EDP Data Governance — Governance Controls, Councils, Domain Stewardship & Board Decisions. */
import { apiGet, apiPost } from "../core/api.js";
import { esc, fmtDate, fmtDateTime, statusBadge, fmtQuality } from "../core/formatters.js";
import { openControlTestModal } from "../components/control_test_modal.js";
import { closeModal, openModal } from "../components/modal.js";
import { toast } from "../components/toast.js";

const EDP_AREAS = ["A01", "A02", "A03", "A04", "A05", "A06", "A07", "A08", "A09", "A10"];

// Tabs that have their own entry in the menu. Board Decisions has none.
const TAB_ROUTES = { controls: "edp-governance", councils: "gov-councils", domains: "gov-domains" };

const CERT_BADGE = {
  certified: '<span class="badge badge-emerald">Certified</span>',
  provisional: '<span class="badge badge-amber">Provisional</span>',
  at_risk: '<span class="badge badge-rose">At Risk</span>',
};

const DECISION_BADGE = {
  approved: '<span class="badge badge-emerald">Approved</span>',
  in_review: '<span class="badge badge-amber">In Review</span>',
  deferred: '<span class="badge badge-slate">Deferred</span>',
};

export async function renderEdpGovernance(container, onNavigate, initialTab = "controls") {
  let activeTab = initialTab;
  let pillarFilter = "";
  let areaFilter = "";
  let data = await apiGet("/api/edp-governance");

  const reload = async () => {
    data = await apiGet("/api/edp-governance");
    draw();
  };

  const openNewGovControlModal = () => {
    openModal({
      title: "Add EDP Governance Control",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field full">
            <label>Control Title</label>
            <input class="input" id="gc-title" placeholder="e.g., Data Product Depreciation & Consumer Notice Gate" />
          </div>
          <div class="form-field full">
            <label>Control Objective</label>
            <textarea class="textarea" id="gc-obj" placeholder="Describe the EDP governance mandate enforced by this control..."></textarea>
          </div>
          <div class="form-field">
            <label>Governance Pillar (ISO 38505-1 / DAMA)</label>
            <select class="select" id="gc-pillar">
              ${data.pillars.map((p) => `<option value="${esc(p)}">${esc(p)}</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>EDP Area (A01–A10)</label>
            <select class="select" id="gc-area">
              ${EDP_AREAS.map((a) => `<option value="${a}">${a}</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Control Nature</label>
            <select class="select" id="gc-nature">
              <option value="preventive">Preventive</option>
              <option value="directive">Directive</option>
              <option value="detective">Detective</option>
              <option value="corrective">Corrective</option>
            </select>
          </div>
          <div class="form-field">
            <label>Automation Level</label>
            <select class="select" id="gc-auto">
              <option value="automated">Automated</option>
              <option value="semi-automated" selected>Semi-Automated</option>
              <option value="manual">Manual</option>
            </select>
          </div>
          <div class="form-field">
            <label>Accountable Owner</label>
            <input class="input" id="gc-owner" value="Elena Vance" />
          </div>
          <div class="form-field">
            <label>Review / Test Frequency</label>
            <input class="input" id="gc-freq" value="Quarterly" />
          </div>
          <div class="form-field">
            <label>Map to Obligation</label>
            <select class="select" id="gc-obl">
              <option value="">— Select Obligation —</option>
              ${data.all_obligations.map((o) => `<option value="${esc(o.id)}">${esc(o.id)} — ${esc(o.title.slice(0, 44))}</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Governance Standard &amp; Clause</label>
            <input class="input" id="gc-fw" placeholder="e.g., ISO/IEC 38505-1:2026 | Clause 6.2" />
          </div>
          <div class="form-field full">
            <label>Verification / Test Procedure</label>
            <input class="input" id="gc-proc" placeholder="How effectiveness and governance compliance are verified..." />
          </div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="gc-cancel">Cancel</button><button class="btn btn-primary" id="gc-save">Create Governance Control</button>`,
      onMount: () => {
        document.getElementById("gc-cancel").onclick = closeModal;
        document.getElementById("gc-save").onclick = async () => {
          const fwRaw = document.getElementById("gc-fw").value.trim();
          const [framework, clauseId] = fwRaw.includes("|")
            ? fwRaw.split("|").map((s) => s.trim())
            : [fwRaw, fwRaw ? "Governance Baseline" : ""];
          const oid = document.getElementById("gc-obl").value;
          try {
            const res = await apiPost("/api/edp-governance/controls", {
              title: document.getElementById("gc-title").value.trim(),
              objective: document.getElementById("gc-obj").value.trim(),
              governance_pillar: document.getElementById("gc-pillar").value,
              platform_area: document.getElementById("gc-area").value,
              nature: document.getElementById("gc-nature").value,
              automation_level: document.getElementById("gc-auto").value,
              owner: document.getElementById("gc-owner").value.trim(),
              frequency: document.getElementById("gc-freq").value.trim(),
              test_procedure: document.getElementById("gc-proc").value.trim(),
              obligation_ids: oid ? [oid] : [],
              framework,
              clause_id: clauseId,
            });
            closeModal();
            toast(`EDP Governance Control ${res.id} created (pending 2nd-line approval).`, "success");
            await reload();
          } catch (err) {
            toast(err.message, "error");
          }
        };
      },
    });
  };

  const openCouncilModal = (council = null) => {
    const isEdit = Boolean(council);
    openModal({
      title: isEdit ? `Edit Council Charter — ${council.code}` : "Create Governance Council Charter",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field">
            <label>Council Code</label>
            <input class="input" id="cc-code" value="${esc(council?.code || "")}" ${isEdit ? "disabled" : ""} placeholder="e.g., DATA-CAB" />
          </div>
          <div class="form-field">
            <label>Council Name</label>
            <input class="input" id="cc-name" value="${esc(council?.name || "")}" placeholder="e.g., EDP Change Advisory Board" />
          </div>
          <div class="form-field">
            <label>Chair</label>
            <input class="input" id="cc-chair" value="${esc(council?.chair || "Elena Vance")}" />
          </div>
          <div class="form-field">
            <label>Cadence</label>
            <input class="input" id="cc-cadence" value="${esc(council?.cadence || "Monthly")}" />
          </div>
          <div class="form-field full">
            <label>EDP Scope</label>
            <input class="input" id="cc-scope" value="${esc(council?.edp_scope || "Enterprise-Wide (A01–A10)")}" />
          </div>
          <div class="form-field full">
            <label>Quorum Rule</label>
            <input class="input" id="cc-quorum" value="${esc(council?.quorum_rule || "Chair + 2nd Line Compliance + >= 2 Domain Owners")}" />
          </div>
          <div class="form-field full">
            <label>Members (comma-separated)</label>
            <input class="input" id="cc-members" value="${esc((council?.members || []).join(", "))}" placeholder="Elena Vance, Marcus Chen, Priya Nair" />
          </div>
          <div class="form-field full">
            <label>Charter Mandate</label>
            <textarea class="textarea" id="cc-mandate">${esc(council?.mandate || "")}</textarea>
          </div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="cc-cancel">Cancel</button><button class="btn btn-primary" id="cc-save">${isEdit ? "Save Charter" : "Create Council"}</button>`,
      onMount: () => {
        document.getElementById("cc-cancel").onclick = closeModal;
        document.getElementById("cc-save").onclick = async () => {
          const payload = {
            code: document.getElementById("cc-code").value.trim(),
            name: document.getElementById("cc-name").value.trim(),
            chair: document.getElementById("cc-chair").value.trim(),
            cadence: document.getElementById("cc-cadence").value.trim(),
            edp_scope: document.getElementById("cc-scope").value.trim(),
            quorum_rule: document.getElementById("cc-quorum").value.trim(),
            members: document.getElementById("cc-members").value.trim(),
            mandate: document.getElementById("cc-mandate").value.trim(),
          };
          try {
            if (isEdit) {
              await apiPost(`/api/edp-governance/councils/${council.id}/update`, payload);
              toast(`Updated council charter ${council.code}.`, "success");
            } else {
              await apiPost("/api/edp-governance/councils", payload);
              toast(`Created governance council ${payload.code}.`, "success");
            }
            closeModal();
            await reload();
          } catch (err) {
            toast(err.message, "error");
          }
        };
      },
    });
  };

  const openDomainModal = (dom) => {
    openModal({
      title: `Domain Stewardship & Attestation — ${dom.domain_name}`,
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field">
            <label>Executive Sponsor</label>
            <input class="input" id="dm-sponsor" value="${esc(dom.executive_sponsor)}" />
          </div>
          <div class="form-field">
            <label>1st-Line Data Owner</label>
            <input class="input" id="dm-owner" value="${esc(dom.data_owner)}" />
          </div>
          <div class="form-field">
            <label>Data Steward</label>
            <input class="input" id="dm-steward" value="${esc(dom.data_steward)}" />
          </div>
          <div class="form-field">
            <label>2nd-Line Compliance Liaison</label>
            <input class="input" id="dm-liaison" value="${esc(dom.compliance_liaison)}" />
          </div>
          <div class="form-field">
            <label>Certification Status</label>
            <select class="select" id="dm-cert">
              <option value="certified" ${dom.certification_status === "certified" ? "selected" : ""}>Certified</option>
              <option value="provisional" ${dom.certification_status === "provisional" ? "selected" : ""}>Provisional</option>
              <option value="at_risk" ${dom.certification_status === "at_risk" ? "selected" : ""}>At Risk</option>
            </select>
          </div>
          <div class="form-field">
            <label>Stewardship SLA (Hours)</label>
            <input class="input" id="dm-sla" type="number" min="1" value="${esc(dom.stewardship_sla_hours)}" />
          </div>
          <div class="form-field full">
            <label>EDP Areas Covered</label>
            <input class="input" id="dm-areas" value="${esc(dom.edp_areas)}" />
          </div>
          <div class="form-field full">
            <label>Governance Notes</label>
            <textarea class="textarea" id="dm-notes">${esc(dom.notes || "")}</textarea>
          </div>
          <div class="form-field full">
            <label class="adm-check-item">
              <input type="checkbox" id="dm-attest" checked />
              <span>Record fresh Domain Governance Attestation timestamp now</span>
            </label>
          </div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="dm-cancel">Cancel</button><button class="btn btn-primary" id="dm-save">Save Stewardship</button>`,
      onMount: () => {
        document.getElementById("dm-cancel").onclick = closeModal;
        document.getElementById("dm-save").onclick = async () => {
          try {
            await apiPost(`/api/edp-governance/domains/${dom.id}/update`, {
              executive_sponsor: document.getElementById("dm-sponsor").value.trim(),
              data_owner: document.getElementById("dm-owner").value.trim(),
              data_steward: document.getElementById("dm-steward").value.trim(),
              compliance_liaison: document.getElementById("dm-liaison").value.trim(),
              certification_status: document.getElementById("dm-cert").value,
              stewardship_sla_hours: Number(document.getElementById("dm-sla").value) || 24,
              edp_areas: document.getElementById("dm-areas").value.trim(),
              notes: document.getElementById("dm-notes").value.trim(),
              attest_now: document.getElementById("dm-attest").checked,
            });
            closeModal();
            toast(`Updated stewardship for ${dom.domain_name}.`, "success");
            await reload();
          } catch (err) {
            toast(err.message, "error");
          }
        };
      },
    });
  };

  const openDecisionModal = () => {
    openModal({
      title: "Record Governance Council Decision",
      bodyHtml: `
        <div class="form-grid">
          <div class="form-field">
            <label>Governance Council</label>
            <select class="select" id="dc-council">
              ${data.councils.map((c) => `<option value="${esc(c.id)}">${esc(c.code)} — ${esc(c.name)}</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Decision Type</label>
            <select class="select" id="dc-type">
              <option value="Policy Charter">Policy Charter</option>
              <option value="Standard Approval">Standard Approval</option>
              <option value="Domain Certification">Domain Certification</option>
              <option value="AI Model Gate">AI Model Gate</option>
              <option value="Architecture Exception">Architecture Exception</option>
            </select>
          </div>
          <div class="form-field full">
            <label>Decision Title</label>
            <input class="input" id="dc-title" placeholder="e.g., Approve Q1 Data Product Contract Standard v2.0" />
          </div>
          <div class="form-field">
            <label>EDP Area</label>
            <select class="select" id="dc-area">
              ${EDP_AREAS.map((a) => `<option value="${a}">${a}</option>`).join("")}
            </select>
          </div>
          <div class="form-field">
            <label>Status</label>
            <select class="select" id="dc-status">
              <option value="approved">Approved</option>
              <option value="in_review">In Review</option>
              <option value="deferred">Deferred</option>
            </select>
          </div>
          <div class="form-field">
            <label>Accountable Owner</label>
            <input class="input" id="dc-owner" value="Elena Vance" />
          </div>
          <div class="form-field">
            <label>Effective Date</label>
            <input class="input" id="dc-date" value="${new Date().toISOString().slice(0, 10)}" />
          </div>
          <div class="form-field full">
            <label>Rationale &amp; Conditions</label>
            <textarea class="textarea" id="dc-rat" placeholder="Summarize quorum vote, conditions, and linked EDP policies..."></textarea>
          </div>
        </div>
      `,
      footerHtml: `<button class="btn btn-secondary" id="dc-cancel">Cancel</button><button class="btn btn-primary" id="dc-save">Record Decision</button>`,
      onMount: () => {
        document.getElementById("dc-cancel").onclick = closeModal;
        document.getElementById("dc-save").onclick = async () => {
          try {
            const res = await apiPost("/api/edp-governance/decisions", {
              council_id: document.getElementById("dc-council").value,
              decision_type: document.getElementById("dc-type").value,
              title: document.getElementById("dc-title").value.trim(),
              edp_area: document.getElementById("dc-area").value,
              status: document.getElementById("dc-status").value,
              owner: document.getElementById("dc-owner").value.trim(),
              effective_date: document.getElementById("dc-date").value.trim(),
              rationale: document.getElementById("dc-rat").value.trim(),
            });
            closeModal();
            toast(`Recorded governance decision ${res.id}.`, "success");
            await reload();
          } catch (err) {
            toast(err.message, "error");
          }
        };
      },
    });
  };

  const draw = () => {
    const s = data.summary;
    const filteredControls = data.governance_controls.filter((c) => {
      if (pillarFilter && c.governance_pillar !== pillarFilter) return false;
      if (areaFilter && c.platform_area !== areaFilter) return false;
      return true;
    });

    container.innerHTML = `
      <div class="page-header">
        <div class="page-title-wrap">
          <div class="page-eyebrow">EDP Data Governance · ISO/IEC 38505-1:2026 (Evaluate · Direct · Monitor) &amp; DAMA-DMBOK</div>
          <h1 class="page-title">Enterprise Data Platform Governance &amp; Controls</h1>
          <p class="page-subtitle">Govern the Enterprise Data Platform across A01–A10 through dedicated EDP Governance Controls, executive councils, domain stewardship accountability, and auditable board decisions.</p>
        </div>
        <div class="page-actions">
          <button class="btn btn-secondary" id="btn-new-decision">+ Record Decision</button>
          <button class="btn btn-primary" id="btn-new-gov-ctl">+ Add Governance Control</button>
        </div>
      </div>

      <!-- 4 Governance KPI Cards -->
      <div class="grid-4" style="margin-bottom:14px;">
        <button class="kpi-card ${activeTab === "controls" ? "active" : ""}" data-tab-jump="controls" style="text-align:left;cursor:pointer;">
          <div class="kpi-top">
            <span class="kpi-label">EDP Governance Controls</span>
            <span class="badge badge-emerald tnum">${s.governance_controls_effective_pct}% effective</span>
          </div>
          <div class="kpi-value tnum">${s.governance_controls_effective}<span style="font-size:15px;color:#64748B;font-weight:500;"> / ${s.governance_controls_total}</span></div>
          <div class="kpi-foot">${s.governance_controls_automated_pct}% automated or semi-automated</div>
        </button>

        <button class="kpi-card ${activeTab === "councils" ? "active" : ""}" data-tab-jump="councils" style="text-align:left;cursor:pointer;">
          <div class="kpi-top">
            <span class="kpi-label">Governance Councils</span>
            <span class="badge badge-blue">${s.decisions_total} decisions</span>
          </div>
          <div class="kpi-value tnum">${s.councils_active}<span style="font-size:15px;color:#64748B;font-weight:500;"> / ${s.councils_total}</span></div>
          <div class="kpi-foot">EDGC, AI Board, ARB &amp; Stewardship Guild</div>
        </button>

        <button class="kpi-card ${activeTab === "domains" ? "active" : ""}" data-tab-jump="domains" style="text-align:left;cursor:pointer;">
          <div class="kpi-top">
            <span class="kpi-label">Governed Data Domains</span>
            <span class="badge ${s.domains_at_risk > 0 ? "badge-rose" : "badge-emerald"}">${s.domains_at_risk > 0 ? `${s.domains_at_risk} at risk` : "All certified"}</span>
          </div>
          <div class="kpi-value tnum">${s.domains_certified}<span style="font-size:15px;color:#64748B;font-weight:500;"> / ${s.domains_total}</span></div>
          <div class="kpi-foot">${s.unassigned_assets} unassigned catalog asset(s)</div>
        </button>

        <button class="kpi-card ${activeTab === "decisions" ? "active" : ""}" data-tab-jump="decisions" style="text-align:left;cursor:pointer;">
          <div class="kpi-top">
            <span class="kpi-label">ISO 38505-1 EDM Pillars</span>
            <span class="badge badge-indigo">A01–A10</span>
          </div>
          <div class="kpi-value tnum">${s.pillars_covered}<span style="font-size:15px;color:#64748B;font-weight:500;"> / ${s.pillars_total}</span></div>
          <div class="kpi-foot">Evaluate, Direct, Monitor &amp; Stewardship</div>
        </button>
      </div>

      <!-- 4 Tabs -->
      <div class="tabs">
        <button class="tab-btn ${activeTab === "controls" ? "active" : ""}" data-tab="controls">1. EDP Governance Controls (${data.governance_controls.length})</button>
        <button class="tab-btn ${activeTab === "councils" ? "active" : ""}" data-tab="councils">2. Councils &amp; Charters (${data.councils.length})</button>
        <button class="tab-btn ${activeTab === "domains" ? "active" : ""}" data-tab="domains">3. Domain Stewardship (${data.domains.length})</button>
        <button class="tab-btn ${activeTab === "decisions" ? "active" : ""}" data-tab="decisions">4. Board Decisions (${data.decisions.length})</button>
      </div>

      ${activeTab === "controls" ? `
        <div class="card">
          <div class="card-header" style="flex-wrap:wrap;gap:10px;">
            <div>
              <h2 class="card-title">EDP Governance Controls Catalog (${filteredControls.length} of ${data.governance_controls.length})</h2>
              <p class="card-desc">Preventive, directive, and detective governance controls synced directly with the Unified Control Framework and M15 Audit Trail.</p>
            </div>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
              <select class="select" id="flt-gov-pillar" style="width:170px;">
                <option value="">All Governance Pillars</option>
                ${data.pillars.map((p) => `<option value="${esc(p)}" ${pillarFilter === p ? "selected" : ""}>${esc(p)}</option>`).join("")}
              </select>
              <select class="select" id="flt-gov-area" style="width:130px;">
                <option value="">All EDP Areas</option>
                ${EDP_AREAS.map((a) => `<option value="${a}" ${areaFilter === a ? "selected" : ""}>${a}</option>`).join("")}
              </select>
              <button class="btn btn-secondary btn-xs" id="btn-view-all-ctls">Open Full Control Library →</button>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Control &amp; Governance Objective</th>
                  <th>Pillar &amp; EDP Area</th>
                  <th>Mapped Obligations &amp; Standards</th>
                  <th>Owner &amp; Cadence</th>
                  <th>Status &amp; Health</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                ${filteredControls.map((c) => `
                  <tr>
                    <td style="max-width:320px;">
                      <span class="mono text-blue" style="font-weight:700;">${esc(c.id)}</span>
                      <span class="mono muted">v${esc(c.version)}</span>
                      <span class="cell-title">${esc(c.title)}</span>
                      <span class="cell-sub">${esc(c.objective)}</span>
                    </td>
                    <td>
                      <span class="badge badge-indigo">${esc(c.governance_pillar || "Governance")}</span>
                      <span class="badge badge-slate" style="margin-left:4px;">${esc(c.platform_area)}</span>
                      <div style="margin-top:5px;font-size:12px;text-transform:capitalize;">${esc(c.nature)} · <strong>${esc(c.automation_level)}</strong></div>
                    </td>
                    <td style="max-width:250px;">
                      <div style="margin-bottom:4px;">
                        ${c.mapped_obligations.length
                          ? c.mapped_obligations.map((m) => `<span class="badge badge-blue mono" style="margin:0 4px 4px 0;" title="${esc(m.obligation_title)}">${esc(m.obligation_id)}</span>`).join("")
                          : `<span class="badge badge-amber">Unmapped</span>`}
                      </div>
                      ${c.framework_refs.map((r) => `<div style="font-size:11px;color:#64748B;">${esc(r.framework)} · ${esc(r.clause_id)}</div>`).join("")}
                    </td>
                    <td>
                      <div><strong>${esc(c.owner)}</strong></div>
                      <span class="cell-sub">${esc(c.frequency)} · ${c.last_tested_at ? fmtDateTime(c.last_tested_at) : "Not yet tested"}</span>
                    </td>
                    <td>
                      <div style="margin-bottom:5px;">${statusBadge(c.status)}</div>
                      <div>${statusBadge(c.effectiveness)}</div>
                    </td>
                    <td>
                      <div style="display:flex;flex-direction:column;gap:5px;">
                        <button class="btn btn-secondary btn-xs" data-test-ctl="${esc(c.id)}">Run Test</button>
                        ${c.status !== "active" ? `<button class="btn btn-emerald-soft btn-xs" data-approve-ctl="${esc(c.id)}">Approve (2nd Line)</button>` : ""}
                      </div>
                    </td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : ""}

      ${activeTab === "councils" ? `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">EDP Governance Councils &amp; Charters (${data.councils.length})</h2>
              <p class="card-desc">Decision-making bodies governing enterprise data standards, AI use-case approvals, architecture patterns, and stewardship.</p>
            </div>
            <button class="btn btn-primary btn-xs" id="btn-new-council">+ New Council</button>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Council &amp; Mandate</th>
                  <th>Chair &amp; Cadence</th>
                  <th>EDP Scope &amp; Quorum</th>
                  <th>Members</th>
                  <th>Decisions</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                ${data.councils.map((c) => `
                  <tr>
                    <td style="max-width:300px;">
                      <span class="mono text-blue" style="font-weight:700;">${esc(c.code)}</span>
                      <span class="cell-title">${esc(c.name)}</span>
                      <span class="cell-sub">${esc(c.mandate)}</span>
                    </td>
                    <td>
                      <div><strong>${esc(c.chair)}</strong></div>
                      <span class="cell-sub">${esc(c.cadence)}</span>
                    </td>
                    <td style="max-width:220px;">
                      <span class="badge badge-slate">${esc(c.edp_scope)}</span>
                      <span class="cell-sub" style="display:block;margin-top:4px;">${esc(c.quorum_rule)}</span>
                    </td>
                    <td style="max-width:220px;">
                      <div style="display:flex;flex-wrap:wrap;gap:4px;">
                        ${c.members.map((m) => `<span class="badge badge-slate">${esc(m)}</span>`).join("")}
                      </div>
                    </td>
                    <td>
                      <span class="badge badge-blue tnum">${c.decisions_count} logged</span>
                      <span class="cell-sub" style="display:block;margin-top:4px;">Next: ${c.next_session_at ? fmtDate(c.next_session_at) : "TBD"}</span>
                    </td>
                    <td>
                      <button class="btn btn-secondary btn-xs" data-edit-council="${esc(c.id)}">Edit Charter</button>
                    </td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : ""}

      ${activeTab === "domains" ? `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Data Domain Ownership &amp; Stewardship Matrix (${data.domains.length})</h2>
              <p class="card-desc">Live alignment of Executive Sponsors, 1st-Line Data Owners, Data Stewards, and 2nd-Line Compliance Liaisons against cataloged EDP assets.</p>
            </div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Domain &amp; EDP Areas</th>
                  <th>Accountability (Owner / Steward)</th>
                  <th>Catalog Assets &amp; DQ</th>
                  <th>Stewardship SLA</th>
                  <th>Certification</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                ${data.domains.map((d) => `
                  <tr>
                    <td style="max-width:260px;">
                      <span class="cell-title">${esc(d.domain_name)}</span>
                      <span class="badge badge-slate" style="margin-top:3px;">${esc(d.edp_areas)}</span>
                      <span class="cell-sub" style="display:block;margin-top:4px;">${esc(d.notes)}</span>
                    </td>
                    <td>
                      <div><strong>Owner:</strong> <span class="${d.data_owner === "Unassigned" ? "text-rose" : ""}">${esc(d.data_owner)}</span></div>
                      <div style="font-size:12px;"><strong>Steward:</strong> <span class="${d.data_steward === "Unassigned" ? "text-rose" : ""}">${esc(d.data_steward)}</span></div>
                      <span class="cell-sub">Sponsor: ${esc(d.executive_sponsor)} · 2nd Line: ${esc(d.compliance_liaison)}</span>
                    </td>
                    <td>
                      <div class="tnum"><strong>${d.asset_count}</strong> asset(s) · DQ <strong>${fmtQuality(d.avg_dq_score)}</strong></div>
                      ${d.unassigned_assets > 0
                        ? `<span class="badge badge-rose" style="margin-top:4px;">${d.unassigned_assets} unassigned asset</span>`
                        : `<span class="cell-sub">${d.registered_assets}/${d.asset_count} registered · ${d.data_products_count} data products</span>`}
                    </td>
                    <td>
                      <span class="badge badge-slate tnum">${d.stewardship_sla_hours}h SLA</span>
                      <span class="cell-sub" style="display:block;margin-top:4px;">Attested: ${d.last_attested_at ? fmtDate(d.last_attested_at) : "Pending"}</span>
                    </td>
                    <td>${CERT_BADGE[d.certification_status] || statusBadge(d.certification_status)}</td>
                    <td>
                      <button class="btn btn-secondary btn-xs" data-edit-domain="${esc(d.id)}">Edit / Attest</button>
                    </td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : ""}

      ${activeTab === "decisions" ? `
        <div class="card">
          <div class="card-header">
            <div>
              <h2 class="card-title">Governance Council Decisions &amp; Ratifications (${data.decisions.length})</h2>
              <p class="card-desc">Auditable register of charter adoptions, AI model gate approvals, architecture locks, and domain certifications.</p>
            </div>
            <button class="btn btn-primary btn-xs" id="btn-new-decision-inline">+ Record Decision</button>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Decision &amp; Rationale</th>
                  <th>Council</th>
                  <th>Type &amp; Area</th>
                  <th>Owner &amp; Effective</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                ${data.decisions.map((dec) => `
                  <tr>
                    <td style="max-width:360px;">
                      <span class="mono text-blue" style="font-weight:700;">${esc(dec.id)}</span>
                      <span class="cell-title">${esc(dec.title)}</span>
                      <span class="cell-sub">${esc(dec.rationale)}</span>
                    </td>
                    <td>
                      <span class="badge badge-blue mono">${esc(dec.council_code)}</span>
                      <span class="cell-sub" style="display:block;margin-top:3px;">${esc(dec.council_name)}</span>
                    </td>
                    <td>
                      <div>${esc(dec.decision_type)}</div>
                      <span class="badge badge-slate" style="margin-top:4px;">${esc(dec.edp_area)}</span>
                    </td>
                    <td>
                      <div>${esc(dec.owner)}</div>
                      <span class="cell-sub">${esc(dec.effective_date)}</span>
                    </td>
                    <td>${DECISION_BADGE[dec.status] || statusBadge(dec.status)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>
      ` : ""}
    `;

    // Wire tab switching & KPI jumps
    container.querySelectorAll("[data-tab], [data-tab-jump]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tab = btn.dataset.tab || btn.dataset.tabJump;
        if (tab === activeTab) return;
        if (TAB_ROUTES[tab]) {
          onNavigate(TAB_ROUTES[tab]); // Keeps the menu and breadcrumbs on the same page as the tab.
          return;
        }
        activeTab = tab;
        draw();
      });
    });

    // Wire filters
    document.getElementById("flt-gov-pillar")?.addEventListener("change", (e) => {
      pillarFilter = e.target.value;
      draw();
    });
    document.getElementById("flt-gov-area")?.addEventListener("change", (e) => {
      areaFilter = e.target.value;
      draw();
    });
    document.getElementById("btn-view-all-ctls")?.addEventListener("click", () => {
      if (onNavigate) onNavigate("controls");
    });

    // Wire primary buttons
    document.getElementById("btn-new-gov-ctl")?.addEventListener("click", openNewGovControlModal);
    document.getElementById("btn-new-decision")?.addEventListener("click", openDecisionModal);
    document.getElementById("btn-new-decision-inline")?.addEventListener("click", openDecisionModal);
    document.getElementById("btn-new-council")?.addEventListener("click", () => openCouncilModal(null));

    // Wire control approval & test execution
    container.querySelectorAll("[data-approve-ctl]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const cid = btn.dataset.approveCtl;
        try {
          const res = await apiPost(`/api/controls/${cid}/approve`, {});
          toast(`Governance control ${cid} approved by ${res.approved_by}.`, "success");
          await reload();
        } catch (err) {
          toast(err.message, "error");
        }
      });
    });
    container.querySelectorAll("[data-test-ctl]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const control = data.governance_controls.find((c) => c.id === btn.dataset.testCtl);
        if (control) openControlTestModal({ controls: [control], testType: "separate", onDone: reload });
      });
    });

    // Wire council & domain edit buttons
    container.querySelectorAll("[data-edit-council]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const c = data.councils.find((x) => x.id === btn.dataset.editCouncil);
        if (c) openCouncilModal(c);
      });
    });
    container.querySelectorAll("[data-edit-domain]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const d = data.domains.find((x) => x.id === btn.dataset.editDomain);
        if (d) openDomainModal(d);
      });
    });
  };

  draw();
}
