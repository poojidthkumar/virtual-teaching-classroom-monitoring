/*
 * Course enrollment and approved-only lessons (M2-K04).
 * - "Browse courses": GET /api/student/courses/catalog, Enroll button
 * - Enrolled cards: "Lessons" toggle lists APPROVED lessons only
 *   (GET /api/student/courses/{id}/lessons) and "Leave course"
 */
import { api } from "/ui/core/js/api.js";
import { escapeHtml } from "/ui/core/js/layout.js";
import { courseCard, loadDashboard, lessonLink, showError } from "./dashboard.js";

const $ = (id) => document.getElementById(id);

async function loadCatalog() {
  try {
    const catalog = (await api.get("/api/student/courses/catalog")).filter((c) => !c.enrolled);
    $("catalog-empty").hidden = catalog.length > 0;
    $("catalog").innerHTML = catalog.map(courseCard).join("");
    for (const card of $("catalog").querySelectorAll("[data-course]")) {
      card.querySelector("[data-actions]").innerHTML =
        `<button class="lx-btn lx-btn-primary lx-btn-sm" type="button" data-enroll="${card.dataset.course}">+ Enroll</button>`;
    }
  } catch (err) {
    showError(err);
  }
}

function addCardControls() {
  for (const card of $("courses").querySelectorAll("[data-course]")) {
    const actions = card.querySelector("[data-actions]");
    actions.insertAdjacentHTML("beforeend", `
      <button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" data-toggle="${card.dataset.course}" aria-expanded="false">Lessons ▾</button>
      <button class="lx-btn lx-btn-ghost lx-btn-sm" type="button" data-leave="${card.dataset.course}">Leave course</button>`);
    card.insertAdjacentHTML("beforeend", '<div class="sd-lessons" hidden></div>');
  }
}

async function toggleLessons(button) {
  const card = button.closest("[data-course]");
  const box = card.querySelector(".sd-lessons");
  const open = box.hidden;
  button.setAttribute("aria-expanded", String(open));
  button.textContent = open ? "Lessons ▴" : "Lessons ▾";
  box.hidden = !open;
  if (!open || box.dataset.loaded) return;
  box.innerHTML = '<div class="lx-loading"><span class="lx-spinner"></span>Loading lessons...</div>';
  try {
    const data = await api.get(`/api/student/courses/${card.dataset.course}/lessons`);
    box.dataset.loaded = "1";
    box.innerHTML = data.units.length ? `
      <div class="sd-approved-note">✓ Showing teacher-approved lessons only</div>
      ${data.units.map((u) => `
        <div class="sd-lessons-unit">${escapeHtml(u.unit_name)}</div>
        <ul>${u.lessons.map((l) => {
          const href = lessonLink(data.course_id, l.id);
          const title = escapeHtml(l.lesson_title);
          return `<li><span class="sd-tick" data-done="${l.completed}" aria-label="${l.completed ? "Completed" : "Not completed"}">✓</span>
            ${href ? `<a href="${href}">${title}</a>` : `<span>${title}</span>`}</li>`;
        }).join("")}</ul>`).join("")}`
      : '<p class="lx-muted lx-regular">No approved lessons yet. Your teacher is still reviewing them.</p>';
  } catch (err) {
    box.innerHTML = "";
    showError(err);
  }
}

async function refresh() {
  await loadDashboard();
  await loadCatalog();
}

document.addEventListener("lx:student-dashboard", addCardControls);

document.querySelector("main").addEventListener("click", async (e) => {
  const enroll = e.target.closest("[data-enroll]");
  const leave = e.target.closest("[data-leave]");
  const toggle = e.target.closest("[data-toggle]");
  try {
    if (enroll) {
      enroll.disabled = true;
      enroll.textContent = "Enrolling...";
      await api.post(`/api/student/courses/${enroll.dataset.enroll}/enroll`);
      await refresh();
    } else if (leave) {
      if (leave.dataset.confirm !== "1") {
        leave.dataset.confirm = "1";
        leave.textContent = "Click again to leave";
        setTimeout(() => { leave.dataset.confirm = ""; leave.textContent = "Leave course"; }, 4000);
        return;
      }
      await api.del(`/api/student/courses/${leave.dataset.leave}/enroll`);
      await refresh();
    } else if (toggle) {
      await toggleLessons(toggle);
    }
  } catch (err) {
    showError(err);
    if (enroll) { enroll.disabled = false; enroll.textContent = "+ Enroll"; }
  }
});

loadCatalog();
