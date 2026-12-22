/*
 * Syllabus Upload (M2-N03): drag-and-drop file or pasted text, extracted
 * units and topics, and the "Generate lessons" button.
 * APIs: GET /api/teacher/courses, POST /api/teacher/courses/{id}/syllabus,
 * GET /api/teacher/courses/{id}/topics, POST /api/teacher/courses/{id}/generate.
 */
import { api, ApiError } from "/ui/core/js/api.js";
import { requireRole } from "/ui/core/js/auth.js";
import { renderShell, escapeHtml } from "/ui/core/js/layout.js";
import { urlFor } from "/ui/core/js/routes.js";

const MAX_BYTES = 5 * 1024 * 1024;
const ALLOWED = [".pdf", ".docx", ".txt"];
const $ = (id) => document.getElementById(id);
let chosenFile = null;

function pageError(err) {
  const box = $("page-alert");
  if (!err) { box.hidden = true; return; }
  box.textContent = err instanceof ApiError ? err.message : String(err);
  box.hidden = false;
}

function courseId() {
  return Number($("course").value) || null;
}

function setFile(file) {
  $("source-error").textContent = "";
  if (!file) {
    chosenFile = null;
    $("file-chip").hidden = true;
    $("file").value = "";            // the same file can be chosen again
    return;
  }
  const name = file.name.toLowerCase();
  if (!ALLOWED.some((ext) => name.endsWith(ext))) {
    $("source-error").textContent = "Only PDF, DOCX and TXT files are supported.";
    return;
  }
  if (file.size > MAX_BYTES) {
    $("source-error").textContent = "The file is larger than 5 MB.";
    return;
  }
  chosenFile = file;
  $("paste").value = "";             // a file replaces any pasted text
  const size = file.size < 1024 ? `${file.size} bytes` : `${(file.size / 1024).toFixed(0)} KB`;
  $("file-chip").textContent = `${file.name} · ${size} · click the box to change`;
  $("file-chip").hidden = false;
}

function renderTopics(data) {
  $("topics-loading").hidden = true;
  const has = data && data.topic_count > 0;
  $("topics-empty").hidden = has;
  $("topic-count").textContent = `${has ? data.topic_count : 0} topics`;
  $("units").innerHTML = has ? data.units.map((u, i) => `
    <details class="su-unit" ${i === 0 ? "open" : ""}>
      <summary><b>${escapeHtml(u.unit_name)}</b><span class="lx-badge lx-badge-muted">${u.topics.length}</span></summary>
      <ul>${u.topics.map((t) => `<li>${escapeHtml(t.topic_name)}${t.lesson_count ? '<span class="lx-badge lx-badge-success">lesson ready</span>' : ""}</li>`).join("")}</ul>
    </details>`).join("") : "";

  const pending = has ? data.units.flatMap((u) => u.topics).filter((t) => !t.lesson_count).length : 0;
  $("generate-box").hidden = !has;
  $("generate-btn").disabled = pending === 0;
  $("generate-note").textContent = pending
    ? `${pending} topic${pending === 1 ? "" : "s"} without a lesson. The AI drafts one lesson per topic for your review.`
    : "Every topic already has a lesson.";
}

async function loadTopics() {
  const id = courseId();
  renderTopics(null);
  if (!id) return;
  try {
    renderTopics(await api.get(`/api/teacher/courses/${id}/topics`));
  } catch (err) {
    pageError(err);
  }
}

async function loadCourses() {
  const select = $("course");
  try {
    const courses = await api.get("/api/teacher/courses");
    if (!courses.length) {
      select.innerHTML = '<option value="">No courses yet</option>';
      pageError("Create a course on the Dashboard first.");
      return;
    }
    const wanted = Number(new URLSearchParams(location.search).get("course"));
    select.innerHTML = courses.map((c) =>
      `<option value="${c.id}" ${c.id === wanted ? "selected" : ""}>${escapeHtml(c.course_name)} · ${c.syllabus_status}</option>`).join("");
    await loadTopics();
  } catch (err) {
    pageError(err);
  }
}

async function extract() {
  pageError(null);
  const id = courseId();
  const text = $("paste").value.trim();
  if (!id) return pageError("Choose a course.");
  if (!chosenFile && !text) {
    $("source-error").textContent = "Choose a file or paste the syllabus text.";
    return;
  }
  const form = new FormData();
  if (chosenFile) form.append("file", chosenFile);
  else form.append("text", text);

  $("extract-btn").disabled = true;
  $("topics-empty").hidden = true;
  $("units").innerHTML = "";
  $("topics-loading").hidden = false;
  try {
    renderTopics(await api.upload(`/api/teacher/courses/${id}/syllabus`, form));
    setFile(null);
    $("paste").value = "";
  } catch (err) {
    $("topics-loading").hidden = true;
    await loadTopics();
    pageError(err);
  } finally {
    $("extract-btn").disabled = false;
  }
}

async function generate() {
  pageError(null);
  const button = $("generate-btn");
  button.disabled = true;
  try {
    const job = await api.post(`/api/teacher/courses/${courseId()}/generate`);
    window.location.href = urlFor("aiProgress", { job: job.id });
  } catch (err) {
    pageError(err);
    button.disabled = false;
  }
}

function setupDrop() {
  const drop = $("drop");
  const input = $("file");
  drop.addEventListener("click", () => input.click());
  drop.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
  input.addEventListener("change", () => setFile(input.files[0]));
  for (const type of ["dragenter", "dragover"]) {
    drop.addEventListener(type, (e) => { e.preventDefault(); drop.classList.add("su-over"); });
  }
  for (const type of ["dragleave", "drop"]) {
    drop.addEventListener(type, (e) => { e.preventDefault(); drop.classList.remove("su-over"); });
  }
  drop.addEventListener("drop", (e) => setFile(e.dataTransfer.files[0]));
}

const user = requireRole("teacher");
if (user) {
  renderShell({ user, active: "syllabusUpload", title: "Syllabus Upload" });
  setupDrop();
  $("course").addEventListener("change", () => { pageError(null); loadTopics(); });
  // Typing or pasting text replaces a previously chosen file, so the text is what gets sent.
  $("paste").addEventListener("input", () => { if ($("paste").value.trim() && chosenFile) setFile(null); });
  $("extract-btn").addEventListener("click", extract);
  $("generate-btn").addEventListener("click", generate);
  loadCourses();
}
