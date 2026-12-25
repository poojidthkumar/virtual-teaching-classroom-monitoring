/*
 * Student Dashboard (M2-K03): Continue Learning bar, progress stats and
 * the course cards grid. Data: GET /api/student/dashboard (M2-P04).
 */
import { api, ApiError } from "/ui/core/js/api.js";
import { requireRole } from "/ui/core/js/auth.js";
import { renderShell, escapeHtml } from "/ui/core/js/layout.js";
import { coverHtml } from "/ui/core/js/cover.js";
import { ROUTES, urlFor } from "/ui/core/js/routes.js";

const $ = (id) => document.getElementById(id);

export function lessonLink(courseId, lessonId) {
  if (!ROUTES.lessonView.ready) return null;
  return urlFor("lessonView", lessonId ? { course: courseId, lesson: lessonId } : { course: courseId });
}

export function showError(err) {
  $("page-alert").textContent = err instanceof ApiError ? err.message : String(err);
  $("page-alert").hidden = false;
}

function setRing(el, percent) {
  el.style.setProperty("--p", percent);
  $("continue-percent").textContent = `${percent}%`;
  el.setAttribute("aria-valuenow", String(percent));
}

function renderContinue(c) {
  $("continue").hidden = !c;
  if (!c) return;
  $("continue-lesson").textContent = c.lesson_title;
  $("continue-meta").textContent = `${c.course_name} · ${c.unit_name}`;
  setRing($("continue-bar"), c.percent);
  try {
    // Show the teacher chosen in the lesson view
    const teacher = localStorage.getItem("learnx.teacher");
    if (["male", "female", "photo"].includes(teacher)) {
      $("continue-teacher").src = $("continue-teacher").src.replace("teacher-hologram", `teacher-${teacher}`);
    }
  } catch { /* storage is blocked: keep the default teacher */ }
  const href = lessonLink(c.course_id, c.lesson_id);
  const btn = $("continue-btn");
  if (href) { btn.href = href; btn.removeAttribute("aria-disabled"); btn.title = ""; }
  else { btn.removeAttribute("href"); btn.setAttribute("aria-disabled", "true"); btn.title = "The Lesson View screen arrives in M2-K05"; }
}

export function courseCard(c) {
  const href = c.enrolled ? lessonLink(c.id) : null;
  return `
    <article class="lx-card sd-card${c.coming_soon ? " sd-soon" : ""}" data-course="${c.id}">
      ${coverHtml(c)}
      ${c.coming_soon ? '<span class="sd-ribbon">Coming soon</span>' : ""}
      <h3>${escapeHtml(c.course_name)}</h3>
      <div class="sd-card-meta"><i class="lx-i" data-icon="people" aria-hidden="true"></i> ${escapeHtml(c.teacher_name)} ${c.coming_soon ? "" : ` · ${c.approved_lessons} approved lesson${c.approved_lessons === 1 ? "" : "s"}`}</div>
      <div class="sd-card-meta">${c.enrolled_count} student${c.enrolled_count === 1 ? "" : "s"} enrolled</div>
      ${c.coming_soon ? '<p class="sd-card-meta sd-soon-note">Your teacher is still checking the lessons.</p>' : ""}
      ${c.enrolled && !c.coming_soon ? `
        <div class="sd-card-progress">
          <div class="sd-bar" role="progressbar" aria-label="${escapeHtml(c.course_name)} progress" aria-valuenow="${c.percent}" aria-valuemin="0" aria-valuemax="100"><span style="width:${c.percent}%"></span></div>
          <b>${c.percent}%</b>
        </div>
        <div class="sd-card-meta">${c.completed_lessons} of ${c.approved_lessons} completed</div>` : ""}
      <div class="sd-card-foot" data-actions>
        ${c.enrolled && !c.coming_soon ? (href ? `<a class="lx-btn lx-btn-primary lx-btn-sm" href="${href}">Open course</a><a class="lx-btn lx-btn-secondary lx-btn-sm" href="${urlFor("classPage", { course: c.id })}">Class page</a>`
                             : '<span class="lx-badge lx-badge-muted" title="Arrives in M2-K05">Lesson view soon</span>') : ""}
      </div>
    </article>`;
}

export async function loadDashboard() {
  try {
    const d = await api.get("/api/student/dashboard");
    $("courses-loading").hidden = true;
    $("st-courses").textContent = d.counts.enrolled_courses;
    $("st-lessons").textContent = d.counts.available_lessons;
    $("st-done").textContent = d.counts.completed_lessons;
    $("st-percent").textContent = `${d.counts.overall_percent}%`;
    renderContinue(d.continue_learning);
    $("courses-empty").hidden = d.courses.length > 0;
    $("courses").innerHTML = d.courses.map(courseCard).join("");
    document.dispatchEvent(new CustomEvent("lx:student-dashboard", { detail: d }));
    return d;
  } catch (err) {
    $("courses-loading").hidden = true;
    showError(err);
    return null;
  }
}

const user = requireRole("student");
if (user) {
  renderShell({ user, active: "studentHome", title: "My Dashboard" });
  $("greeting").textContent = `Welcome, ${user.name.split(" ")[0]}`;
  loadDashboard();
}
