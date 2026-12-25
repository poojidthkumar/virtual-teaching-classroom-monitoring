/* References of a lesson: GET and POST /api/teacher/lessons/{id}/references, DELETE /api/teacher/references/{id}. */
import { api } from "/ui/core/js/api.js";
import { escapeHtml } from "/ui/core/js/layout.js";

const $ = (id) => document.getElementById(id);
const KIND = { link: "Link", image: "Image", video: "Video" };
let lessonId = 0;

const fail = (err) => {
  $("ref-error").textContent = err ? (Array.isArray(err.detail) ? err.detail.map((d) => d.msg.replace(/^Value error, /, "")).join(" ") : err.message) : "";
};
async function load() {
  const id = lessonId;
  try {
    const items = await api.get(`/api/teacher/lessons/${id}/references`);
    if (id !== lessonId) return;
    $("ref-list").innerHTML = items.map((r) => `<li><span class="lx-badge">${KIND[r.kind]}</span>
      <a href="${escapeHtml(r.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(r.title)}</a>
      <button class="lx-btn lx-btn-ghost lx-btn-sm" type="button" data-ref="${r.id}" aria-label="Remove ${escapeHtml(r.title)}">Remove</button></li>`).join("");
  } catch (err) { fail(err); }
}
async function add() {
  fail(null);
  try {
    await api.post(`/api/teacher/lessons/${lessonId}/references`, { kind: $("ref-kind").value, title: $("ref-title").value, url: $("ref-url").value });
    $("ref-title").value = $("ref-url").value = "";
    await load();
  } catch (err) { fail(err); }
}
document.addEventListener("lx:lesson", (e) => {
  lessonId = e.detail.id;
  fail(null);
  $("ref-list").innerHTML = "";
  for (const input of $("refs").querySelectorAll("input")) { input.disabled = false; input.value = ""; }      // a locked lesson can still get references
  load();
});
$("refs").addEventListener("input", (e) => e.stopPropagation());       // no "Unsaved changes" of the lesson
$("ref-add").addEventListener("click", add);
$("ref-url").addEventListener("keydown", (e) => { if (e.key === "Enter") add(); });
$("ref-list").addEventListener("click", async (e) => {
  const button = e.target.closest("[data-ref]");
  if (!button) return;
  try { await api.del(`/api/teacher/references/${button.dataset.ref}`); await load(); } catch (err) { fail(err); }
});
