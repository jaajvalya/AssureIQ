/** Global ⌘K cross-entity compliance search component. */
import { apiGet } from "../core/api.js";
import { esc } from "../core/formatters.js";

export function initGlobalSearch(onNavigate) {
  const input = document.getElementById("global-search");
  const dd = document.getElementById("search-dropdown");
  if (!input || !dd) return;
  let timer = null;

  input.addEventListener("input", () => {
    clearTimeout(timer);
    const q = input.value.trim();
    if (!q) {
      dd.classList.add("hidden");
      dd.innerHTML = "";
      return;
    }
    timer = setTimeout(async () => {
      const res = await apiGet(`/api/search?q=${encodeURIComponent(q)}`);
      if (!res.results.length) {
        dd.innerHTML = `<div style="padding:12px;font-size:12.5px;color:#64748B;">No matching compliance records for "${esc(q)}"</div>`;
      } else {
        dd.innerHTML = res.results
          .map(
            (r) => `
          <div class="search-result-item" data-goto="${esc(r.route)}">
            <div style="min-width:0;">
              <div style="font-size:13px;font-weight:600;color:#0F172A;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(r.title)}</div>
              <div style="font-size:11.5px;color:#64748B;">${esc(r.id)} · ${esc(r.subtitle)}</div>
            </div>
            <span class="badge badge-blue">${esc(r.type)}</span>
          </div>
        `
          )
          .join("");
        dd.querySelectorAll("[data-goto]").forEach((el) => {
          el.addEventListener("click", () => {
            dd.classList.add("hidden");
            input.value = "";
            onNavigate(el.dataset.goto);
          });
        });
      }
      dd.classList.remove("hidden");
    }, 160);
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".search-box")) dd.classList.add("hidden");
  });

  document.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      input.focus();
    }
    if (e.key === "Escape") dd.classList.add("hidden");
  });
}
