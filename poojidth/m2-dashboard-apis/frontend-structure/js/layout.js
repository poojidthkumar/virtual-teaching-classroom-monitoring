/*
 * App shell (M2-P01): top bar with logo and user, role-based sidebar.
 * A screen calls:
 *   renderShell({ user, active: "liveMonitoring", title: "Live Monitoring" });
 * and writes its content into <main id="lx-main">.
 */
import { ROUTES, NAV } from "./routes.js";
import { logout } from "./auth.js";

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function navItem(name, active) {
  const route = ROUTES[name];
  const label = `<span aria-hidden="true">${route.icon || "•"}</span>${escapeHtml(route.title)}`;
  if (!route.ready) {
    return `<span class="lx-nav-soon" title="Coming in a later task">${label}<span class="lx-badge lx-badge-muted">Soon</span></span>`;
  }
  const current = name === active ? ' aria-current="page"' : "";
  return `<a href="${route.path}"${current}>${label}</a>`;
}

export function renderShell({ user, active, title }) {
  const role = user ? user.role : "guest";
  const items = (NAV[role] || []).map((name) => navItem(name, active)).join("");
  const initials = user ? user.name.split(/\s+/).map((p) => p[0]).join("").slice(0, 2).toUpperCase() : "?";
  const main = document.getElementById("lx-main");

  const app = document.createElement("div");
  app.className = "lx-app";
  app.innerHTML = `
    <header class="lx-topbar">
      <a class="lx-brand" href="${active && ROUTES[active] ? ROUTES[active].path : "#"}">
        <img src="/ui/design/img/logo-mark.svg" alt="">
        <span>Learn<span class="lx-gradient-text">X</span></span>
      </a>
      <div class="lx-user">
        <span class="lx-badge">${escapeHtml(role)}</span>
        <span class="lx-user-name">${escapeHtml(user ? user.name : "")}</span>
        <span class="lx-avatar" aria-hidden="true">${escapeHtml(initials)}</span>
        <button class="lx-btn lx-btn-secondary lx-btn-sm" id="lx-logout" type="button">Logout</button>
      </div>
    </header>
    <aside class="lx-sidebar">
      <nav class="lx-nav" aria-label="Main">
        <div class="lx-nav-title">${escapeHtml(role)} menu</div>
        ${items}
      </nav>
    </aside>`;
  document.body.prepend(app);
  if (main) {
    main.classList.add("lx-main");
    app.appendChild(main);
  }
  if (title) document.title = `${title} · LearnX`;
  app.querySelector("#lx-logout").addEventListener("click", logout);
  return app;
}

export { escapeHtml };
