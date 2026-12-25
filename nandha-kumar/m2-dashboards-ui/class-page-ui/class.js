/*
 * Class page of a course: ?course=1
 * Teacher: cover (template or own picture in a chosen ratio), announcements, lessons, people.
 * Student: the same page to read. Data: GET /api/classes/{id}.
 */
import { api, ApiError } from "/ui/core/js/api.js";
import { getUser, requireRole } from "/ui/core/js/auth.js";
import { coverHtml, TEMPLATES } from "/ui/core/js/cover.js";
import { escapeHtml, renderShell } from "/ui/core/js/layout.js";
import { urlFor } from "/ui/core/js/routes.js";

const $ = (id) => document.getElementById(id);
const courseId = Number(new URLSearchParams(location.search).get("course"));
const STATUS = { draft: ["lx-badge", "Draft"], pending: ["lx-badge lx-badge-warning", "Pending"], approved: ["lx-badge lx-badge-success", "Published"], rejected: ["lx-badge lx-badge-danger", "Rejected"] };
const BANNER_RATIO = 2.6;          // narrower pictures are shown whole
let data = null;
let isTeacher = false;

function showError(err) {
  $("page-alert").textContent = err ? (Array.isArray(err.detail) ? err.detail.map((d) => d.msg).join(" ") : err instanceof ApiError ? err.message : String(err.message || err)) : "";
  $("page-alert").hidden = !err;
}
const initials = (name) => name.split(/\s+/).map((p) => p[0]).join("").slice(0, 2).toUpperCase();
const count = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

function showCover() {
  $("cover").innerHTML = coverHtml(data);
  const image = $("cover").querySelector("img");
  image?.addEventListener("load", () => image.parentElement.classList.toggle("is-whole", image.naturalWidth / image.naturalHeight < BANNER_RATIO));
  for (const b of $("templates").children) b.setAttribute("aria-pressed", String(!data.cover && b.dataset.theme === data.theme));
}

function showPosts() {
  $("posts").innerHTML = data.posts.map((p) => `
    <article class="lx-card cp-post">
      <span class="cp-round" aria-hidden="true">${escapeHtml(initials(data.teacher_name))}</span>
      <div><b>${escapeHtml(data.teacher_name)}</b><time datetime="${p.created_at}">${new Date(p.created_at).toLocaleString()}</time></div>
      ${isTeacher ? `<button class="lx-btn lx-btn-ghost lx-btn-sm" type="button" data-drop="${p.id}">Delete</button>` : "<span></span>"}
      <p>${escapeHtml(p.text)}</p>
    </article>`).join("") || `<div class="lx-placeholder">${isTeacher ? "No announcements yet. Write the first one above." : "No announcements yet."}</div>`;
}

function lessonHref(lesson) {
  return isTeacher ? urlFor("lessonReview", { course: courseId, lesson: lesson.id }) : urlFor("lessonView", { course: courseId, lesson: lesson.id });
}

function show() {
  const lessons = data.units.flatMap((u) => u.lessons);
  document.title = `${data.course_name} · LearnX`;
  $("course-name").textContent = data.course_name;
  $("course-meta").textContent = `${data.teacher_name} · ${count(data.enrolled_count, "student")} · ${count(lessons.length, "lesson")}`;
  showCover();
  showPosts();
  const waiting = lessons.filter((l) => l.status !== "approved").length;
  const next = lessons.find((l) => !l.completed);
  $("next-card").innerHTML = isTeacher
    ? `<h2>To do</h2><p>${waiting ? `${count(waiting, "lesson")} waiting for your check.` : lessons.length ? "All lessons are published." : "Upload the syllabus to get lessons."}</p>
       <a class="lx-btn lx-btn-secondary lx-btn-sm" href="${lessons.length ? urlFor("lessonReview", { course: courseId }) : urlFor("syllabusUpload", { course: courseId })}">${lessons.length ? "Review lessons" : "Upload syllabus"}</a>`
    : `<h2>Next lesson</h2>${next ? `<p>${escapeHtml(next.lesson_title)}</p><a class="lx-btn lx-btn-primary lx-btn-sm" href="${lessonHref(next)}">Begin ▶</a>` : "<p>You have finished all lessons.</p>"}`;
  $("work").innerHTML = data.units.map((u) => `
    <section class="cp-unit"><h2>${escapeHtml(u.unit_name)}</h2><ul>${u.lessons.map((l) => {
      const [style, label] = isTeacher ? STATUS[l.status] || ["lx-badge", l.status] : l.completed ? ["lx-badge lx-badge-success", "Completed"] : ["lx-badge lx-badge-muted", "Not started"];
      return `<li><span class="lx-tile" data-tone="indigo"><i class="lx-i" data-icon="play"></i></span><a href="${lessonHref(l)}">${escapeHtml(l.lesson_title)}</a><span class="${style}">${escapeHtml(label)}</span></li>`;
    }).join("")}</ul></section>`).join("") || '<div class="lx-placeholder">No lessons yet.</div>';
  const person = (name) => `<li><span class="cp-round" aria-hidden="true">${escapeHtml(initials(name))}</span>${escapeHtml(name)}</li>`;
  $("people").innerHTML = `
    <section class="cp-people"><h2>Teacher</h2><ul>${person(data.teacher_name)}</ul></section>
    <section class="cp-people"><h2>Virtual teacher</h2><ul><li><span class="cp-round" aria-hidden="true">LX</span>LearnX hologram</li></ul></section>
    <section class="cp-people"><h2>Students (${data.enrolled_count})</h2>${isTeacher
      ? `<ul>${data.students.map(person).join("") || "<li>No student has enrolled yet.</li>"}</ul>` : `<p class="lx-regular">${count(data.enrolled_count, "student")} in this class. Only your teacher sees the names.</p>`}</section>`;
  $("class").hidden = false;
}

