/*
 * Doubt Solving screen inside the lesson video (M2-N07): microphone with wave, text box, and the answer (M2-G07).
 * The Student Lesson View opens it with "Ask a Doubt":
 *   lx:ask-doubt    { lessonId, sentence, container, language(), voice(), aloud(), speed(), onThink(question), onStart, onSpeak, onQuiet, onVoice, onStep }
 *                   resume(), interrupted }      interrupted: somebody spoke without raising a hand
 *   lx:doubt-closed
 * Rude words: the teacher asks for good words. The third time the questions stop for two minutes.
 */
import { api } from "/ui/core/js/api.js";
import { createAnswerChat } from "/ui/monitoring/ai-answer-bubble/bubble.js";
import { canListen, listen } from "./listen.js";

const BARS = 28;
const MAX = 500;
const SIMPLER = {
  en: "I did not understand it fully. Please explain it again in a simpler way, with another example.",
  ta: "முழுசா புரியல. வேற ஒரு example வெச்சு, இன்னும் easy-யா திரும்ப சொல்லுங்க.",
  te: "పూర్తిగా అర్థం కాలేదు. ఇంకో example తో, ఇంకా easy గా మళ్ళీ చెప్పండి.",
};
const AFTER_INTERRUPTION = { before: 8000, after: 2500 };        // ms without a voice
const DECIDE_MS = 15000;                                          // then the lesson goes on
const BREAK_MS = 120000;
let screen = null;          // made once; the chat stays while the student is in the same lesson

function createScreen(container) {
  let now = null;           // the data of the last lx:ask-doubt
  let lesson = 0;
  let ear = null;
  let isOpen = false;
  let sending = false;
  let step = "ask";
  let reminders = 0;        // for good words
  let breakUntil = 0;
  let decide = 0;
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
    </form>
    <div data-ds="bar"></div>`;
  const part = (name) => container.querySelector(`[data-ds="${name}"]`);
  const text = container.querySelector("textarea");
  const bars = [...part("wave").querySelectorAll("i")];
  const chat = createAnswerChat({
    box: part("chat"), bar: part("bar"),
    voice: () => now.voice(), aloud: () => now.aloud(), speed: () => now.speed(),
    onStart: (...args) => now.onStart(...args), onSpeak: (...args) => now.onSpeak(...args), onQuiet: () => now.onQuiet(),
    onVoice: (source) => now.onVoice(source),
    onStep(next) { step = next; if (isOpen) now.onStep(next); },
    onSimpler() { send(SIMPLER[now.language()]); },
  });
  part("mic").hidden = !canListen;
  part("note").textContent = canListen
    ? "Speak: your browser turns the voice into text with its own online service. LearnX stores only the text. Check it before you ask."
    : "This browser cannot turn speech into text. Chrome and Edge can.";

  const problem = (message = "") => { part("problem").textContent = message; };

  function listening(on) {
    part("wave").hidden = !on;
    part("mic").setAttribute("aria-pressed", String(on));
    part("mic").textContent = on ? "⏹ Stop" : text.value.trim() ? "🎤 Speak again" : "🎤 Speak";
    for (const bar of bars) bar.style.height = "";
  }
  const onBreak = () => {
    const left = Math.ceil((breakUntil - Date.now()) / 1000);
    if (left > 0) problem(`Questions are open again in ${left} seconds. Please listen to the lesson.`);
    return left > 0;
  };

  /* The teacher asks for good words. The words themselves are not kept anywhere. */
  async function askForRespect() {
    text.value = "";
    reminders += 1;
    const level = Math.min(3, reminders);
    if (level === 3) { reminders = 0; breakUntil = Date.now() + BREAK_MS; }
    if (!isOpen || !(await chat.instruct(`respect${level}`, now.language()))) return;
    if (level === 3) now.resume(); else chat.setStep(chat.last ? "done" : "ask");
  }

  /* Somebody spoke in the lesson: ask for the doubt, listen, and go on when there is none. */
  async function askWhoSpoke() {
    if (!(await chat.instruct("interrupted", now.language()))) return;
    chat.setStep("ask");
    if (canListen && !onBreak()) speak(AFTER_INTERRUPTION); else goOnLater();
  }
  function goOnLater() {
    clearTimeout(decide);
    decide = setTimeout(goOn, DECIDE_MS);
  }
  async function goOn() {
    clearTimeout(decide);
    now.noDoubt();
    if (await chat.instruct("continue", now.language())) now.resume();
  }
  async function checkHeard(heard) {
    const { respectful } = await api.post("/api/doubt/check", { text: heard }).catch(() => ({ respectful: true }));     // the server checks again when it is asked
    if (!isOpen || sending || text.value !== heard) return;
    if (!respectful) askForRespect(); else if (now.interrupted) goOnLater();
  }

  function speak(silence) {
    if (ear) { ear.stop(); return; }
    if (onBreak()) return;
    clearTimeout(decide);
    chat.stop();                    // the microphone must not hear the teacher
    now.onQuiet();
    problem();
    text.value = "";
    try {
      ear = listen(now.language(), {
        silence,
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
          if (!isOpen || sending) return;
          if (text.value) checkHeard(text.value); else if (silence) goOn();
        },
      });
      listening(true);
    } catch {
      ear = null;
      problem("The microphone could not be started. Please type your doubt.");
    }
  }

  async function send(question = text.value.trim()) {
    if (sending || onBreak()) return;
    clearTimeout(decide);
    if (question.length < 3) { problem("Write or speak your doubt first."); text.focus(); return; }
    ear?.cancel();
    problem();
    sending = true;
    part("send").disabled = part("mic").disabled = true;
    now.onQuiet();
    const asked = lesson;
    const typed = text.value;
    const previous = chat.last?.id ?? null;
    now.onThink(question);
    const wait = chat.ask(question);
    text.value = "";
    listening(false);
    try {
      const answer = await api.post("/api/doubt/ask", { lesson_id: lesson, question, language: now.language(), sentence: now.sentence.slice(0, 600), previous_id: previous }, { quiet: true });
      if (!answer.respectful) {
        wait.remove();
        askForRespect();
      } else if (asked === lesson) wait.answer(answer);
    } catch (err) {
      const message = err.fieldErrors?.().question || err.message;
      if (asked === lesson) wait.fail(message);
      if (isOpen) text.value = typed;       // so the student can try again or change the words
    } finally {
      sending = false;
      part("send").disabled = part("mic").disabled = false;
    }
  }

  part("mic").addEventListener("click", () => speak());
  for (const type of ["pointerdown", "keydown"]) container.addEventListener(type, () => clearTimeout(decide));       // the student is busy with it
  container.querySelector("form").addEventListener("submit", (e) => { e.preventDefault(); send(); });
  text.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); } });
  text.addEventListener("input", () => problem());
  // Space pauses the answer, as it pauses the lesson
  document.addEventListener("keydown", (e) => {
    if (!isOpen || step !== "teach" || e.key !== " " || e.target.closest("button, select, input, textarea")) return;
    e.preventDefault();
    chat.togglePause();
  });

  return {
    open(detail) {
      now = detail;
      clearTimeout(decide);
      isOpen = true;
      if (lesson !== detail.lessonId) {
        lesson = detail.lessonId;
        chat.clear();
        text.value = "";
      }
      problem();
      listening(false);
      onBreak();
      if (detail.interrupted) { askWhoSpoke(); return; }
      chat.setStep(chat.last ? "done" : "ask");
      if (!matchMedia("(pointer: coarse)").matches) text.focus({ preventScroll: true });      // on phones the keyboard would hide the teacher
    },
    close() {
      isOpen = false;
      clearTimeout(decide);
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
