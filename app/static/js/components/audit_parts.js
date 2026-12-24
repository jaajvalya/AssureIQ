/** Pieces shared by the audit pages: form fields, the heat grid and labels. */
import { esc } from "../core/formatters.js";
import { closeModal } from "./modal.js";

export const byId = (id) => document.getElementById(id);

export const RATINGS = { satisfactory: "Satisfactory", needs_improvement: "Needs improvement", unsatisfactory: "Unsatisfactory" };
export const HEAT_TONES = { red: "rose", amber: "amber", green: "emerald" };

export const options = (entries, selected) =>
  entries.map(([value, label]) => `<option value="${esc(value)}" ${String(value) === String(selected ?? "") ? "selected" : ""}>${esc(label)}</option>`).join("");

export const inputField = (id, label, value = "", attrs = "", cls = "") =>
  `<div class="form-field ${cls}"><label for="${id}">${esc(label)}</label><input class="input" id="${id}" value="${esc(value ?? "")}" ${attrs} /></div>`;

export const textArea = (id, label, value = "") =>
  `<div class="form-field full"><label for="${id}">${esc(label)}</label><textarea class="textarea" id="${id}">${esc(value ?? "")}</textarea></div>`;

export const selectField = (id, label, entries, selected, cls = "") =>
  `<div class="form-field ${cls}"><label for="${id}">${esc(label)}</label><select class="select" id="${id}">${options(entries, selected)}</select></div>`;

export const peopleList = (id, people) => `<datalist id="${id}">${people.map((p) => `<option value="${esc(p)}"></option>`).join("")}</datalist>`;

export const formFooter = (label) =>
  `<button class="btn btn-secondary" id="au-cancel">Cancel</button><button class="btn btn-primary" id="au-save">${esc(label)}</button>`;

/** Wire the modal buttons; the form stays open when the server refuses the change. */
export function wireForm(send, done) {
  byId("au-cancel").onclick = closeModal;
  byId("au-save").onclick = async () => {
    const save = byId("au-save");
    save.disabled = true;
    let result;
    try {
      result = await send();
    } catch {
      save.disabled = false; // The reason is already shown as a message.
      return;
    }
    closeModal();
    done(result);
  };
}

/** EDP areas down the side, kinds of record along the top. Cells are buttons when the records can be opened. */
export function heatGrid(heatmap, canOpen = false) {
  const cell = (area, column) => {
    const c = area.cells[column.key];
    if (!c.total) return `<td class="heat-cell heat-none" title="No records">–</td>`;
    const text = c.attention ? `${c.attention} of ${c.total}` : `${c.total} OK`;
    return `<td class="heat-cell heat-${HEAT_TONES[c.tone]}">${canOpen
      ? `<button type="button" data-area="${esc(area.code)}" data-column="${esc(column.key)}" aria-label="${esc(`${area.code || area.name}, ${column.name}: ${text}, ${c.tone}`)}">${text}</button>`
      : text}</td>`;
  };
  return `
    <div class="table-wrap"><table class="heat-grid">
      <thead><tr><th>EDP area</th>${heatmap.columns.map((c) => `<th>${esc(c.name)}</th>`).join("")}</tr></thead>
      <tbody>${heatmap.areas.map((a) => `
        <tr><th scope="row"><span class="mono text-blue">${esc(a.code)}</span> ${esc(a.name)}</th>${heatmap.columns.map((c) => cell(a, c)).join("")}</tr>`).join("")
        || `<tr><td colspan="${heatmap.columns.length + 1}" class="muted">Nothing has been recorded yet.</td></tr>`}</tbody>
    </table></div>
  `;
}
