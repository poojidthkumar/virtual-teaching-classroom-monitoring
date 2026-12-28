/*
 * Session storage and role guard (M2-P01).
 * The JWT from /api/auth/login is kept in localStorage so a refresh keeps
 * the user logged in. Storage access is wrapped because some browsers
 * block it (private mode).
 */
import { ROUTES, HOME, NAV, urlFor } from "./routes.js";

export const SESSION_KEY = "learnx.session";

function read() {
  try {
    const raw = window.localStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveSession(loginResponse) {
  const session = {
    token: loginResponse.access_token,
    user: loginResponse.user,
    expiresAt: Date.now() + loginResponse.expires_in * 1000,
  };
  try {
    window.localStorage.setItem(SESSION_KEY, JSON.stringify(session));
  } catch {
    /* Storage blocked: the session lasts only for this page. */
  }
  return session;
}

export function getSession() {
  const session = read();
  if (!session) return null;
  if (!session.expiresAt || session.expiresAt <= Date.now()) {
    clearSession();
    return null;
  }
  return session;
}

export function getToken() {
  const session = getSession();
  return session ? session.token : null;
}

export function getUser() {
  const session = getSession();
  return session ? session.user : null;
}

export function clearSession() {
  try {
    window.localStorage.removeItem(SESSION_KEY);
  } catch {
    /* nothing to clear */
  }
}

/* Home screen for a role; until it is built, the first ready screen in that role's menu. */
export function homeFor(role) {
  const candidates = [HOME[role], ...(NAV[role] || [])].filter(Boolean);
  const ready = candidates.find((name) => ROUTES[name] && ROUTES[name].ready);
  return ready ? urlFor(ready) : null;
}

export function redirectToLogin(message) {
  const params = { next: window.location.pathname + window.location.search };
  if (message) params.msg = message;
  if (!window.location.pathname.startsWith(ROUTES.login.path)) {
    window.location.replace(urlFor("login", params));
  }
}

/*
 * Call at the top of every protected screen:
 *   const user = requireRole("teacher");
 * Not logged in -> login page. Wrong role -> that role's own home page.
 */
export function requireRole(...roles) {
  const user = getUser();
  if (!user) {
    redirectToLogin();
    return null;
  }
  if (roles.length && !roles.includes(user.role)) {
    window.location.replace(homeFor(user.role) || urlFor("login"));
    return null;
  }
  return user;
}

export function logout() {
  clearSession();
  window.location.replace(urlFor("login"));
}
