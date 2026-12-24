/** Favourite pages: the star buttons, and saving a change for the signed-in user. */
import { apiPost } from "../core/api.js";
import { esc } from "../core/formatters.js";
import { state } from "../core/state.js";
import { ICONS } from "./icons.js";

/** A star that adds or removes a page. The label is shown only when withText is set. */
export function starButton(page, withText = false) {
  const saved = state.favourites.includes(page.id);
  const action = saved ? "Remove from favourites" : "Add to favourites";
  return `
    <button class="star-btn ${saved ? "saved" : ""}" type="button" data-favourite="${esc(page.id)}" title="${action}" aria-label="${esc(`${action}: ${page.label}`)}">
      ${ICONS.star}${withText ? `<span>${action}</span>` : ""}
    </button>`;
}

/** Handle every star on the page. onChange redraws the menus after a change is saved. */
export function initFavourites(onChange) {
  document.addEventListener("click", async (event) => {
    const star = event.target.closest?.("[data-favourite]");
    if (!star || star.disabled) return;
    const page = star.dataset.favourite;
    const place = star.closest("nav")?.id;
    star.disabled = true;
    try {
      const saved = await apiPost("/api/auth/favourites", { page, favourite: !state.favourites.includes(page) });
      state.favourites = saved.favourites;
      onChange();
      // The buttons were redrawn, so put the keyboard focus back on the same star.
      document.querySelector(`#${place} [data-favourite="${page}"]`)?.focus({ preventScroll: true });
    } catch {
      star.disabled = false; // The message has already been shown.
    }
  });
}