function setupTabs() {
  const tabs = [...document.querySelectorAll(".cp-tabs .lx-tab")];
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => {
      for (const t of tabs) {
        t.setAttribute("aria-selected", String(t === tab));
        $(t.getAttribute("aria-controls")).hidden = t !== tab;
      }
    });
    tab.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
      next.focus();
      next.click();
    });
  });
}

/* ---------- Teacher: own picture. The browser cuts it to the chosen ratio before the upload ---------- */
const OUTPUT_WIDTH = 1600;
function setupCrop() {
  const canvas = $("crop");
  const view = { image: null, x: 0.5, y: 0.5 };          // middle of the part, 0..1
  const ratio = () => Number($("ratio").value);
  function part() {
    const { width, height } = view.image;
    const w = Math.min(width, height * ratio()) / Number($("zoom").value);
    const h = w / ratio();
    view.x = Math.min(1 - w / width / 2, Math.max(w / width / 2, view.x));
    view.y = Math.min(1 - h / height / 2, Math.max(h / height / 2, view.y));
    return [view.x * width - w / 2, view.y * height - h / 2, w, h];
  }
  function draw() {
    if (!view.image) return;
    canvas.width = Math.min(OUTPUT_WIDTH, Math.round(1200 * ratio()));
    canvas.height = Math.round(canvas.width / ratio());
    const pen = canvas.getContext("2d");
    pen.fillStyle = "#fff";
    pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.drawImage(view.image, ...part(), 0, 0, canvas.width, canvas.height);
  }
  $("picture").addEventListener("change", async () => {
    const [file] = $("picture").files;
    if (!file) return;
    showError(null);
    try {
      view.image = await createImageBitmap(file);
      Object.assign(view, { x: 0.5, y: 0.5 });
      $("zoom").value = "1";
      $("picture-save").disabled = false;
      $("crop-note").textContent = "Drag the picture, or use the arrow keys, to choose the part.";
      draw();
    } catch { showError(new Error("This file is not a picture that the browser can open.")); }
  });
  for (const id of ["ratio", "zoom"]) $(id).addEventListener("input", draw);
  function move(dx, dy) {
    if (!view.image) return;
    const [, , w, h] = part();
    view.x -= (dx * w) / view.image.width;
    view.y -= (dy * h) / view.image.height;
    draw();
  }
  canvas.addEventListener("pointerdown", (e) => canvas.setPointerCapture(e.pointerId));
  canvas.addEventListener("pointermove", (e) => { if (e.buttons) move(e.movementX / canvas.clientWidth, e.movementY / canvas.clientHeight); });
  canvas.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: [0.05, 0], ArrowRight: [-0.05, 0], ArrowUp: [0, 0.05], ArrowDown: [0, -0.05] }[e.key];
    if (step) { e.preventDefault(); move(...step); }
  });
  $("picture-save").addEventListener("click", async () => {
    $("picture-save").disabled = true;
    try {
      const blob = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.88));
      const form = new FormData();
      form.append("file", blob, "cover.jpg");
      Object.assign(data, await api.upload(`/api/teacher/courses/${courseId}/cover`, form));
      showCover();
      scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) { showError(err); } finally { $("picture-save").disabled = false; }
  });
}

function setupTeacher() {
  $("customize-btn").hidden = false;
  $("customize-btn").addEventListener("click", () => {
    $("customize").hidden = !$("customize").hidden;
    $("customize-btn").setAttribute("aria-expanded", String(!$("customize").hidden));
  });
  $("templates").innerHTML = Object.entries(TEMPLATES).map(([theme, name]) =>
    `<button type="button" data-theme="${theme}">${coverHtml({ theme })}<span>${name}</span></button>`).join("");
  $("templates").addEventListener("click", async (e) => {
    const button = e.target.closest("button");
    if (!button) return;
    try {
      Object.assign(data, await api.put(`/api/teacher/courses/${courseId}/look`, { theme: button.dataset.theme }));
      showCover();
    } catch (err) { showError(err); }
  });
  setupCrop();
  $("post-form").hidden = false;
  $("post-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = $("post-text").value.trim();
    if (!text) { $("post-text").focus(); return; }
    try {
      data.posts.unshift(await api.post(`/api/teacher/courses/${courseId}/posts`, { text }));
      $("post-text").value = "";
      showPosts();
    } catch (err) { showError(err); }
  });
  $("posts").addEventListener("click", async (e) => {
    const drop = e.target.closest("[data-drop]");
    if (!drop) return;
    try {
      await api.del(`/api/teacher/posts/${drop.dataset.drop}`);
      data.posts = data.posts.filter((p) => p.id !== Number(drop.dataset.drop));
      showPosts();
    } catch (err) { showError(err); }
  });
}

const user = requireRole(getUser()?.role === "student" ? "student" : "teacher");
if (user) {
  isTeacher = user.role === "teacher";
  renderShell({ user, active: isTeacher ? "teacherHome" : "studentHome", title: "Class" });
  setupTabs();
  api.get(`/api/classes/${courseId}`).then((answer) => {
    data = answer;
    if (isTeacher) setupTeacher();
    show();
  }).catch(showError);
}
