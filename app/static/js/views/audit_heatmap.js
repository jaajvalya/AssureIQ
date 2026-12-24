/** Audit heatmap: where problems are concentrated across the EDP areas. */
import { apiGet } from "../core/api.js";
import { esc } from "../core/formatters.js";
import { HEAT_TONES, heatGrid } from "../components/audit_parts.js";
import { closeModal, openModal } from "../components/modal.js";

const PAGES = { controls: "controls", findings: "audit-findings", issues: "issues", evidence: "evidence", risks: "risks", measures: "monitoring" };
const plain = (text) => String(text).replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());

function openCell(area, column, navigate) {
  openModal({
    title: `${area.code || area.name}: ${column.name}`,
    bodyHtml: `
      <table class="data-table"><tbody>${area.cells[column.key].items.map((r) => `
        <tr>
          <td style="width:18px;"><span class="heat-key heat-${HEAT_TONES[r.tone]}" title="${r.tone}"></span></td>
          <td><span class="mono text-blue">${esc(r.id)}</span><span class="cell-title">${esc(r.title)}</span></td>
          <td style="white-space:nowrap;">${esc(plain(r.detail))}</td>
        </tr>`).join("")}</tbody></table>`,
    footerHtml: `<button class="btn btn-primary" id="heat-open">Open ${esc(column.name)}</button>`,
    onMount: () => {
      document.getElementById("heat-open").onclick = () => {
        closeModal();
        navigate(PAGES[column.key]);
      };
    },
  });
}

export async function renderAuditHeatmap(container, navigate) {
  const data = await apiGet("/api/audit/heatmap");
  container.innerHTML = `
    <div class="page-header">
      <div class="page-title-wrap">
        <div class="page-eyebrow">Audit</div>
        <h1 class="page-title">Heatmap</h1>
        <p class="page-subtitle">Each cell takes the colour of its worst record and shows how many need attention. Select a cell to see them.</p>
      </div>
    </div>
    <div class="card" style="margin-bottom:14px;"><div class="card-body">${heatGrid(data, true)}</div></div>
    <div class="card">
      <div class="card-header"><h2 class="card-title">What the colours mean</h2></div>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th></th><th><span class="heat-key heat-rose"></span> Red</th><th><span class="heat-key heat-amber"></span> Amber</th></tr></thead>
        <tbody>${data.columns.map((c) => `<tr><td><strong>${esc(c.name)}</strong></td><td>${esc(c.red)}</td><td>${esc(c.amber)}</td></tr>`).join("")}</tbody>
      </table></div>
      <div class="card-body muted" style="font-size:12px;"><span class="heat-key heat-emerald"></span> Green: nothing needs attention. A dash means there are no records.</div>
    </div>
  `;
  container.querySelectorAll("[data-column]").forEach((btn) => btn.addEventListener("click", () => openCell(
    data.areas.find((a) => a.code === btn.dataset.area), data.columns.find((c) => c.key === btn.dataset.column), navigate)));
}
