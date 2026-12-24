/** Centralized application state. */

export const state = {
  route: "home",
  user: null, // Signed-in user from /api/auth/me; the server decides what they may do.
  dashboardCache: null,
  selectedEdpArea: "A01",
};
