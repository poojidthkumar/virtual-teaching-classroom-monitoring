/*
 * Library: the documents of the Reading Room website. GET /api/library.
 * A document opens on the website in a new tab.
 */
import { api } from "/ui/core/js/api.js";
import { requireRole } from "/ui/core/js/auth.js";
import { escapeHtml, renderShell } from "/ui/core/js/layout.js";

const $ = (id) => document.getElementById(id);
const TONES = 5;
let books = [];
let kinds = [];
let kind = "";

function show() {
  const words = $("search").value.toLowerCase().split(/\s+/).filter(Boolean);
  // "Deep-Learning" is found with "deep learning"
  const found = books.filter((b) => (!kind || b.category === kind) && words.every((w) => `${b.title} ${b.category}`.toLowerCase().replaceAll("-", " ").includes(w.replaceAll("-", " "))));
  const sort = $("sort").value;
  if (sort === "title") found.sort((a, b) => a.title.localeCompare(b.title));
  if (sort === "pages") found.sort((a, b) => b.pages - a.pages);
  $("count").textContent = found.length ? `${found.length} of ${books.length} documents` : "No document found. Try another word or category.";
  $("shelf").innerHTML = found.map((b) => `<li><a class="lb-book" data-tone="${kinds.indexOf(b.category) % TONES}" href="${escapeHtml(b.url)}" target="_blank" rel="noopener noreferrer">
    <span class="lb-cover">${escapeHtml(b.title.replaceAll("-", " "))}</span><small><span>${escapeHtml(b.category)}</span><span>${b.pages} page${b.pages === 1 ? "" : "s"}</span></small></a></li>`).join("");
}

function showKinds() {
  $("kinds").innerHTML = ["", ...kinds].map((k) => `<button type="button" data-kind="${escapeHtml(k)}" aria-pressed="${k === kind}">${escapeHtml(k || "All")}</button>`).join("");
}

const user = requireRole("student", "teacher", "admin");
if (user) {
  renderShell({ user, active: "library", title: "Library" });
  document.querySelector(".lb-find").addEventListener("submit", (e) => e.preventDefault());
  $("search").addEventListener("input", show);
  $("sort").addEventListener("change", show);
  $("kinds").addEventListener("click", (e) => {
    const button = e.target.closest("[data-kind]");
    if (!button) return;
    kind = button.dataset.kind;
    for (const b of $("kinds").children) b.setAttribute("aria-pressed", String(b === button));
    show();
  });
  api.get("/api/library").then((library) => {
    books = library.documents;
    kinds = [...new Set(books.map((b) => b.category))].sort();
    $("site").href = library.site;
    $("site").hidden = false;
    showKinds();
    show();
  }).catch((err) => {
    $("count").textContent = "";
    $("page-alert").textContent = err.message;
    $("page-alert").hidden = false;
  });
}
