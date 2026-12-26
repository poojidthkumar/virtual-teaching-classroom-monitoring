/* Input window of the admin console. save(values) may throw; the reason is then shown and the window stays open. */
import { ApiError } from "/ui/core/js/api.js";
import { escapeHtml } from "/ui/core/js/layout.js";

export const message = (err) => (err instanceof ApiError && Array.isArray(err.detail) ? Object.entries(err.fieldErrors()).map(([k, v]) => `${k}: ${v}`).join(". ") : err.message || String(err));

/* fields: [{ name, label, type: text|long|number|decimal|yesno|date|time|email|password, value, required, choices, max, hint }] */
export function openForm({ title, fields, action = "Save", save }) {
  const box = document.createElement("dialog");
  box.className = "lx-confirm ad-form";
  box.setAttribute("aria-labelledby", "ad-form-title");
  box.innerHTML = `<form novalidate><h2 id="ad-form-title">${escapeHtml(title)}</h2>${fields.map((f) => {
    const value = f.value ?? "";
    const common = `id="ad-${f.name}" name="${f.name}" ${f.required ? "required" : ""}`;
    const options = f.choices || (f.type === "yesno" ? [["true", "Yes"], ["false", "No"]] : null);
    const input = options
      ? `<select class="lx-select" ${common}>${f.required ? "" : '<option value="">–</option>'}${options.map((o) => [].concat(o)).map(([v, text = v]) => `<option value="${escapeHtml(v)}" ${String(value) === v ? "selected" : ""}>${escapeHtml(text)}</option>`).join("")}</select>`
      : f.type === "long" ? `<textarea class="lx-textarea" ${common}>${escapeHtml(value)}</textarea>`
        : `<input class="lx-input" ${common} type="${{ number: "number", decimal: "number", date: "date", time: "datetime-local", email: "email", password: "password" }[f.type] || "text"}" ${f.type === "decimal" ? 'step="any"' : ""} ${f.type === "time" ? 'step="1"' : ""} ${f.max ? `maxlength="${f.max}"` : ""} autocomplete="off" value="${escapeHtml(value)}">`;
    return `<div class="lx-field"><label class="lx-label" for="ad-${f.name}">${escapeHtml(f.label)}${f.required ? " *" : ""}</label>${input}${f.hint ? `<small>${escapeHtml(f.hint)}</small>` : ""}</div>`;
  }).join("")}<p class="lx-field-error" role="alert"></p>
    <div class="lx-row"><button class="lx-btn lx-btn-secondary" type="button">Cancel</button><button class="lx-btn lx-btn-primary" type="submit">${escapeHtml(action)}</button></div></form>`;
  const form = box.querySelector("form");
  const error = box.querySelector(".lx-field-error");
  const button = form.querySelector('[type="submit"]');
  form.querySelector('[type="button"]').addEventListener("click", () => box.close());
  box.addEventListener("close", () => box.remove());
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const empty = fields.find((f) => f.required && !form.elements[f.name].value.trim());
    if (empty) { error.textContent = `Fill in: ${empty.label}`; form.elements[empty.name].focus(); return; }
    button.disabled = true;
    error.textContent = "";
    try {
      await save(Object.fromEntries(fields.map((f) => [f.name, form.elements[f.name].value])));
      box.close();
    } catch (err) {
      error.textContent = message(err);
    }
    button.disabled = false;
  });
  document.body.append(box);
  box.showModal();
}

/* Previous / next. go(offset) loads another page. */
export function pages(box, { offset, limit, total }, go) {
  box.innerHTML = total > limit ? `<button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" ${offset ? "" : "disabled"}>‹ Previous</button>
    <span>${offset + 1} to ${Math.min(total, offset + limit)} of ${total}</span><button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" ${offset + limit < total ? "" : "disabled"}>Next ›</button>` : "";
  const [previous, next] = box.querySelectorAll("button");
  previous?.addEventListener("click", () => go(Math.max(0, offset - limit)));
  next?.addEventListener("click", () => go(offset + limit));
}

/* Runs run() when typing stops. */
export function later(run, ms = 300) {
  let timer = 0;
  return () => { clearTimeout(timer); timer = setTimeout(run, ms); };
}
