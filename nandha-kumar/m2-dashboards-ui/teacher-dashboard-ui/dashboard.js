/*
 * Teacher Dashboard (M2-N02).
 * Data: GET /api/teacher/dashboard/summary (M2-P02).
 * "New course" uses POST /api/teacher/courses (M1-P06).
 */
import { api, ApiError } from "/ui/core/js/api.js";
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
  $("stat-topics").textContent = c.topics;
  $("stat-lessons-sub").textContent = `${c.lessons} lessons generated`;
  const percent = c.lessons ? Math.round((c.approved_lessons * 100) / c.lessons) : 0;
  $("approved-percent").textContent = `${percent}%`;
  $("approved-ring").style.setProperty("--p", percent);
  $("approved-ring").setAttribute("aria-label", `${percent}% of the lessons approved`);
  $("hero-note").textContent = c.pending_approvals
    ? `${c.pending_approvals} lesson${c.pending_approvals === 1 ? " is" : "s are"} waiting for your review.`
    : "Nothing is waiting for your review.";
  const steps = [
    ["upload", "Topics from the syllabus", c.topics, c.topics],
    ["spark", "Lessons written by the AI", c.lessons, c.topics],
    ["review", "Approved by you", c.approved_lessons, c.topics],
  ];
  $("flow").innerHTML = steps.map(([icon, label, value, all]) => {
    const part = all ? Math.min(100, Math.round((value * 100) / all)) : 0;
    return `<li><i class="lx-i" data-icon="${icon}" aria-hidden="true"></i><span>${label}</span><b>${value}</b>
      <span class="td-flow-bar" aria-hidden="true"><span style="width:${part}%"></span></span></li>`;
  }).join("");
}

function progressCell(course) {
  if (!course.lesson_count) return '<span class="lx-muted lx-regular">No lessons yet</span>';
  const ok = (course.approved_count / course.lesson_count) * 100;
  const wait = (course.pending_count / course.lesson_count) * 100;
  return `<div class="td-progress" role="img" aria-label="${course.approved_count} approved, ${course.pending_count} waiting">
      <span style="width:${ok}%"></span><span style="width:${wait}%"></span></div>
    <div class="td-progress-label">${course.approved_count} approved · ${course.pending_count} waiting</div>`;
}

function renderCourses(courses) {
  $("courses-loading").hidden = true;
  $("course-count").textContent = courses.length;
  $("courses-empty").hidden = courses.length > 0;
  $("courses-table").hidden = courses.length === 0;
  $("courses-body").innerHTML = courses.map((c) => `
    <tr>
      <td><a href="${urlFor("syllabusUpload", { course: c.id })}"><b>${escapeHtml(c.course_name)}</b></a></td>
      <td>${SYLLABUS_BADGE[c.syllabus_status] || escapeHtml(c.syllabus_status)}</td>
      <td>${c.topic_count}</td>
      <td>${c.lesson_count}</td>
      <td>${progressCell(c)}</td>
    </tr>`).join("");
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
    const data = await api.get("/api/teacher/dashboard/summary");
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
      const body = { course_name: value };
      const desc = $("course-desc").value.trim();
      if (desc) body.description = desc;
      await api.post("/api/teacher/courses", body);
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

function init() {
  setupNewCourse();
  load();
}

const user = requireRole("teacher");
if (user) {
  renderShell({ user, active: "teacherHome", title: "Dashboard" });
  $("hero-review").href = urlFor("lessonReview");
  document.getElementById("greeting").textContent = `Welcome, ${user.name}`;
  init();
}
