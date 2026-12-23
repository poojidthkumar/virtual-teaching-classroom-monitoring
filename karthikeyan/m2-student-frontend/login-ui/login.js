import { api, ApiError } from "/ui/core/js/api.js";
import { saveSession, getUser, clearSession, homeFor } from "/ui/core/js/auth.js";

/*
 * Login screen.
 * M2-K01: role tabs and input validation.
 * M2-K02: POST /api/auth/login, role check, session, redirect.
 * The rules match the backend (/api/auth/login and registration):
 * a valid email and a password of 8 to 72 bytes.
 */
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const ROLE_LABEL = { teacher: "Teacher", student: "Student", admin: "Admin" };
const ROLE_PLACEHOLDER = { teacher: "teacher@learnx.com", student: "student@learnx.com", admin: "admin@learnx.com" };

const form = document.getElementById("login-form");
const email = document.getElementById("email");
const password = document.getElementById("password");
const tabs = [...document.querySelectorAll(".lx-tab[data-role]")];
const submitLabel = document.getElementById("login-label");
const alertBox = document.getElementById("login-alert");

export let selectedRole = "teacher";

export function selectRole(role) {
  selectedRole = role;
  for (const tab of tabs) tab.setAttribute("aria-selected", String(tab.dataset.role === role));
  submitLabel.textContent = `Login as ${ROLE_LABEL[role]}`;
  email.placeholder = ROLE_PLACEHOLDER[role];
}

export function showAlert(message, kind = "error") {
  alertBox.className = `lx-alert lx-alert-${kind}`;
  alertBox.textContent = message;
  alertBox.hidden = !message;
}

function setError(input, message) {
  const box = document.getElementById(`${input.id}-error`);
  box.textContent = message || "";
  input.setAttribute("aria-invalid", message ? "true" : "false");
}

export function validate() {
  let ok = true;
  const value = email.value.trim();
  if (!value) {
    setError(email, "Email is required.");
    ok = false;
  } else if (!EMAIL_RE.test(value)) {
    setError(email, "Enter a valid email address.");
    ok = false;
  } else {
    setError(email, "");
  }

  const bytes = new TextEncoder().encode(password.value).length;
  if (!password.value) {
    setError(password, "Password is required.");
    ok = false;
  } else if (password.value.length < 8) {
    setError(password, "Password must be at least 8 characters.");
    ok = false;
  } else if (bytes > 72) {
    setError(password, "Password is too long (maximum 72 bytes).");
    ok = false;
  } else {
    setError(password, "");
  }
  if (!ok) (email.getAttribute("aria-invalid") === "true" ? email : password).focus();
  return ok;
}

tabs.forEach((tab, i) => {
  tab.addEventListener("click", () => selectRole(tab.dataset.role));
  tab.addEventListener("keydown", (e) => {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
    next.focus();
    selectRole(next.dataset.role);
  });
});

document.getElementById("toggle-password").addEventListener("click", (e) => {
  const show = password.type === "password";
  password.type = show ? "text" : "password";
  e.currentTarget.textContent = show ? "Hide" : "Show";
  e.currentTarget.setAttribute("aria-pressed", String(show));
});

for (const input of [email, password]) {
  input.addEventListener("input", () => setError(input, ""));
}

const submitButton = document.getElementById("login-submit");

function setBusy(busy) {
  submitButton.disabled = busy;
  submitLabel.textContent = busy ? "Signing in..." : `Login as ${ROLE_LABEL[selectedRole]}`;
}

/* Only same-site paths are allowed as ?next= targets. */
function safeNext(user) {
  const next = new URLSearchParams(window.location.search).get("next");
  if (next && next.startsWith("/ui/") && !next.startsWith("/ui/student/login-ui")) return next;
  return homeFor(user.role);
}

function goHome(user) {
  const target = safeNext(user);
  if (target) {
    window.location.replace(target);
  } else {
    showAlert(`Signed in as ${user.name}. The ${ROLE_LABEL[user.role]} dashboard is not built yet.`, "success");
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showAlert("");
  if (!validate()) return;

  setBusy(true);
  try {
    const result = await api.post(
      "/api/auth/login",
      { email: email.value.trim(), password: password.value },
      { auth: false },
    );
    if (result.user.role !== selectedRole) {
      showAlert(`This is a ${ROLE_LABEL[result.user.role]} account. Select the ${ROLE_LABEL[result.user.role]} tab to continue.`);
      selectRole(result.user.role);
      return;
    }
    saveSession(result);
    goHome(result.user);
  } catch (err) {
    if (err instanceof ApiError && err.status === 422) {
      showAlert("Please check the email and password format.");
    } else if (err instanceof ApiError) {
      showAlert(err.message);  // 401 wrong email/password, 403 disabled account, network error
    } else {
      showAlert("Something went wrong. Please try again.");
    }
  } finally {
    setBusy(false);
  }
});

/* Message from a redirect, for example after the session expired. */
const notice = new URLSearchParams(window.location.search).get("msg");
if (notice) showAlert(notice, "warning");

/* Already signed in: go straight to the dashboard. */
const current = getUser();
if (current && !notice) {
  goHome(current);
} else if (notice) {
  clearSession();
}

selectRole("teacher");

/* The home page links to a role: /ui/student/login-ui/?role=student */
const askedRole = new URLSearchParams(window.location.search).get("role");
if (ROLE_LABEL[askedRole]) selectRole(askedRole);
