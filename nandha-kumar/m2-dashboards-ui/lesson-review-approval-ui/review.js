/*
 * Lesson Review & Approval screen.
 * M2-N05: unit sidebar with status filter, editable lesson form, Save draft.
 * APIs (M2-P05): GET /api/teacher/courses/{id}/lessons,
 * GET/PATCH /api/teacher/lessons/{id}.
 */
import { api, ApiError } from "/ui/core/js/api.js";
import { requireRole } from "/ui/core/js/auth.js";
import { urlFor } from "/ui/core/js/routes.js";
import { renderShell, escapeHtml } from "/ui/core/js/layout.js";

const $ = (id) => document.getElementById(id);
const STATUS = {
  draft: ["lx-badge", "Draft"],
  pending: ["lx-badge lx-badge-warning", "Pending"],
  approved: ["lx-badge lx-badge-success", "Approved"],
  rejected: ["lx-badge lx-badge-danger", "Rejected"],
};
export const state = { courseId: null, lessons: [], filter: "all", current: null, dirty: false };

export function showError(box, err) {
  if (!err) { $(box).hidden = true; return; }
  $(box).textContent = err instanceof ApiError
    ? (Array.isArray(err.detail) ? err.detail.map((d) => d.msg.replace(/^Value error, /, "")).join(" · ") : err.message)
    : String(err);
  $(box).hidden = false;
}

/* ---------- Sidebar ---------- */
function renderQueue(units) {
  const items = units.flatMap((u) => u.lessons.map((l) => ({ ...l, unit: u.unit_name })));
  state.lessons = items;
  $("queue-loading").hidden = true;
  $("queue-empty").hidden = items.length > 0;
  const shown = items.filter((l) => state.filter === "all" || l.status === state.filter);
  $("queue-count").textContent = shown.length;
  let html = "";
  let unit = null;
  for (const l of shown) {
    if (l.unit !== unit) { unit = l.unit; html += `<div class="rv-unit">${escapeHtml(unit)}</div>`; }
    html += `<button class="rv-item" type="button" data-id="${l.id}" ${state.current && state.current.id === l.id ? 'aria-current="true"' : ""}>
      <span>${escapeHtml(l.lesson_title)}</span><span class="rv-dot" data-status="${l.status}" title="${l.status}"></span></button>`;
  }
  $("queue").innerHTML = html;
}

export async function loadQueue() {
  if (!state.courseId) return;
  $("queue-loading").hidden = false;
  try {
    const data = await api.get(`/api/teacher/courses/${state.courseId}/lessons`);
    renderQueue(data.units);
    showTranslations();
    // published lessons are locked, so only drafts can be combined
    $("combine-link").hidden = data.units.flatMap((u) => u.lessons).filter((l) => l.status !== "approved").length < 2;
    $("combine-link").href = urlFor("syllabusUpload", { course: state.courseId, combine: 1 });
  } catch (err) {
    $("queue-loading").hidden = true;
    showError("page-alert", err);
  }
}

/* Approved lessons are translated in the background; the line disappears when all are ready. */
let translationTimer = 0;
async function showTranslations() {
  clearTimeout(translationTimer);
  const courseId = state.courseId;
  try {
    const t = await api.get(`/api/teacher/courses/${courseId}/translations`);
    if (courseId !== state.courseId) return;
    const left = t.approved * 2 - t.tamil - t.telugu;
    $("translations").hidden = !left;
    $("translations").textContent = `Student languages: Tamil ${t.tamil} of ${t.approved}, Telugu ${t.telugu} of ${t.approved} lessons ready. `
      + (t.message || (t.waiting ? "The others are being prepared." : "The others are prepared when a student asks for them."));
    if (left && t.waiting) translationTimer = setTimeout(showTranslations, 10000);
  } catch { $("translations").hidden = true; }        // only extra information
}

