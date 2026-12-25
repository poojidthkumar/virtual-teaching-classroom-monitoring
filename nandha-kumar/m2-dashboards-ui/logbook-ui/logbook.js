/* Logbook and tasks: GET /api/teacher/logbook, POST and PATCH /api/teacher/tasks. */
import { api, ApiError } from "/ui/core/js/api.js";
import { requireRole } from "/ui/core/js/auth.js";
import { escapeHtml, renderShell } from "/ui/core/js/layout.js";

const $ = (id) => document.getElementById(id);
function showError(err) {
  $("page-alert").textContent = err ? (Array.isArray(err.detail) ? err.detail.map((d) => d.msg).join(" ") : err instanceof ApiError ? err.message : "Something went wrong. Please try again.") : "";
  $("page-alert").hidden = !err;
}
const badge = (who) => `<span class="lx-badge${who === "Teacher" ? " lx-badge-muted" : ""}">${escapeHtml(who)}</span>`;

function showSheet({ configured, link, waiting, error }) {
  const safe = link.startsWith("https://docs.google.com/");
  $("sheet-link").hidden = !safe;
  if (safe) $("sheet-link").href = link;
  $("sheet-note").hidden = configured && !error && !waiting;
  $("sheet-note").textContent = !configured ? "The logbook is kept in LearnX. The Google Sheet is not connected yet: see poojidth/m2-dashboard-apis/logbook/README.md."
    : error || `${waiting} new ${waiting === 1 ? "entry is" : "entries are"} on the way to the Google Sheet.`;
}

async function load() {
  try {
    const book = await api.get("/api/teacher/logbook");
    showSheet(book.sheet);
    $("tasks").innerHTML = book.tasks.map((t) => `
      <li class="${t.done_at ? "is-done" : ""}"><label><input type="checkbox" data-task="${t.id}" ${t.done_at ? "checked" : ""}><span>${escapeHtml(t.title)}</span></label>
        <small>${[t.course_name, t.due_date && `by ${new Date(`${t.due_date}T00:00`).toLocaleDateString()}`].filter(Boolean).map(escapeHtml).join(" · ")}</small>${badge(t.assignee)}</li>`).join("")
      || '<li>No tasks yet.</li>';
    $("log").innerHTML = book.entries.map((e) => `<tr><td>${new Date(e.created_at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}</td><td>${badge(e.who)}</td>
      <td>${escapeHtml(e.action)}</td><td>${escapeHtml(e.course_name)}</td><td>${escapeHtml(e.detail)}</td></tr>`).join("") || '<tr><td colspan="5">No entries yet.</td></tr>';
  } catch (err) { showError(err); }
}

const user = requireRole("teacher");
if (user) {
  renderShell({ user, active: "logbook", title: "Logbook" });
  api.get("/api/teacher/courses").then((courses) => {
    $("task-course").insertAdjacentHTML("beforeend", courses.map((c) => `<option>${escapeHtml(c.course_name)}</option>`).join(""));
  }).catch(showError);
  $("task-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    showError(null);
    try {
      await api.post("/api/teacher/tasks", { title: $("task-title").value, assignee: $("task-who").value, course_name: $("task-course").value, due_date: $("task-date").value || null });
      $("task-title").value = "";
      await load();
    } catch (err) { showError(err); }
  });
  $("tasks").addEventListener("change", async (e) => {
    try { await api.patch(`/api/teacher/tasks/${e.target.dataset.task}`, { done: e.target.checked }); await load(); } catch (err) { showError(err); }
  });
  load();
}
