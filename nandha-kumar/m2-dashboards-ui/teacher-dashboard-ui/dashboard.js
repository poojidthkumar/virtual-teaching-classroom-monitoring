/*
 * Teacher Dashboard (M2-N02).
 * Data: GET /api/teacher/dashboard/summary (M2-P02).
 * "New course" and "Remove" use /api/teacher/courses (M1-P06).
 */
import { api, ApiError } from "/ui/core/js/api.js";
import { askConfirm } from "/ui/core/js/confirm.js";
import { coverHtml } from "/ui/core/js/cover.js";
import { requireRole } from "/ui/core/js/auth.js";
import { renderShell, escapeHtml } from "/ui/core/js/layout.js";
import { urlFor } from "/ui/core/js/routes.js";

const $ = (id) => document.getElementById(id);
const SYLLABUS_BADGE = {
  pending: '<span class="lx-badge lx-badge-muted">Not uploaded</span>',
  uploaded: '<span class="lx-badge">Uploaded</span>',
  analyzed: '<span class="lx-badge lx-badge-success">Analyzed</span>',
};

function showPageError(err) {
  const box = $("page-alert");
  box.textContent = err instanceof ApiError
    ? `${err.message}${err.requestId ? ` (request ${err.requestId})` : ""}`
    : "Could not load the dashboard. Please refresh the page.";
  box.hidden = false;
}

function renderStats(c) {
  $("stat-courses").textContent = c.courses;
  $("stat-courses-sub").textContent = c.courses_without_syllabus
    ? `${c.courses_without_syllabus} without a syllabus` : "All have a syllabus";
  $("stat-pending").textContent = c.pending_approvals;
  $("stat-approved").textContent = c.approved_lessons;
  $("stat-students").textContent = c.enrolled_students;
  $("hero-note").textContent = c.pending_approvals
    ? `${c.pending_approvals} lesson${c.pending_approvals === 1 ? " is" : "s are"} waiting for your review.`
    : "Nothing is waiting for your review.";
}

/* Opens Live Monitoring with this course and starts it. */
const startUrl = (c) => urlFor("liveMonitoring", { course: c.id, start: 1 });

function renderStartMenu(courses) {
  $("start-class").hidden = !courses.length;
  $("start-list").innerHTML = courses.map((c) => `<li><a href="${startUrl({ id: c.id })}">${escapeHtml(c.course_name)}</a></li>`).join("");
}

function renderCourses(courses) {
  $("courses-loading").hidden = true;
  $("course-count").textContent = courses.length;
  $("courses-empty").hidden = courses.length > 0;
  $("courses-body").innerHTML = courses.map((c) => {
    const name = escapeHtml(c.course_name);
    const page = urlFor("classPage", { course: c.id });
    return `
    <article class="td-card">
      <a href="${page}" tabindex="-1" aria-hidden="true">${coverHtml(c)}</a>
      <div class="td-card-body">
        <h3><a href="${page}">${name}</a></h3>
        <p>${SYLLABUS_BADGE[c.syllabus_status] || escapeHtml(c.syllabus_status)}</p>
        <dl><div><dt>Topics</dt><dd>${c.topic_count}</dd></div><div><dt>Lessons</dt><dd>${c.lesson_count}</dd></div><div><dt>Students</dt><dd>${c.enrolled_count}</dd></div></dl>
      </div>
      <div class="td-card-foot">
        <a class="lx-btn lx-btn-success lx-btn-sm td-go" href="${startUrl(c)}" aria-label="Start the class ${name}">▶ Start class</a>
        <a class="lx-btn lx-btn-secondary lx-btn-sm" href="${urlFor("syllabusUpload", { course: c.id })}">Syllabus</a>
        <a class="lx-btn lx-btn-secondary lx-btn-sm" href="${urlFor("lessonReview", { course: c.id })}">Lessons</a>
        <button class="lx-btn lx-btn-ghost lx-btn-sm td-remove" type="button" data-remove="${c.id}" data-name="${name}" data-students="${c.enrolled_count}">Remove</button>
      </div>
    </article>`;
  }).join("");
}

function renderAlerts(alerts) {
  const list = $("alerts-list");
  const warnings = alerts.filter((a) => a.level === "warning").length;
  $("alert-count").hidden = warnings === 0;
  $("alert-count").textContent = warnings;
  list.innerHTML = alerts.length
    ? alerts.map((a) => `<li class="lx-alert ${a.level === "warning" ? "lx-alert-warning" : ""}">${escapeHtml(a.message)}</li>`).join("")
    : '<li class="lx-alert lx-alert-success">Nothing needs your attention.</li>';
}

async function load() {
  try {
    const [data, all] = await Promise.all([api.get("/api/teacher/dashboard/summary"), api.get("/api/teacher/courses")]);
    renderStartMenu(all);
    renderStats(data.counts);
    renderCourses(data.courses);
    renderAlerts(data.alerts);
  } catch (err) {
    $("courses-loading").hidden = true;
    showPageError(err);
  }
}

function setupNewCourse() {
  const form = $("new-course-form");
  const name = $("course-name");
  const error = $("course-name-error");
  const open = (show) => {
    form.hidden = !show;
    if (show) name.focus();
    else { form.reset(); error.textContent = ""; name.removeAttribute("aria-invalid"); }
  };
  $("new-course-btn").addEventListener("click", () => open(form.hidden));
  $("course-cancel").addEventListener("click", () => open(false));

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const value = name.value.trim();
    if (value.length < 2) {
      error.textContent = "Course name must contain at least 2 characters.";
      name.setAttribute("aria-invalid", "true");
      return;
    }
    const save = $("course-save");
    save.disabled = true;
    try {
      await api.post("/api/teacher/courses", { course_name: value });
      open(false);
      await load();
    } catch (err) {
      error.textContent = err instanceof ApiError ? (err.fieldErrors().course_name || err.message) : "Could not create the course.";
      name.setAttribute("aria-invalid", "true");
    } finally {
      save.disabled = false;
    }
  });
}

async function removeCourse({ remove, name, students }) {
  const people = Number(students) ? ` ${students} enrolled student${students === "1" ? "" : "s"} will lose it.` : "";
  const sure = await askConfirm({
    title: `Remove ${name}?`, text: `Its syllabus, topics and all lessons are deleted for good.${people}`,
    word: "REMOVE", action: "Remove course", danger: true,
  });
  if (!sure) return;
  try {
    await api.del(`/api/teacher/courses/${remove}`);
    await load();
  } catch (err) {
    showPageError(err);
  }
}

function init() {
  $("courses-body").addEventListener("click", (e) => {
    const button = e.target.closest("[data-remove]");
    if (button) removeCourse(button.dataset);
  });
  setupNewCourse();
  const menu = $("start-class");
  document.addEventListener("click", (e) => { if (!menu.contains(e.target)) menu.open = false; });
  menu.addEventListener("keydown", (e) => { if (e.key === "Escape") { menu.open = false; menu.querySelector("summary").focus(); } });
  load();
}

const user = requireRole("teacher");
if (user) {
  renderShell({ user, active: "teacherHome", title: "Dashboard" });
  $("hero-review").href = urlFor("lessonReview");
  document.getElementById("greeting").textContent = `Welcome, ${user.name}`;
  init();
}
