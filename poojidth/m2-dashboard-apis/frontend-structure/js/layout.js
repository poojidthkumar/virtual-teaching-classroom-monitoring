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

/* On small screens the sidebar is a drawer opened by the menu button. */
function setupDrawer(app, main) {
  const button = app.querySelector("#lx-menu");
  const sidebar = app.querySelector("#lx-sidebar");
  const scrim = app.querySelector(".lx-scrim");
  const isOpen = () => app.classList.contains("lx-menu-open");

  function setOpen(open) {
    app.classList.toggle("lx-menu-open", open);
    button.setAttribute("aria-expanded", String(open));
    button.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    scrim.hidden = !open;
    // Keep keyboard focus out of the page behind the open drawer.
    if (main) main.inert = open;
    if (open) (sidebar.querySelector('[aria-current="page"]') || sidebar.querySelector("a"))?.focus();
  }

  button.addEventListener("click", () => setOpen(!isOpen()));
  scrim.addEventListener("click", () => setOpen(false));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && isOpen()) { setOpen(false); button.focus(); }
  });
  // Leaving the small-screen layout must not leave the page inert.
  window.matchMedia("(min-width: 901px)").addEventListener("change", (e) => { if (e.matches) setOpen(false); });
  // A page restored with the Back button starts with the drawer closed.
  window.addEventListener("pageshow", (e) => { if (e.persisted) setOpen(false); });
}

export function renderShell({ user, active, title }) {
  const role = user ? user.role : "guest";
  const items = (NAV[role] || []).map((name) => navItem(name, active)).join("");
  const initials = user ? user.name.split(/\s+/).map((p) => p[0]).join("").slice(0, 2).toUpperCase() : "?";
  const main = document.getElementById("lx-main");

  const app = document.createElement("div");
  app.className = "lx-app";
  app.innerHTML = `
    <a class="lx-skip" href="#lx-main">Skip to content</a>
    <header class="lx-topbar">
      <button class="lx-menu-btn" id="lx-menu" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="lx-sidebar">
        <span class="lx-menu-icon" aria-hidden="true"></span>
      </button>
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
    <div class="lx-scrim" hidden></div>
    <aside class="lx-sidebar" id="lx-sidebar">
      <nav class="lx-nav" aria-label="Main">
        <div class="lx-nav-title">${escapeHtml(role)} menu</div>
        ${items}
      </nav>
    </aside>`;
  document.body.prepend(app);
  if (main) {
    main.classList.add("lx-main");
    main.tabIndex = -1; // target of the skip link
    app.appendChild(main);
  }
  if (title) document.title = `${title} · LearnX`;
  app.querySelector("#lx-logout").addEventListener("click", logout);
  setupDrawer(app, main);
  return app;
}

export { escapeHtml };
