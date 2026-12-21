/** Reusable modal dialog controller. */
import { esc } from "../core/formatters.js";

const backdrop = () => document.getElementById("modal-backdrop");
const card = () => document.getElementById("modal-card");

export function closeModal() {
  backdrop()?.classList.add("hidden");
  if (card()) card().innerHTML = "";
}

export function openModal({ title, bodyHtml, footerHtml = "", onMount = null }) {
  const b = backdrop();
  const c = card();
  if (!b || !c) return;
  c.innerHTML = `
    <div class="modal-header">
      <h3 class="modal-title">${esc(title)}</h3>
      <button class="btn btn-secondary btn-xs" id="modal-close-btn" aria-label="Close">Close</button>
    </div>
    <div class="modal-body">${bodyHtml}</div>
    ${footerHtml ? `<div class="modal-footer">${footerHtml}</div>` : ""}
  `;
  b.classList.remove("hidden");
  document.getElementById("modal-close-btn")?.addEventListener("click", closeModal);
  b.onclick = (e) => {
    if (e.target === b) closeModal();
  };
  if (onMount) onMount(c);
}
