/** Breadcrumbs under the top bar, built from the same menu list as the sidebar. */
import { esc } from "../core/formatters.js";
import { NAV_GROUPS, NAV_PLATFORM, NAV_TOP } from "./sidebar.js";

/** The path to a page as [label, route]. A menu such as Audit opens its first page. */
function trailTo(route) {
  const home = NAV_TOP[0];
  const trail = [[home.label, home.id]];
  if (route === home.id) return trail;
  const group = NAV_GROUPS.find((g) => g.items.some((it) => it.id === route));
  if (group) trail.push([group.label, group.items[0].id]);
  const page = [...NAV_TOP, ...NAV_PLATFORM, ...(group?.items ?? [])].find((it) => it.id === route);
  if (page) trail.push([page.label, page.id]);
  return trail;
}

export function renderBreadcrumbs(route, onNavigate) {
  const nav = document.getElementById("breadcrumbs");
  if (!nav) return;
  const trail = trailTo(route);
  nav.innerHTML = `<ol>${trail.map(([label, target], i) => `
    <li>${i === trail.length - 1
      ? `<span aria-current="page">${esc(label)}</span>`
      : `<button type="button" data-crumb="${esc(target)}">${esc(label)}</button>`}</li>`).join("")}</ol>`;
  nav.querySelectorAll("[data-crumb]").forEach((btn) => btn.addEventListener("click", () => onNavigate(btn.dataset.crumb)));
}
