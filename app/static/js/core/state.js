/** Centralized application state. */

export const state = {
  route: "home",
  user: null, // Signed-in user from /api/auth/me; the server decides what they may do.
  favourites: [], // Page ids the user keeps at the top of the menu, oldest first.
  dashboardCache: null,
  selectedEdpArea: "A01",
};
