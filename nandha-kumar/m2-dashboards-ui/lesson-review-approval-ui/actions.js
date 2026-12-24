/*
 * Approve & Publish, Regenerate and Reject buttons (M2-N06).
 * APIs (M2-P05): POST /api/teacher/lessons/{id}/approve | /reject | /regenerate.
 * Publish, Regenerate and Remove ask a security question first.
 * Unsaved edits are saved first, so the teacher approves what they see.
 */
import { api } from "/ui/core/js/api.js";
import { askConfirm } from "/ui/core/js/confirm.js";
import { state, save, fillEditor, loadQueue, showError } from "./review.js";

const $ = (id) => document.getElementById(id);

const bar = $("actions");
bar.insertAdjacentHTML("beforeend", `
  <span class="lx-spacer"></span>
  <button class="lx-btn lx-btn-ghost rv-remove" id="remove-btn" type="button">Remove</button>
  <button class="lx-btn lx-btn-danger" id="reject-btn" type="button">✕ Reject</button>
  <button class="lx-btn lx-btn-secondary" id="regen-btn" type="button">🔄 Regenerate</button>
  <button class="lx-btn lx-btn-primary" id="approve-btn" type="button">✅ Approve &amp; Publish</button>
  <form class="rv-reject" id="reject-form" hidden novalidate>
    <label class="lx-label" for="reject-text">What should change? (sent back with the lesson)</label>
    <textarea class="lx-textarea" id="reject-text" rows="3" maxlength="2000" placeholder="Add a real-world example from banking"></textarea>
    <div class="lx-field-error" id="reject-error"></div>
    <div class="lx-row">
      <button class="lx-btn lx-btn-danger lx-btn-sm" type="submit">Send back as rejected</button>
      <button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" id="reject-cancel">Cancel</button>
    </div>
  </form>`);

const buttons = ["approve-btn", "regen-btn", "reject-btn", "remove-btn"].map($);

function busy(on, label) {
  for (const b of buttons) b.disabled = on;
  $("saved-note").textContent = on ? label : $("saved-note").textContent;
}

function refreshButtons(lesson) {
  const locked = lesson.locked;
  for (const b of buttons) b.hidden = locked;
  $("reject-form").hidden = true;
}

async function act(action, body, label) {
  if (!state.current) return;
  busy(true, label);
  showError("ed-error", null);
  try {
    if (state.dirty && action !== "regenerate") {
      const saved = await save();
      if (!saved) return;
    }
    const lesson = await api.post(`/api/teacher/lessons/${state.current.id}/${action}`, body);
    fillEditor(lesson);
    await loadQueue();
    $("editor").scrollIntoView({ behavior: "smooth", block: "start" });  // show the new status and feedback
    $("saved-note").textContent = {
      approve: "Approved and published to students.",
      reject: "Sent back as rejected.",
      regenerate: "New AI draft ready. Check it, then approve.",
    }[action];
  } catch (err) {
    showError("ed-error", err);
  } finally {
    busy(false);
  }
}

const lessonName = () => $("f-title").value.trim() || state.current.lesson_title;

$("approve-btn").addEventListener("click", async () => {
  const sure = await askConfirm({
    title: `Publish "${lessonName()}"?`, word: "PUBLISH", action: "Publish lesson",
    text: "Have you read the explanation, the examples and the quiz answers? Students see the lesson at once, and it is locked after this.",
  });
  if (sure) act("approve", undefined, "Publishing...");
});

$("regen-btn").addEventListener("click", async () => {
  const sure = await askConfirm({
    title: `Regenerate "${lessonName()}"?`, word: "REGENERATE", action: "Regenerate",
    text: "The AI writes this lesson again. The present text, your edits and the quiz are replaced.",
  });
  if (sure) act("regenerate", undefined, "The AI is rewriting this lesson...");
});

$("remove-btn").addEventListener("click", async () => {
  const sure = await askConfirm({
    title: `Remove "${lessonName()}"?`, word: "REMOVE", action: "Remove lesson", danger: true,
    text: "The lesson is deleted. Its topic stays in the syllabus, so the AI can write a new lesson later.",
  });
  if (!sure) return;
  busy(true, "Removing...");
  try {
    await api.del(`/api/teacher/lessons/${state.current.id}`);
    state.current = null;
    state.dirty = false;
    $("editor").hidden = true;
    $("pick-note").hidden = false;
    const url = new URL(location.href);
    url.searchParams.delete("lesson");
    history.replaceState(null, "", url);
    await loadQueue();
  } catch (err) {
    showError("ed-error", err);
  } finally {
    busy(false);
  }
});

$("reject-btn").addEventListener("click", () => {
  $("reject-form").hidden = !$("reject-form").hidden;
  if (!$("reject-form").hidden) $("reject-text").focus();
});
$("reject-cancel").addEventListener("click", () => { $("reject-form").hidden = true; });
$("reject-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const feedback = $("reject-text").value.trim();
  if (feedback.length < 5) {
    $("reject-error").textContent = "Write at least 5 characters so the reason is clear.";
    return;
  }
  $("reject-error").textContent = "";
  $("reject-text").value = "";
  act("reject", { feedback }, "Rejecting...");
});

document.addEventListener("lx:lesson", (e) => refreshButtons(e.detail));
if (state.current) refreshButtons(state.current);
