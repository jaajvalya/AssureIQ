/** Sign-in page: password sign-in and replacing a temporary password. */

const byId = (id) => document.getElementById(id);

async function send(method, url, body) {
  let res;
  try {
    res = await fetch(url, {
      method,
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("Cannot reach the server. Check that it is running and try again.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Something went wrong. Try again.");
  return data;
}

function showError(id, message) {
  byId(id).textContent = message;
  byId(id).classList.toggle("hidden", !message);
}

function enterApp(user) {
  // Return to the page that asked for sign-in, otherwise the user's own landing page.
  window.location.replace(`/${window.location.hash || `#${user.landing_route}`}`);
}

function showChangeForm(currentPassword = "") {
  byId("login-form").classList.add("hidden");
  byId("change-form").classList.remove("hidden");
  byId("change-current").value = currentPassword;
  byId(currentPassword ? "change-new" : "change-current").focus();
}

function continueAs(user, password = "") {
  if (user.must_change_password) showChangeForm(password);
  else enterApp(user);
}

function onSubmit(formId, errorId, action) {
  const form = byId(formId);
  const button = form.querySelector('button[type="submit"]');
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (button.disabled) return;
    showError(errorId, "");
    button.disabled = true;
    try {
      await action();
    } catch (err) {
      showError(errorId, err.message);
    } finally {
      button.disabled = false;
    }
  });
}

onSubmit("login-form", "login-error", async () => {
  const username = byId("login-username").value.trim();
  const password = byId("login-password").value;
  if (!username || !password) throw new Error("Enter your username and password.");
  try {
    const { user } = await send("POST", "/api/auth/login", { username, password });
    continueAs(user, password);
  } catch (err) {
    byId("login-password").value = "";
    byId("login-password").focus();
    throw err;
  }
});

onSubmit("change-form", "change-error", async () => {
  const next = byId("change-new").value;
  if (next !== byId("change-repeat").value) throw new Error("The new passwords do not match.");
  await send("POST", "/api/auth/change-password", { current_password: byId("change-current").value, new_password: next });
  const { user } = await send("GET", "/api/auth/me");
  enterApp(user);
});

byId("login-reveal").addEventListener("click", () => {
  const input = byId("login-password");
  const reveal = input.type === "password";
  input.type = reveal ? "text" : "password";
  byId("login-reveal").textContent = reveal ? "Hide" : "Show";
  byId("login-reveal").setAttribute("aria-pressed", String(reveal));
});

// Skip the form if this browser is already signed in.
send("GET", "/api/auth/me").then(({ user }) => continueAs(user)).catch(() => {});
