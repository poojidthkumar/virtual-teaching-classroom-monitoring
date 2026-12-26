/* Accounts: create, change, disable, new password, delete. API: /api/admin/users (M2-P06). */
import { api } from "/ui/core/js/api.js";
import { askConfirm } from "/ui/core/js/confirm.js";
import { escapeHtml } from "/ui/core/js/layout.js";
import { later, openForm, pages } from "./form.js";

const $ = (id) => document.getElementById(id);
const LIMIT = 25;
const ROLES = [["teacher", "Teacher"], ["student", "Student"]];
const PASSWORD_HINT = "At least 10 characters. Tell it to the user yourself.";
let users = [];
let offset = 0;
let asked = 0;

async function load(from = offset) {
  offset = from;
  const request = ++asked;
  const query = new URLSearchParams({ search: $("u-search").value, limit: LIMIT, offset });
  if ($("u-role").value) query.set("role", $("u-role").value);
  if ($("u-active").value) query.set("active", $("u-active").value);
  const data = await api.get(`/api/admin/users?${query}`);
  if (request !== asked) return;
  if (!data.users.length && offset) { await load(Math.max(0, offset - LIMIT)); return; }
  users = data.users;
  const c = data.counts;
  $("u-count").textContent = `${data.total} found. In total ${c.teacher} teachers, ${c.student} students, ${c.admin} administrators, ${c.disabled} disabled.`;
  $("u-rows").innerHTML = users.map((u) => `<tr><td>${escapeHtml(u.name)}</td><td>${escapeHtml(u.email)}</td><td>${escapeHtml(u.role)}</td>
    <td><span class="lx-badge ${u.is_active ? "lx-badge-success" : "lx-badge-muted"}">${u.is_active ? "Active" : "Disabled"}</span></td><td>${new Date(u.created_at).toLocaleDateString()}</td>
    <td>${u.role === "admin" ? '<span class="lx-regular lx-muted">On the server</span>' : `<div class="ad-actions">${[["edit", "Edit"], ["active", u.is_active ? "Disable" : "Enable"], ["password", "Password"], ["delete", "Delete"]].map(([act, text]) =>
      `<button class="lx-btn lx-btn-${act === "delete" ? "ghost ad-danger" : "secondary"} lx-btn-sm" type="button" data-act="${act}" data-id="${u.id}" aria-label="${text} ${escapeHtml(u.name)}">${text}</button>`).join("")}</div>`}</td></tr>`).join("")
    || '<tr><td colspan="6">No user found.</td></tr>';
  pages($("u-pages"), { offset, limit: LIMIT, total: data.total }, (to) => guard(() => load(to)));
}

let guard;
const actions = {
  edit: (u) => openForm({
    title: `Edit ${u.name}`, fields: [{ name: "name", label: "Name", value: u.name, required: true, max: 100 }, { name: "role", label: "Role", choices: ROLES, value: u.role, required: true }],
    save: async (values) => { await api.patch(`/api/admin/users/${u.id}`, values); await load(); },
  }),
  active: async (u) => { await api.patch(`/api/admin/users/${u.id}`, { is_active: !u.is_active }); await load(); },
  password: (u) => openForm({
    title: `New password for ${u.name}`, action: "Set password", fields: [{ name: "password", label: "New password", type: "password", required: true, max: 72, hint: PASSWORD_HINT }],
    save: (values) => api.put(`/api/admin/users/${u.id}/password`, values),
  }),
  delete: async (u) => {
    if (!await askConfirm({ title: `Delete ${u.name}?`, text: "The account and its progress are deleted for good. Disable the account if you may need it again.", word: "DELETE", action: "Delete user", danger: true })) return;
    await api.del(`/api/admin/users/${u.id}`);
    await load();
  },
};

export function setupUsers(run) {
  guard = run;
  const again = () => guard(() => load(0));
  $("u-search").addEventListener("input", later(again));
  $("u-role").addEventListener("change", again);
  $("u-active").addEventListener("change", again);
  $("u-rows").addEventListener("click", (e) => {
    const button = e.target.closest("[data-act]");
    if (button) guard(() => actions[button.dataset.act](users.find((u) => u.id === Number(button.dataset.id))));
  });
  $("u-new").addEventListener("click", () => openForm({
    title: "New user", action: "Create", fields: [{ name: "name", label: "Name", required: true, max: 100 }, { name: "email", label: "Email", type: "email", required: true, max: 255 },
      { name: "role", label: "Role", choices: ROLES, value: "student", required: true }, { name: "password", label: "Password", type: "password", required: true, max: 72, hint: PASSWORD_HINT }],
    save: async (values) => { await api.post("/api/admin/users", values); await load(0); },
  }));
  return load;
}