/* ---------- Editor ---------- */
function quizHtml(quiz) {
  const qs = quiz.length ? quiz : [{ question: "", options: ["", "", "", ""], answer: 0 }];
  return qs.map((q, i) => `
    <div class="rv-q" data-q="${i}">
      <div class="rv-q-head"><label class="lx-label" for="q${i}">Question ${i + 1}</label>
        <button class="lx-btn lx-btn-ghost lx-btn-sm" type="button" data-drop="${i}" aria-label="Remove question ${i + 1}">Remove</button></div>
      <input class="lx-input" id="q${i}" data-field="question" value="${escapeHtml(q.question)}">
      <div class="rv-q-opts">
        ${q.options.map((o, j) => `
          <label class="rv-opt">
            <input type="radio" name="ans${i}" value="${j}" ${q.answer === j ? "checked" : ""} aria-label="Option ${j + 1} is correct">
            <input class="lx-input" data-opt="${j}" value="${escapeHtml(o)}" aria-label="Question ${i + 1} option ${j + 1}">
          </label>`).join("")}
      </div>
    </div>`).join("");
}

const MAX_QUESTIONS = 10;
/* The questions as they are in the form now, with empty ones. */
const readQuiz = () => [...document.querySelectorAll(".rv-q")].map((q) => ({
  question: q.querySelector('[data-field="question"]').value.trim(),
  options: [...q.querySelectorAll("[data-opt]")].map((o) => o.value.trim()),
  answer: Number((q.querySelector('input[type="radio"]:checked') || { value: 0 }).value),
}));
function changeQuiz(quiz) {
  $("quiz").innerHTML = quizHtml(quiz);
  $("add-question").disabled = quiz.length >= MAX_QUESTIONS;
  state.dirty = true;
  $("saved-note").textContent = "Unsaved changes";
}

function setLocked(locked) {
  $("add-question").hidden = locked;
  for (const b of document.querySelectorAll("[data-drop]")) b.hidden = locked;
  for (const el of $("editor").querySelectorAll("input, textarea")) el.disabled = locked;
  $("save-btn").hidden = locked;
}

export function fillEditor(lesson) {
  state.current = lesson;
  state.dirty = false;
  const c = lesson.content;
  $("pick-note").hidden = true;
  $("editor").hidden = false;
  $("ed-path").textContent = `${lesson.course_name} › ${lesson.unit_name} › ${lesson.topic_name}`;
  $("f-title").value = lesson.lesson_title;
  const [cls, label] = STATUS[lesson.status] || ["lx-badge", lesson.status];
  $("ed-status").className = cls;
  $("ed-status").textContent = lesson.locked ? `${label} · locked` : label;
  $("ed-feedback").hidden = !(lesson.status === "rejected" && lesson.feedback);
  $("ed-feedback").textContent = lesson.feedback ? `Rejected: ${lesson.feedback}` : "";
  $("ed-locked").hidden = !lesson.locked;
  $("f-explanation").value = c.explanation;
  $("f-ex1").value = c.examples[0] || "";
  $("f-ex2").value = c.examples[1] || "";
  $("f-activities").value = c.activities.join("\n");
  $("quiz").innerHTML = quizHtml(c.quiz);
  $("add-question").disabled = c.quiz.length >= MAX_QUESTIONS;
  $("f-script").value = c.spoken_script;
  $("saved-note").textContent = `Last updated ${new Date(lesson.updated_at).toLocaleString()}`;
  showError("ed-error", null);
  setLocked(lesson.locked);
  for (const b of document.querySelectorAll(".rv-item")) {
    b.toggleAttribute("aria-current", Number(b.dataset.id) === lesson.id);
    if (Number(b.dataset.id) === lesson.id) b.setAttribute("aria-current", "true");
  }
  const url = new URL(location.href);
  url.searchParams.set("course", lesson.course_id);
  url.searchParams.set("lesson", lesson.id);
  history.replaceState(null, "", url);
  document.dispatchEvent(new CustomEvent("lx:lesson", { detail: lesson }));
}

