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
      <summary><input type="checkbox" data-unit aria-label="Choose all topics of ${escapeHtml(u.unit_name)}" ${u.topics.every((t) => t.lesson_count) ? "disabled" : ""}>
        <b>${escapeHtml(u.unit_name)}</b><span class="lx-badge lx-badge-muted">${u.topics.length}</span></summary>
      <ul>${u.topics.map((t) => `<li><label><input type="checkbox" data-topic="${t.id}" ${t.lesson_count ? "disabled" : "checked"}>
        <span>${escapeHtml(t.topic_name)}</span></label>${t.lesson_count ? '<span class="lx-badge lx-badge-success">lesson ready</span>' : ""}</li>`).join("")}</ul>
    </details>`).join("") : "";

  $("generate-box").hidden = !has;
  setupCombine(has ? data.units : []);
  showChoice();
}

/* ---------- Choice of units and topics ---------- */
const openTopics = (box) => [...box.querySelectorAll("[data-topic]:not(:disabled)")];
function setTick(tick, topics) {
  const on = topics.filter((t) => t.checked).length;
  tick.checked = topics.length > 0 && on === topics.length;
  tick.indeterminate = on > 0 && on < topics.length;
}
function showChoice() {
  const topics = openTopics($("units"));
  for (const unit of $("units").children) setTick(unit.querySelector("[data-unit]"), openTopics(unit));
  setTick($("all"), topics);
  $("all-box").hidden = !topics.length;
  const chosen = topics.filter((t) => t.checked).length;
  $("generate-btn").disabled = chosen === 0;
  $("generate-note").textContent = !topics.length ? "Every topic already has a lesson."
    : chosen ? `${chosen} of ${topics.length} topics chosen. The AI drafts one lesson per topic for your review.`
      : "Tick at least one topic.";
}
function changeChoice(e) {
  if (e.target.id === "all") for (const t of openTopics($("units"))) t.checked = e.target.checked;
  if (e.target.matches("[data-unit]")) for (const t of openTopics(e.target.closest(".su-unit"))) t.checked = e.target.checked;
  showChoice();
}

const showOwnMethod = () => { $("own-box").hidden = $("method").value !== "own"; };

async function loadOptions(id) {
  const o = await api.get(`/api/teacher/courses/${id}/lesson-options`);
  $("method").value = o.method;
  $("quiz-count").value = o.quiz_questions;
  $("quiz-level").value = o.quiz_level;
  $("own-method").value = o.own_method;
  showOwnMethod();
}

async function loadTopics() {
  const id = courseId();
  renderTopics(null);
  if (!id) return;
  try {
    renderTopics(await api.get(`/api/teacher/courses/${id}/topics`));
    await loadOptions(id);
  } catch (err) {
    pageError(err);
  }
}

/* ---------- Combine topics, or the lessons made from them ---------- */
function setupCombine(units) {
  const free = units.flatMap((u) => u.topics).filter((t) => !t.published);
  $("combine-btn").hidden = free.length < 2;
  $("combine-box").hidden = true;
  $("combine-list").innerHTML = units.map((u) => `<b>${escapeHtml(u.unit_name)}</b>${u.topics.map((t) => `<label><input type="checkbox" value="${t.id}" data-lesson="${t.lesson_count ? 1 : ""}" data-name="${escapeHtml(t.topic_name)}" ${t.published ? "disabled" : ""}>
    <span>${escapeHtml(t.topic_name)}</span>${t.lesson_count ? `<span class="lx-badge ${t.published ? "lx-badge-success" : ""}">${t.published ? "published, locked" : "lesson draft"}</span>` : ""}</label>`).join("")}`).join("");
}
function openCombine(open) {
  $("combine-box").hidden = !open;
  $("combine-btn").hidden = open;
  $("combine-error").textContent = "";
  if (open) { $("combine-box").scrollIntoView({ behavior: "smooth", block: "nearest" }); $("combine-list").querySelector("input:not(:disabled)")?.focus({ preventScroll: true }); }
}
const combineTicks = () => [...$("combine-list").querySelectorAll("input:checked")];
/* The name is suggested from the ticked topics until the teacher writes an own one. A topic and a lesson cannot be mixed. */
function changeCombine() {
  const ticks = combineTicks();
  const name = $("combine-name");
  if (!name.value || name.value === name.dataset.suggested) name.value = name.dataset.suggested = ticks.map((t) => t.dataset.name).join(" and ").slice(0, 200);
  $("combine-error").textContent = new Set(ticks.map((t) => t.dataset.lesson)).size > 1 ? "Tick only topics without a lesson, or only lesson drafts." : "";
}
async function combine(e) {
  e.preventDefault();
  const ticks = combineTicks();
  changeCombine();
  if ($("combine-error").textContent) return;
  if (ticks.length < 2 || ticks.length > 10) { $("combine-error").textContent = "Tick 2 to 10 topics."; return; }
  $("combine-save").disabled = true;
  try {
    const data = await api.post(`/api/teacher/courses/${courseId()}/topics/combine`, { topic_ids: ticks.map((t) => Number(t.value)), name: $("combine-name").value });
    $("combine-name").value = "";
    renderTopics(data);
    $("combine-btn").focus();
  } catch (err) {
    $("combine-error").textContent = err instanceof ApiError ? (err.fieldErrors().name || err.message) : String(err);
  } finally {
    $("combine-save").disabled = false;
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
    if (new URLSearchParams(location.search).get("combine") && !$("combine-btn").hidden) openCombine(true);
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
  const quiz = Number($("quiz-count").value);
  if (!Number.isInteger(quiz) || quiz < 1 || quiz > 10) return pageError("Choose 1 to 10 quiz questions per lesson.");
  if ($("method").value === "own" && $("own-method").value.trim().length < 10) {
    $("own-method").focus();
    return pageError("Describe your own teaching method in at least 10 characters.");
  }
  const button = $("generate-btn");
  button.disabled = true;
  try {
    const job = await api.post(`/api/teacher/courses/${courseId()}/generate`, {
      topic_ids: openTopics($("units")).filter((t) => t.checked).map((t) => Number(t.dataset.topic)),
      options: { method: $("method").value, quiz_questions: quiz, quiz_level: $("quiz-level").value, own_method: $("own-method").value },
    });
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
  $("units").addEventListener("change", changeChoice);
  $("all").addEventListener("change", changeChoice);
  $("method").addEventListener("change", () => { showOwnMethod(); if ($("method").value === "own") $("own-method").focus(); });
  $("combine-btn").addEventListener("click", () => openCombine(true));
  $("combine-cancel").addEventListener("click", () => { openCombine(false); $("combine-btn").focus(); });
  $("combine-list").addEventListener("change", changeCombine);
  $("combine-box").addEventListener("submit", combine);
  loadCourses();
}
