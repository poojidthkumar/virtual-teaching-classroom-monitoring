/*
 * App shell (M2-P01): top bar with logo and user, role-based sidebar.
 * A screen calls:
 *   renderShell({ user, active: "liveMonitoring", title: "Live Monitoring" });
 * and writes its content into <main id="lx-main">.
 */
import { ROUTES, NAV } from "./routes.js";
import { logout } from "./auth.js";
import { watchSession } from "./session.js";

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function navItem(name, active) {
  const route = ROUTES[name];
  const label = `<i class="lx-i" data-icon="${route.icon}" aria-hidden="true"></i>${escapeHtml(route.title)}`;
  if (!route.ready) {
    return `<span class="lx-nav-soon" title="Coming in a later task">${label}<span class="lx-badge lx-badge-muted">Soon</span></span>`;
  }
  const current = name === active ? ' aria-current="page"' : "";
  return `<a href="${route.path}"${current}>${label}</a>`;
}

/* Numbers of the stat cards count up when the data arrives. Later changes show at once. */
function setupCounters(main) {
  if (!main || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  for (const box of main.querySelectorAll(".lx-stat-value")) {
    const watch = new MutationObserver(() => {
      const [, value, unit] = /^(\d+)(%?)$/.exec(box.textContent.trim()) || [];
      if (value === undefined) return;
      watch.disconnect();
      const goal = Number(value);
      if (goal < 2) return;
      const begun = performance.now();
      let shown = "";
      const step = (now) => {
        if (shown && box.textContent !== shown) return;        // the page wrote a newer value
        const part = Math.min(1, (now - begun) / 700);
        shown = `${Math.round(goal * (1 - (1 - part) ** 3))}${unit}`;
        box.textContent = shown;
        if (part < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
    watch.observe(box, { childList: true, characterData: true, subtree: true });
  }
}

/* The menu button hides the sidebar on large screens. On small screens it opens it as a drawer. */
function setupDrawer(app, main) {
  const button = app.querySelector("#lx-menu");
  const sidebar = app.querySelector("#lx-sidebar");
  const scrim = app.querySelector(".lx-scrim");
  const isOpen = () => app.classList.contains("lx-menu-open");
  const wide = window.matchMedia("(min-width: 901px)");
  const CLOSED = "learnx.sidebar-closed";

  function setClosed(closed) {
    app.classList.toggle("lx-side-closed", closed);
    if (wide.matches) button.setAttribute("aria-expanded", String(!closed));
    button.setAttribute("aria-label", closed ? "Show menu" : "Hide menu");
    try { localStorage.setItem(CLOSED, closed ? "1" : ""); } catch { /* private window */ }
  }
  if (wide.matches) {
    let closed = false;
    try { closed = localStorage.getItem(CLOSED) === "1"; } catch { /* private window */ }
    setClosed(closed);
  }

  function setOpen(open) {
    app.classList.toggle("lx-menu-open", open);
    button.setAttribute("aria-expanded", String(open));
    button.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    scrim.hidden = !open;
    // Keep keyboard focus out of the page behind the open drawer.
    if (main) main.inert = open;
    if (open) (sidebar.querySelector('[aria-current="page"]') || sidebar.querySelector("a"))?.focus();
  }

  button.addEventListener("click", () => {
    if (wide.matches) setClosed(!app.classList.contains("lx-side-closed")); else setOpen(!isOpen());
  });
  scrim.addEventListener("click", () => setOpen(false));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && isOpen()) { setOpen(false); button.focus(); }
  });
  // Leaving the small-screen layout must not leave the page inert.
  wide.addEventListener("change", (e) => { if (e.matches) setOpen(false); });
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
        <img src="/ui/design/img/learnx-mark.svg" alt="">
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
  setupCounters(main);
  if (user) watchSession(user);
  return app;
}

export { escapeHtml };