export async function openLesson(id) {
  if (state.dirty && !confirmDiscard()) return;
  try {
    fillEditor(await api.get(`/api/teacher/lessons/${id}`));
  } catch (err) {
    showError("page-alert", err);
  }
}

function confirmDiscard() {
  $("saved-note").textContent = "You have unsaved changes. Save them, or click the lesson again to discard.";
  state.dirty = false;
  return false;
}

export function collectForm() {
  const quiz = readQuiz().filter((q) => q.question || q.options.some(Boolean));
  return {
    lesson_title: $("f-title").value.trim(),
    explanation: $("f-explanation").value.trim(),
    examples: [$("f-ex1").value, $("f-ex2").value],
    activities: $("f-activities").value.split("\n"),
    quiz,
    spoken_script: $("f-script").value.trim(),
  };
}

export async function save() {
  if (!state.current) return null;
  const button = $("save-btn");
  button.disabled = true;
  showError("ed-error", null);
  try {
    const lesson = await api.patch(`/api/teacher/lessons/${state.current.id}`, collectForm());
    fillEditor(lesson);
    $("saved-note").textContent = "Saved.";
    await loadQueue();
    return lesson;
  } catch (err) {
    showError("ed-error", err);
    return null;
  } finally {
    button.disabled = false;
  }
}

async function loadCourses() {
  const params = new URLSearchParams(location.search);
  try {
    const courses = await api.get("/api/teacher/courses");
    if (!courses.length) { $("course").innerHTML = '<option value="">No courses</option>'; return; }
    const wanted = Number(params.get("course")) || courses[0].id;
    $("course").innerHTML = courses.map((c) =>
      `<option value="${c.id}" ${c.id === wanted ? "selected" : ""}>${escapeHtml(c.course_name)}</option>`).join("");
    state.courseId = Number($("course").value);
    await loadQueue();
    const lessonId = Number(params.get("lesson")) || (state.lessons.find((l) => l.status !== "approved") || state.lessons[0] || {}).id;
    if (lessonId) await openLesson(lessonId);
  } catch (err) {
    showError("page-alert", err);
  }
}

const user = requireRole("teacher");
if (user) {
  renderShell({ user, active: "lessonReview", title: "Lesson Review" });
  $("course").addEventListener("change", async () => {
    state.courseId = Number($("course").value);
    state.current = null;
    $("editor").hidden = true;
    $("pick-note").hidden = false;
    await loadQueue();
  });
  const filterTabs = [...document.querySelectorAll(".rv-filter .lx-tab")];
  filterTabs.forEach((tab, i) => {
    tab.addEventListener("click", () => {
      state.filter = tab.dataset.filter;
      for (const t of filterTabs) t.setAttribute("aria-selected", String(t === tab));
      loadQueue();
    });
    // Left and right arrow keys move between the filters, as on the login role tabs.
    tab.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const next = filterTabs[(i + (e.key === "ArrowRight" ? 1 : filterTabs.length - 1)) % filterTabs.length];
      next.focus();
      next.click();
    });
  });
  $("queue").addEventListener("click", (e) => {
    const item = e.target.closest(".rv-item");
    if (item) openLesson(Number(item.dataset.id));
  });
  $("editor").addEventListener("input", () => { state.dirty = true; $("saved-note").textContent = "Unsaved changes"; });
  $("save-btn").addEventListener("click", save);
  $("add-question").addEventListener("click", () => {
    const quiz = [...readQuiz(), { question: "", options: ["", "", "", ""], answer: 0 }];
    changeQuiz(quiz);
    $(`q${quiz.length - 1}`).focus();
  });
  $("quiz").addEventListener("click", (e) => {
    const drop = e.target.closest("[data-drop]");
    if (drop) changeQuiz(readQuiz().filter((_, i) => i !== Number(drop.dataset.drop)));
  });
  loadCourses();
}
