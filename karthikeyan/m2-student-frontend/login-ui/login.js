/*
 * Login screen (M2-K01): role tabs and input validation.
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

form.addEventListener("submit", (event) => {
  event.preventDefault();
  showAlert("");
  if (!validate()) return;
  showAlert("Input is valid. Connecting to the login API is task M2-K02.", "success");
});

selectRole("teacher");
