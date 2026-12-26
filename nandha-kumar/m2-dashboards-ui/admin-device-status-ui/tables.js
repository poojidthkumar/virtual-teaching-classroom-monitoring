/* Database: create, read, update and delete the records of every table. API: /api/admin/tables. */
import { api } from "/ui/core/js/api.js";
import { askConfirm } from "/ui/core/js/confirm.js";
import { escapeHtml } from "/ui/core/js/layout.js";
import { later, openForm, pages } from "./form.js";

const $ = (id) => document.getElementById(id);
const LIMIT = 25;
let tables = [];
let offset = 0;
let asked = 0;
let guard;

const table = () => tables.find((t) => t.name === $("t-table").value);
const url = (id) => `/api/admin/tables/${table().name}/rows${id === undefined ? "" : `/${id}`}`;

function shown(column, value) {
  if (value === null) return "–";
  if (column.type === "yesno") return value ? "Yes" : "No";
  if (column.type === "time") return new Date(value).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
  return String(value);
}
/* A date and time in the form <input type="datetime-local"> needs, in local time. */
function localTime(iso) {
  const d = new Date(iso);
  return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 19);
}

async function loadRows(from = offset) {
  offset = from;
  const t = table();
  const request = ++asked;
  const data = await api.get(`${url()}?${new URLSearchParams({ search: $("t-search").value, limit: LIMIT, offset })}`);
  if (request !== asked) return;
  if (!data.rows.length && offset) { await loadRows(Math.max(0, offset - LIMIT)); return; }
  if (!$("t-search").value) $("t-table").selectedOptions[0].textContent = `${t.label} (${data.total})`;
  $("t-count").textContent = `${data.total} record${data.total === 1 ? "" : "s"}`;
  $("t-head").innerHTML = `<tr><th>Actions</th>${t.columns.map((c) => `<th>${escapeHtml(c.name)}</th>`).join("")}</tr>`;
  $("t-rows").innerHTML = data.rows.map((row) => `<tr><td><div class="ad-actions"><button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" data-edit="${row.id}" aria-label="Edit record ${row.id}">Edit</button>
    <button class="lx-btn lx-btn-ghost lx-btn-sm ad-danger" type="button" data-delete="${row.id}" aria-label="Delete record ${row.id}">Delete</button></div></td>${t.columns.map((c) => `<td>${escapeHtml(shown(c, row[c.name]))}</td>`).join("")}</tr>`).join("")
    || `<tr><td colspan="${t.columns.length + 1}">No records.</td></tr>`;
  pages($("t-pages"), { offset, limit: LIMIT, total: data.total }, (to) => guard(() => loadRows(to)));
}

function edit(row) {
  const t = table();
  const columns = t.columns.filter((c) => !c.read_only);
  const start = (c) => (!row || row[c.name] === null ? "" : c.type === "time" ? localTime(row[c.name]) : String(row[c.name]));
  openForm({
    title: row ? `${t.label}: record ${row.id}` : `${t.label}: new record`, action: row ? "Save" : "Create",
    fields: columns.map((c) => ({ name: c.name, label: c.name, type: c.type, value: start(c), required: c.required, choices: c.choices, max: c.max_length, hint: c.refers_to ? `id of a record in ${c.refers_to}` : "" })),
    save: async (values) => {
      // Only what was changed is sent, so untouched times keep their exact value.
      const changed = {};
      for (const c of columns) {
        const value = values[c.name];
        if (value === start(c)) continue;
        changed[c.name] = value === "" && !["text", "long"].includes(c.type) ? null
          : c.type === "yesno" ? value === "true" : c.type === "time" ? new Date(value).toISOString() : ["number", "decimal"].includes(c.type) ? Number(value) : value;
      }
      if (row && !Object.keys(changed).length) return;
      if (row) await api.patch(url(row.id), changed); else await api.post(url(), changed);
      await loadRows(row ? offset : 0);
    },
  });
}

async function remove(id) {
  const t = table();
  if (!await askConfirm({ title: `Delete record ${id} of ${t.label}?`, text: "Records that belong to it are deleted too, for example the lessons of a course. This cannot be undone.", word: "DELETE", action: "Delete", danger: true })) return;
  await api.del(url(id));
  await loadRows();
}

async function load() {
  const chosen = $("t-table").value;
  tables = await api.get("/api/admin/tables");
  $("t-table").innerHTML = tables.map((t) => `<option value="${t.name}">${escapeHtml(t.label)} (${t.rows})</option>`).join("");
  if (chosen) $("t-table").value = chosen;
  await loadRows();
}

export function setupTables(run) {
  guard = run;
  $("t-table").addEventListener("change", () => { $("t-search").value = ""; guard(() => loadRows(0)); });
  $("t-search").addEventListener("input", later(() => guard(() => loadRows(0))));
  $("t-new").addEventListener("click", () => edit(null));
  $("t-rows").addEventListener("click", (e) => {
    const { edit: open, delete: drop } = e.target.closest("button")?.dataset ?? {};
    if (open) guard(async () => edit(await api.get(url(open))));
    if (drop) guard(() => remove(drop));
  });
  return load;
}
