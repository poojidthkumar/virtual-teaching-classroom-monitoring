/*
 * Doubt Solving screen (M2-N07): microphone with wave, text box, and the AI answer chat (M2-G07).
 * It fills the panel of the Student Lesson View when "Ask a Doubt" is pressed:
 *   lx:ask-doubt    { lessonId, sentence, container, language(), voice(), aloud(), onSpeak, onQuiet, resume }
 *   lx:doubt-closed
 */
import { api } from "/ui/core/js/api.js";
import { createAnswerChat } from "/ui/monitoring/ai-answer-bubble/bubble.js";
import { canListen, listen } from "./listen.js";

const BARS = 28;
const MAX = 500;
let screen = null;          // made once; the chat stays while the student is in the same lesson

function createScreen(container) {
  let now = null;           // the data of the last lx:ask-doubt
  let lesson = 0;
  let ear = null;
  let isOpen = false;
  let sending = false;
  container.innerHTML = `
    <div data-ds="chat"></div>
    <form class="ds-form" novalidate>
      <label class="lx-label" for="ds-text">Your doubt</label>
      <div class="ds-wave" data-ds="wave" hidden><div aria-hidden="true">${"<i></i>".repeat(BARS)}</div><span role="status">Listening. Speak now...</span></div>
      <textarea class="lx-textarea" id="ds-text" rows="2" maxlength="${MAX}" placeholder="Type your doubt, or press Speak"></textarea>
      <p class="lx-field-error" data-ds="problem" role="alert"></p>
      <div class="lx-row">
        <button class="lx-btn lx-btn-secondary lx-btn-sm" data-ds="mic" type="button" aria-pressed="false">🎤 Speak</button>
        <button class="lx-btn lx-btn-success lx-btn-sm" data-ds="send" type="submit">Ask the AI teacher</button>
      </div>
      <small class="lx-regular lx-muted" data-ds="note"></small>
    </form>`;
  const part = (name) => container.querySelector(`[data-ds="${name}"]`);
  const text = container.querySelector("textarea");
  const bars = [...part("wave").querySelectorAll("i")];
  const chat = createAnswerChat(part("chat"), {
    voice: () => now.voice(), onSpeak: (...args) => now.onSpeak(...args), onQuiet: () => now.onQuiet(), onResume: () => now.resume(),
  });
  part("mic").hidden = !canListen;
  part("note").textContent = canListen
    ? "Speak: your browser turns the voice into text with its own online service. LearnX stores only the text. Check it before you ask."
    : "This browser cannot turn speech into text. Chrome and Edge can.";

  /* The panel is under the teacher: without this the answer can be below the screen. */
  const show = () => { if (isOpen) container.scrollIntoView({ block: "nearest" }); };
  const problem = (message = "") => { part("problem").textContent = message; };

  function listening(on) {
    part("wave").hidden = !on;
    part("mic").setAttribute("aria-pressed", String(on));
    part("mic").textContent = on ? "⏹ Stop" : text.value.trim() ? "🎤 Speak again" : "🎤 Speak";
    for (const bar of bars) bar.style.height = "";
  }
  function speak() {
    if (ear) { ear.stop(); return; }
    chat.stop();                    // the microphone must not hear the teacher
    now.onQuiet();
    problem();
    text.value = "";
    try {
      ear = listen(now.language(), {
        onText(heard) { text.value = heard.slice(0, MAX); },
        onLevel(level) {
          bars.push(bars.shift());  // the newest level enters at the right
          bars.at(-1).style.height = `${12 + level * 88}%`;
          bars.forEach((bar, i) => { bar.style.order = i; });
        },
        onEnd(reason) {
          ear = null;
          listening(false);
          if (isOpen) problem(text.value ? "" : reason);
          if (isOpen && text.value) text.focus();
        },
      });
      listening(true);
    } catch {
      ear = null;
      problem("The microphone could not be started. Please type your doubt.");
    }
  }

  async function send() {
    if (sending) return;
    const question = text.value.trim();
    if (question.length < 3) { problem("Write or speak your doubt first."); text.focus(); return; }
    ear?.cancel();
    problem();
    sending = true;
    part("send").disabled = part("mic").disabled = true;
    now.onQuiet();
    const asked = lesson;
    const wait = chat.ask(question);
    text.value = "";
    listening(false);
    show();
    try {
      const answer = await api.post("/api/doubt/ask", { lesson_id: lesson, question, language: now.language(), sentence: now.sentence.slice(0, 600) });
      if (asked === lesson) wait.answer(answer, { aloud: isOpen && now.aloud() });
    } catch (err) {
      const message = err.fieldErrors?.().question || err.message;
      if (asked === lesson) wait.fail(message);
      if (isOpen) text.value = question;       // so the student can try again or change the words
    } finally {
      sending = false;
      show();
      part("send").disabled = part("mic").disabled = false;
    }
  }

  part("mic").addEventListener("click", speak);
  container.querySelector("form").addEventListener("submit", (e) => { e.preventDefault(); send(); });
  text.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); } });
  text.addEventListener("input", () => problem());

  return {
    open(detail) {
      now = detail;
      isOpen = true;
      if (lesson !== detail.lessonId) {
        lesson = detail.lessonId;
        chat.clear();
        text.value = "";
      }
      problem();
      listening(false);
      show();
    },
    close() {
      isOpen = false;
      ear?.cancel();
      chat.stop();
    },
  };
}

document.addEventListener("lx:ask-doubt", ({ detail }) => {
  screen ||= createScreen(detail.container);
  screen.open(detail);
});
document.addEventListener("lx:doubt-closed", () => screen?.close());
