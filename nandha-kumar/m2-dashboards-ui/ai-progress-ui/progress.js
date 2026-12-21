/*
 * AI Generation Progress (M2-N04): checklist Read → Topics → Lessons → Review.
 * Polls GET /api/teacher/generation-jobs/{id} (M2-P03) until the job ends.
 * Opened as ?job=<id>, or ?course=<id> for the course's latest job.
 */
import { api, ApiError } from "/ui/core/js/api.js";
import { requireRole } from "/ui/core/js/auth.js";
import { renderShell, escapeHtml } from "/ui/core/js/layout.js";
import { ROUTES, urlFor } from "/ui/core/js/routes.js";

const POLL_MS = 1500;
const $ = (id) => document.getElementById(id);
const ICON = { done: "✓", active: '<span class="lx-spinner" style="width:18px;height:18px"></span>', waiting: "•", failed: "✕" };
const STATUS_BADGE = {
  queued: ["lx-badge", "Queued"],
  running: ["lx-badge lx-badge-warning lx-live", '<span class="lx-dot"></span>Running'],
  completed: ["lx-badge lx-badge-success", "Completed"],
  failed: ["lx-badge lx-badge-danger", "Failed"],
};
let timer = null;

function pageError(err) {
  $("page-alert").textContent = err instanceof ApiError ? err.message : String(err);
  $("page-alert").hidden = false;
}

function render(job) {
  const [cls, label] = STATUS_BADGE[job.status] || ["lx-badge", job.status];
  $("job-status").className = cls;
  $("job-status").innerHTML = label;
  $("percent").textContent = `${job.percent}%`;
  $("bar-fill").style.width = `${job.percent}%`;
  $("bar").setAttribute("aria-valuenow", String(job.percent));
  $("steps").innerHTML = job.steps.map((s) =>
    `<li data-state="${s.state}"><span class="gp-icon" aria-hidden="true">${ICON[s.state] || "•"}</span><span>${escapeHtml(s.label)}</span></li>`).join("");
  $("current").textContent = job.current_topic ? `Writing: ${job.current_topic}` : "";
  $("c-total").textContent = job.total_topics;
  $("c-done").textContent = job.done_topics;
  $("c-failed").textContent = job.failed_topics;
  $("job-error").hidden = !job.error;
  $("job-error").textContent = job.error ? `Last problem: ${job.error}` : "";

  const finished = job.status === "completed" || job.status === "failed";
  $("actions").hidden = !finished;
  if (finished) {
    $("subtitle").textContent = job.done_topics
      ? `${job.done_topics} lesson${job.done_topics === 1 ? "" : "s"} drafted and waiting for your review.`
      : "No lessons were drafted. Check the problem below and try again.";
    $("back-link").href = urlFor("syllabusUpload", { course: job.course_id });
    const review = $("review-link");
    if (ROUTES.lessonReview.ready && job.done_topics) {
      review.href = urlFor("lessonReview", { course: job.course_id });
      review.removeAttribute("aria-disabled");
    } else {
      review.removeAttribute("href");
      review.setAttribute("aria-disabled", "true");
      review.title = job.done_topics ? "Lesson Review screen arrives in M2-N05" : "No lessons to review";
    }
  }
  return finished;
}

async function poll(path) {
  try {
    const job = await api.get(path);
    if (!render(job)) timer = setTimeout(() => poll(`/api/teacher/generation-jobs/${job.id}`), POLL_MS);
  } catch (err) {
    pageError(err);
  }
}

const user = requireRole("teacher");
if (user) {
  renderShell({ user, active: "aiProgress", title: "AI Generation" });
  const params = new URLSearchParams(location.search);
  if (params.get("job")) poll(`/api/teacher/generation-jobs/${encodeURIComponent(params.get("job"))}`);
  else if (params.get("course")) poll(`/api/teacher/courses/${encodeURIComponent(params.get("course"))}/generation-jobs/latest`);
  else pageError("Start lesson generation from the Syllabus Upload screen.");
  window.addEventListener("pagehide", () => clearTimeout(timer));
}
