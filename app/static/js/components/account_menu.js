/** Signed-in user menu: identity, change password & sign out. */
import { apiPost } from "../core/api.js";
import { state } from "../core/state.js";
import { closeModal, openModal } from "./modal.js";
import { toast } from "./toast.js";

function openChangePasswordModal() {
  openModal({
    title: "Change password",
    bodyHtml: `
      <form id="cp-form">
        <div class="form-grid">
          <div class="form-field full"><label for="cp-current">Current password</label><input class="input" id="cp-current" type="password" autocomplete="current-password" maxlength="128" /></div>
          <div class="form-field"><label for="cp-new">New password (at least 10 characters)</label><input class="input" id="cp-new" type="password" autocomplete="new-password" maxlength="128" /></div>
          <div class="form-field"><label for="cp-repeat">Repeat new password</label><input class="input" id="cp-repeat" type="password" autocomplete="new-password" maxlength="128" /></div>
        </div>
      </form>
    `,
    footerHtml: `<button class="btn btn-secondary" id="cp-cancel">Cancel</button><button class="btn btn-primary" id="cp-save" type="submit" form="cp-form">Change password</button>`,
    onMount: () => {
      const value = (id) => document.getElementById(id).value;
      document.getElementById("cp-current").focus();
      document.getElementById("cp-cancel").onclick = closeModal;
      document.getElementById("cp-form").addEventListener("submit", async (event) => {
        event.preventDefault();
        if (value("cp-new") !== value("cp-repeat")) {
          toast("The new passwords do not match.", "warning");
          return;
        }
        const save = document.getElementById("cp-save");
        save.disabled = true;
        try {
          await apiPost("/api/auth/change-password", { current_password: value("cp-current"), new_password: value("cp-new") });
        } catch {
          save.disabled = false; // apiPost has already shown the error.
          return;
        }
        closeModal();
        toast("Password changed. Your other sessions were signed out.", "success");
      });
    },
  });
}

/** First and last initials, leaving out a title such as "Dr." */
function initials(name) {
  const words = name.split(/\s+/).filter((word) => word && !word.endsWith("."));
  return [words[0], words.length > 1 ? words.at(-1) : ""].map((word) => (word || "").charAt(0).toUpperCase()).join("");
}

export function initAccountMenu() {
  const menu = document.getElementById("account-menu");
  document.getElementById("account-avatar").textContent = initials(state.user.name);
  document.getElementById("account-name").textContent = state.user.name;
  document.getElementById("account-role").textContent = state.user.persona_name;

  document.getElementById("account-change-password").addEventListener("click", () => {
    menu.open = false;
    openChangePasswordModal();
  });
  document.getElementById("account-sign-out").addEventListener("click", async () => {
    try {
      await apiPost("/api/auth/logout");
    } catch {
      return; // Still signed in; apiPost has already shown the error.
    }
    window.location.replace("/login.html");
  });
  document.addEventListener("click", (event) => {
    if (!menu.contains(event.target)) menu.open = false;
  });
  menu.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
}
