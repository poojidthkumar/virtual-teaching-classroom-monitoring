/*
 * End of the login session (M2-P07). renderShell() starts it on every screen after the login.
 * Five minutes before the end the user can stay signed in, so no class or half-written lesson is lost.
 * A logout in one tab also ends the other tabs.
 */
import { api } from "./api.js";
import { clearSession, getSession, redirectToLogin, saveSession } from "./auth.js";
import { hideBanner, showBanner } from "./notice.js";

const SESSION_KEY = "learnx.session";      // as in auth.js; not imported, because a browser can hold an older auth.js without it
const WARN_MS = 5 * 60 * 1000;
const LOOK_EVERY_MS = 15000;         // a long timer would stop while the computer sleeps
let warned = false;

async function stay() {
  try {
    saveSession(await api.post("/api/auth/renew"));
    warned = false;
    showBanner({ id: "session", kind: "success", text: "You stay signed in.", seconds: 4 });
  } catch (err) {
    if (err.status === 403) showBanner({ id: "session", kind: "warning", text: err.message });
  }
}

function look() {
  const session = getSession();       // null after the end
  if (!session) {
    clearSession();
    redirectToLogin("Your session has expired. Please log in again.");
    return;
  }
  const left = session.expiresAt - Date.now();
  if (left > WARN_MS) {
    if (warned) { warned = false; hideBanner("session"); }        // renewed in another tab
  } else if (!warned) {
    warned = true;
    showBanner({ id: "session", kind: "warning", text: `You will be signed out in ${Math.max(1, Math.round(left / 60000))} min.`, action: { label: "Stay signed in", run: stay } });
  }
}

export function watchSession(user) {
  setInterval(look, LOOK_EVERY_MS);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) look(); });
  window.addEventListener("storage", (e) => {
    if (e.key !== SESSION_KEY) return;
    const now = getSession();
    if (!now) redirectToLogin("You signed out in another tab.");
    else if (now.user.id !== user.id) location.reload();          // another account: this page is not for it
  });
  look();
}
