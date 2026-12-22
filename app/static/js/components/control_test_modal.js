/** Shared dialog for recording a control test result (FR-018..020). */
import { apiPost } from "../core/api.js";
import { esc } from "../core/formatters.js";
import { closeModal, openModal } from "./modal.js";
import { toast } from "./toast.js";

export function openControlTestModal({ controls, testType = "ongoing", onDone }) {
  openModal({
    title: "Execute CCM or Periodic Control Evaluation (FR-018..020)",
    bodyHtml: `
      <p class="muted" style="margin-top:0;">Selecting <strong>Deficient</strong> automatically logs a remediation issue in M09 and updates control health (UAT-09).</p>
      <div class="form-grid">
        <div class="form-field full">
          <label>Control to Evaluate</label>
          <select class="select" id="ct-ctl">${controls.map((c) => `<option value="${esc(c.id)}">${esc(c.id)} — ${esc(c.title)}</option>`).join("")}</select>
        </div>
        <div class="form-field">
          <label>Evaluation Type</label>
          <select class="select" id="ct-type"><option value="ongoing">Ongoing (Automated CCM)</option><option value="separate">Separate (Periodic Evaluation)</option></select>
        </div>
        <div class="form-field">
          <label>Test Outcome</label>
          <select class="select" id="ct-res"><option value="">Select the outcome…</option><option value="effective">Effective (Pass)</option><option value="warning">Warning (Partial)</option><option value="deficient">Deficient (Fail → Auto-Raise Issue)</option></select>
        </div>
        <div class="form-field full">
          <label>Evaluation Findings / Telemetry Notes</label>
          <textarea class="textarea" id="ct-sum" placeholder="Describe automated scan telemetry or sample test observations..."></textarea>
        </div>
      </div>
    `,
    footerHtml: `<button class="btn btn-secondary" id="ct-cancel">Cancel</button><button class="btn btn-primary" id="ct-run">Execute &amp; Store Evidence</button>`,
    onMount: () => {
      document.getElementById("ct-type").value = testType;
      document.getElementById("ct-cancel").onclick = closeModal;
      const runBtn = document.getElementById("ct-run");
      runBtn.onclick = async () => {
        const result = document.getElementById("ct-res").value;
        const summary = document.getElementById("ct-sum").value.trim();
        if (!result || !summary) {
          toast("Choose an outcome and describe what you found.", "warning");
          return;
        }
        runBtn.disabled = true;
        let res;
        try {
          res = await apiPost(`/api/controls/${document.getElementById("ct-ctl").value}/run-test`, {
            test_type: document.getElementById("ct-type").value,
            result,
            summary,
          });
        } catch {
          runBtn.disabled = false; // apiPost has already shown the error.
          return;
        }
        closeModal();
        toast(`Test ${res.test_id} (${res.result.toUpperCase()}) logged with Evidence ${res.evidence_id}${res.created_issue_id ? ` & auto-raised Issue ${res.created_issue_id}` : ""}.`, res.result === "deficient" ? "warning" : "success");
        await onDone();
      };
    },
  });
}
