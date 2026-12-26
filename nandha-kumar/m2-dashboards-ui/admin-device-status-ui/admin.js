/* Admin console (M2-N08): users, devices and AI, and the database. */
import { requireRole } from "/ui/core/js/auth.js";
import { renderShell } from "/ui/core/js/layout.js";
import { setupDevices } from "./devices.js";
import { message } from "./form.js";
import { setupTables } from "./tables.js";
import { setupUsers } from "./users.js";

const $ = (id) => document.getElementById(id);

/* Runs an action and shows its problem above the page. */
async function guard(action) {
  $("page-alert").hidden = true;
  try {
    await action();
  } catch (err) {
    $("page-alert").className = "lx-alert lx-alert-error";
    $("page-alert").textContent = message(err);
    $("page-alert").hidden = false;
    $("page-alert").scrollIntoView({ block: "nearest" });
  }
}

const user = requireRole("admin");
if (user) {
  renderShell({ user, active: "adminHome", title: "Admin Console" });
  const loaders = { users: setupUsers(guard), devices: setupDevices(guard), database: setupTables(guard) };
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const open = (name, focus = false) => {
    for (const tab of tabs) {
      const on = tab.id === `tab-${name}`;
      tab.setAttribute("aria-selected", String(on));
      tab.tabIndex = on ? 0 : -1;
      if (on && focus) tab.focus();
      $(tab.getAttribute("aria-controls")).hidden = !on;
    }
    history.replaceState(null, "", `#${name}`);
    guard(() => loaders[name]());
  };
  for (const [i, tab] of tabs.entries()) {
    tab.addEventListener("click", () => open(tab.getAttribute("aria-controls")));
    tab.addEventListener("keydown", (e) => {
      const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (step) open(tabs[(i + step + tabs.length) % tabs.length].getAttribute("aria-controls"), true);
    });
  }
  open(loaders[location.hash.slice(1)] ? location.hash.slice(1) : "users");
}
