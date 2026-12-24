/** Breadcrumbs under the top bar, built from the same menu list as the sidebar. */
import { esc } from "../core/formatters.js";
import { starButton } from "./favourites.js";
import { NAV_GROUPS, NAV_PLATFORM, NAV_TOP, pagesIn } from "./sidebar.js";

/** The path to a page as [label, route]. A menu such as Audit, or a group inside it, opens its first page. */
function trailTo(route) {
  const home = NAV_TOP[0];
  const trail = [[home.label, home.id]];
  if (route === home.id) return trail;
  const group = NAV_GROUPS.find((g) => pagesIn(g).some((it) => it.id === route));
  if (group) {
    const section = group.sections.find((sec) => sec.items.some((it) => it.id === route));
    trail.push([group.label, pagesIn(group)[0].id], [section.label, section.items[0].id]);
  }
  const page = [...NAV_TOP, ...NAV_PLATFORM, ...(group ? pagesIn(group) : [])].find((it) => it.id === route);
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
      : `<button type="button" data-crumb="${esc(target)}">${esc(label)}</button>`}</li>`).join("")}</ol>${route === NAV_TOP[0].id ? "" : starButton({ id: route, label: trail.at(-1)[0] }, true)}`;
  nav.querySelectorAll("[data-crumb]").forEach((btn) => btn.addEventListener("click", () => onNavigate(btn.dataset.crumb)));
}
