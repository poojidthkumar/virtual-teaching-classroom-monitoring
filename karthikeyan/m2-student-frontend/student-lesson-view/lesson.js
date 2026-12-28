/*
 * Student Lesson View (M2-K05 to M2-K08).
 * URL: ?course=1&lesson=5. Without a lesson it opens the first unfinished one,
 * and without a course it continues the lesson from the student's dashboard.
 * Data: GET /api/student/courses/{id}/lessons, GET /api/student/lessons/{id}.
 */
import { api, ApiError } from "/ui/core/js/api.js";
import { requireRole } from "/ui/core/js/auth.js";
import { renderShell, escapeHtml } from "/ui/core/js/layout.js";
import { urlFor } from "/ui/core/js/routes.js";
import { createPlayer, findSections, LANGUAGES, SPEEDS } from "./player.js";
import { createSelfView, setupDeviceBadge } from "./device-status.js";
import { createSpeechWatch } from "./class-listener.js";
import { createQuizRoom, quizTime } from "./quiz-room.js";
import { clock, createVideoPlayer } from "./video-player.js";
import { createVisuals, keywords } from "./visuals.js";
import { createServerVoice } from "./voice.js";

const $ = (id) => document.getElementById(id);
/* The teachers a student can choose, and the voice of each. */
const TEACHERS = { hologram: "male", male: "male", female: "female", photo: "male" };
const FIRST_TEACHER = "hologram";
/* lines: what the teacher says ({ kind, source: English, text }); sentences: the text in the chosen language. */
const page = { course: null, lesson: null, language: "en", wanted: "en", character: FIRST_TEACHER, panel: true, lines: [], sentences: [], sections: [], translations: new Map(), shownIndex: -1, opening: 0, recap: false, doubt: false };
let teacher = null;       // the 3D teacher, once it has loaded
let resumeAfterDoubt = false;
const visuals = createVisuals($("visual"), { reducedMotion: matchMedia("(prefers-reduced-motion: reduce)").matches });
const ENGLISH_NAMES = { en: "English", ta: "Tamil", te: "Telugu" };
const SECTION_WORDS = {
  ta: { Explanation: "விளக்கம்", Example: "உதாரணம்", Summary: "சுருக்கம்" },
  te: { Explanation: "వివరణ", Example: "ఉదాహరణ", Summary: "సారాంశం" },
};

function showError(err) {
  const message = err instanceof ApiError ? err.message : String(err || "");
  $("page-alert").textContent = message;
  $("page-alert").hidden = !message;
}

const allLessons = () => page.course.units.flatMap((u) => u.lessons);

/* ---------- Outline (M2-K06) ---------- */
function renderOutline() {
  const { course, lesson, sections } = page;
  $("course-percent").textContent = `${course.percent}%`;
  $("course-bar").setAttribute("aria-valuenow", String(course.percent));
  $("course-bar").firstElementChild.style.width = `${course.percent}%`;
  $("outline").innerHTML = course.units.map((unit) => `
    <h3 class="lv-unit">${escapeHtml(unit.unit_name)}</h3>
    <ul>${unit.lessons.map((l) => {
      const current = lesson && l.id === lesson.id;
      return `<li>
        <a href="${urlFor("lessonView", { course: course.course_id, lesson: l.id })}" data-lesson="${l.id}" ${current ? 'aria-current="page"' : ""}>
          <span class="lv-tick" data-done="${l.completed}" role="img" aria-label="${l.completed ? "Completed" : "Not completed"}">✓</span>
          <span>${escapeHtml(l.lesson_title)}</span></a>
        ${current && sections.length > 1 ? `<ul class="lv-sections">${sections.map((s) => `
          <li><button type="button" data-seek="${s.start}">${escapeHtml(s.title)}</button></li>`).join("")}</ul>` : ""}
      </li>`;
    }).join("")}</ul>`).join("");
  const index = allLessons().findIndex((l) => lesson && l.id === lesson.id);
  $("prev-btn").disabled = index <= 0;
  $("next-btn").disabled = index < 0 || index >= allLessons().length - 1;
  $("quiz-next").hidden = $("next-btn").disabled;
}

function markSection(index) {
  const current = page.sections.findLast((s) => s.start <= index);
  for (const b of $("outline").querySelectorAll("[data-seek]")) {
    if (current && Number(b.dataset.seek) === current.start) b.setAttribute("aria-current", "true");
    else b.removeAttribute("aria-current");
  }
  return current;
}

/* ---------- Transcript (M2-K06) ---------- */
function renderTranscript() {
  $("transcript").innerHTML = page.sentences.map((s, i) =>
    `<button type="button" class="lv-line" data-seek="${i}">${escapeHtml(s)}</button>`).join("")
    || '<p class="lx-muted lx-regular">This lesson has no script yet.</p>';
}

/* Mark the words already spoken in the current sentence. */
function markWords(line, sentence, char) {
  const space = sentence.indexOf(" ", char);
  const end = char <= 0 ? 0 : space < 0 ? sentence.length : space;
  line.innerHTML = `<span class="lv-said">${escapeHtml(sentence.slice(0, end))}</span>${escapeHtml(sentence.slice(end))}`;
}

/* The sentence on the background of the video. Important words get a marker line when they are spoken. */
function showBoard(line, sentence) {
  const text = sentence.replace(/^(Example|உதாரணம்|ఉదాహరణ) \d+\.\s*/i, "");
  let at = sentence.length - text.length;
  const lesson = ["topic", "teach", "example"].includes(line.kind);
  // In Tamil and Telugu the technical words stay in English letters.
  const important = page.language === "en" ? new Set(keywords(line.source, 3)) : null;
  const isKey = (word) => lesson && (important ? important.has(word.replace(/^\W+|\W+$/g, "")) : /[A-Za-z]{3}/.test(word));
  $("board-text").classList.toggle("lv-long", text.length > 75);
  $("board-text").innerHTML = text.split(" ").map((word) => {
    const span = `<span data-at="${at}"${isKey(word) ? ' class="lv-key"' : ""}>${escapeHtml(word)}</span>`;
    at += word.length + 1;
    return span;
  }).join(" ");
}
function lightWords(state, length = page.sentences[state.index].length) {
  const words = $("board-text").children;
  let now = -1;
  if (state.playing || state.char > 0) for (const [i, word] of [...words].entries()) if (Number(word.dataset.at) <= state.char) now = i;
  const done = state.char >= length;
  for (const [i, word] of [...words].entries()) {
    word.classList.toggle("lv-spoken", i <= now);
    word.classList.toggle("lv-now", i === now && !done);
  }
}

function showSentence(state) {
  const { sentences } = page;
  const lines = $("transcript").children;
  const sentence = sentences[state.index];
  if (sentence === undefined || page.doubt) return;        // during a doubt the board shows the answer
  const line = lines[state.index];
  if (page.shownIndex !== state.index) {
    const old = lines[page.shownIndex];
    if (old) { old.textContent = sentences[page.shownIndex]; old.removeAttribute("aria-current"); }
    for (let i = 0; i < lines.length; i++) lines[i].classList.toggle("lv-past", i < state.index);
    line.setAttribute("aria-current", "true");
    // Scroll only inside the transcript box, never the whole page.
    const box = $("transcript");
    box.scrollTo({ top: line.offsetTop - box.clientHeight / 2 + line.offsetHeight / 2, behavior: "smooth" });
    page.shownIndex = state.index;
    const section = markSection(state.index);
    $("slide-section").textContent = section ? section.title : "";
    $("slide-text").textContent = sentence.replace(/^(Example|உதாரணம்|ఉదాహరణ) \d+\.\s*/i, "");
    $("screen-label").textContent = section ? section.title : "";
    showBoard(page.lines[state.index], sentence);
    visuals.show({ sentence: page.lines[state.index].source, topic: page.lesson.lesson_title, kind: page.lines[state.index].kind });
    $("position").textContent = `${state.index + 1} of ${sentences.length}`;
    $("seek").value = String(state.index);
    $("seek").setAttribute("aria-valuetext", `Sentence ${state.index + 1} of ${sentences.length}`);
    $("seek").style.setProperty("--lv-pos", `${sentences.length > 1 ? (state.index * 100) / (sentences.length - 1) : 0}%`);
  }
  markWords(line, sentence, state.char);
  lightWords(state);
  visuals.follow(state.char / Math.max(1, sentence.length));
}

/* ---------- Player state to screen (M2-K08) ---------- */
let completing = false;
async function completeLesson() {
  const { lesson } = page;
  if (lesson.completed || completing) return;
  completing = true;
  try {
    await api.post(`/api/student/lessons/${lesson.id}/complete`);
    lesson.completed = true;
    page.course = await api.get(`/api/student/courses/${lesson.course_id}/lessons`);
    if (page.lesson === lesson) $("done-badge").hidden = false;
    renderOutline();
    markSection(player.state.index);
  } catch (err) {
    showError(err);
  } finally {
    completing = false;
  }
}

/* ---------- Continue from the same place ----------
 * The line is stored on the server, so it also works on another computer. */
const SAVE_AFTER_MS = 1500;
let placeTimer = 0;
function savePlace() {
  clearTimeout(placeTimer);
  placeTimer = 0;
  const { lesson } = page;
  if (!lesson || page.recap) return;
  const line = player.state.ended ? 0 : player.state.index;
  if (line === lesson.position) return;
  lesson.position = line;
  api.put(`/api/student/lessons/${lesson.id}/position`, { line }, { quiet: true }).catch(() => {});     // the lesson itself goes on
}
function rememberPlace() {
  if (!placeTimer) placeTimer = setTimeout(savePlace, SAVE_AFTER_MS);
}

/* ---------- Lesson timer: runs while the teacher speaks ----------
 * With a timer the class does not stop after a lesson: the next lesson follows in the same video.
 * At the end of the time the sentence is finished, and one quiz about all these lessons opens. */
const TIMER_MINUTES = [5, 10, 15, 20, 30];
const NEXT_AFTER_MS = 1800;
const MOST_QUESTIONS = 20;
const timer = { left: 0, last: 0, played: 0, overAt: -1, lessons: new Map() };       // left and played in seconds
function setTimer(minutes) {
  timer.left = minutes * 60;
  timer.overAt = -1;
  if (minutes) {
    timer.played = 0;
    timer.lessons.clear();
    prepareNext();
    if (page.lesson && !page.recap && !player.state.playing) loadScript(page.language === "en" ? null : page.translations.get(`${page.lesson.id}:${page.language}`), player.state.index);
  }
  video.showTimer(minutes ? { text: clock(timer.left), low: false } : null);
}
const nextLesson = () => { const lessons = allLessons(); return lessons[lessons.findIndex((l) => l.id === page.lesson.id) + 1]; };
/* The translation of the next lesson is asked for early, so it can start in the same language. */
function prepareNext() {
  const next = page.lesson && nextLesson();
  if (timer.left && next && page.wanted !== "en") askTranslation(next, page.wanted).catch(() => {});
}
/* The next lesson in the same video. False when this was the last one. */
function goOnWithNext() {
  const { lesson } = page;
  const next = nextLesson();
  if (!next) return false;
  $("stage").classList.add("lv-going-on");         // no "Lesson finished" card
  video.notice(`Next lesson: ${next.lesson_title}`, 5);
  setTimeout(async () => {
    // Not when the student closed the video or chose something else meanwhile
    const watching = video.mode !== "page" || $("stage").classList.contains("lv-holo");
    if (watching && page.lesson === lesson && player.state.ended && !page.doubt) {
      await step(1, true);
      if (page.lesson === lesson) endTimer("The next lesson could not be opened");
    }
    $("stage").classList.remove("lv-going-on");
  }, NEXT_AFTER_MS);
  return true;
}
function endTimer(reason) {
  const studied = [...timer.lessons.values()];
  player.pause();
  $("timer").value = "0";
  $("timer-custom").hidden = true;
  setTimer(0);
  openQuiz(reason, studied);
}
function chooseTimer() {
  const custom = $("timer").value === "custom";
  $("timer-custom").hidden = !custom;
  const minutes = Number(custom ? $("timer-custom").value : $("timer").value);
  setTimer(minutes >= 1 ? Math.min(180, Math.round(minutes)) : 0);
}
setInterval(() => {
  const now = performance.now();
  const passed = (now - timer.last) / 1000;
  timer.last = now;
  if (timer.overAt >= 0 && !page.doubt && (!player.state.playing || player.state.index !== timer.overAt)) { endTimer("Time is over"); return; }
  if (!player.state.playing || player.state.loading) return;
  timer.played += passed;
  if (!timer.left) return;
  timer.lessons.set(page.lesson.id, page.lesson);
  timer.left = Math.max(0, timer.left - passed);
  video.showTimer({ text: clock(timer.left), low: timer.left < 60 });
  if (timer.left) return;
  timer.overAt = player.state.index;
  video.notice("Time is over. The quiz opens after this sentence.", 6);
}, 250);

/* After the video the quiz is offered in the full window. In hologram mode the class stays on the fan. */
const quizRoom = createQuizRoom({
  onOpen() { if (player.state.playing) player.pause(); video.setMode("page"); },
  onDone: showResult,
});
/* Questions of several lessons, in turn from each, so every lesson is asked about. */
function mixQuestions(lessons) {
  const mixed = [];
  for (let i = 0; lessons.some((l) => l.content.quiz[i]); i++) {
    for (const l of lessons) if (l.content.quiz[i]) mixed.push({ ...l.content.quiz[i], lesson: l.lesson_title });
  }
  return mixed.slice(0, MOST_QUESTIONS);
}
function openQuiz(reason, lessons = []) {
  if (lessons.length > 1) page.questions = mixQuestions(lessons);
  const quiz = page.questions || page.lesson.content.quiz;
  if ($("stage").classList.contains("lv-holo") || !quiz.length) return;
  const about = page.questions ? `these lessons: ${[...new Set(quiz.map((q) => q.lesson))].join(", ")}` : `“${page.lesson.lesson_title}”`;
  quizRoom.offer(quiz, { title: reason || "Quiz", text: `${timer.played >= 1 ? `You learned for ${clock(timer.played)}. ` : ""}Now answer the questions about ${about}.` });
}
/* The questions with the right answers, on the page. */
function showResult({ answers, right, total, seconds, leaves, reason }) {
  $("quiz-score").textContent = `${right} of ${total} correct`;
  $("quiz-note").textContent = `${reason ? `${reason} ` : ""}You have ${right} of ${total} right in ${clock(seconds)}.${leaves ? ` You left the quiz ${leaves} time${leaves === 1 ? "" : "s"}.` : ""}`;
  $("quiz-note").hidden = false;
  $("quiz-start").textContent = "↻ Take the quiz again";
  $("quiz-card").hidden = false;
  $("quiz").innerHTML = (page.questions || page.lesson.content.quiz).map((q, i) => `
    <fieldset class="lv-question" data-result="${answers[i] === q.answer ? "right" : "wrong"}">
      <legend>${i + 1}. ${escapeHtml(q.question)}${q.lesson ? ` <small>(${escapeHtml(q.lesson)})</small>` : ""}</legend>
      <div class="lv-options">${q.options.map((o, k) =>
        `<div class="lv-option ${k === q.answer ? "lv-right" : k === answers[i] ? "lv-wrong" : ""}"><b>${"ABCD"[k]}</b><span>${escapeHtml(o)}</span></div>`).join("")}</div>
      <p class="lv-feedback">${answers[i] === q.answer ? "Correct!" : `${answers[i] === null ? "Not answered" : `Your answer: ${"ABCD"[answers[i]]}`}. Right: ${"ABCD"[q.answer]}`}</p>
    </fieldset>`).join("");
  $("quiz-card").scrollIntoView({ behavior: "smooth", block: "start" });
}

/* Camera and microphone are on while the video plays (not in hologram mode, where the fan shows the class). */
const devices = { playing: false, follow() {} };
function followDevices(playing) {
  if (playing === devices.playing) return;
  devices.playing = playing;
  devices.follow(playing);
}
function tellAboutDevices(text) {
  $("page-alert").textContent = text;
  $("page-alert").hidden = !text;
  if (text) video.notice(text, 6);
}

let video = { draw() {} };       // the pop-up video player, created right after the player
const serverVoice = createServerVoice();
const player = createPlayer({
  server: serverVoice,
  onChange(state) {
    showSentence(state);
    $("play-btn").textContent = state.loading ? "⏳ Loading" : state.playing ? "⏸ Pause" : state.ended ? "↻ Replay" : "▶ Play";
    video.draw(state);
    $("voice-btn").setAttribute("aria-pressed", String(state.voice && state.voiceAvailable));
    $("voice-btn").firstChild.textContent = state.voice && state.voiceAvailable ? "🔊" : "🔇";
    $("voice-btn").disabled = !state.voiceAvailable;
    $("voice-btn").title = state.voiceAvailable ? "Turn the voice on or off" : `This browser has no ${ENGLISH_NAMES[state.language]} voice. The transcript still plays.`;
    $("stage").classList.toggle("lv-speaking", state.playing);
    if (state.playing) teacher?.say(page.sentences[state.index], state.char, {
      speed: state.speed, voice: state.voice && state.voiceAvailable, meaning: page.lines[state.index].source,
    });
    if (!page.doubt) visuals.setPlaying(state.playing);
    followDevices(state.playing && !$("stage").classList.contains("lv-holo"));
    if (!page.doubt) teacher?.setState(state.playing && !state.loading ? "speaking" : "idle");
    if (state.playing && state.voice && state.source && state.source !== page.toldSource) tellAboutVoice();
    if (page.lesson && !page.recap && (state.ended ? 0 : state.index) !== page.lesson.position) rememberPlace();
    if (!state.ended) page.quizOpened = false;
    else if (!page.quizOpened) {
      page.quizOpened = true;
      if (page.recap) {
        openQuiz("Recap finished");
        setTimeout(() => showRecap(false));          // the whole lesson is back for the next time
      } else {
        completeLesson();
        if (timer.overAt >= 0) endTimer("Time is over");
        else if (!timer.left) openQuiz("Lesson finished");
        else if (!goOnWithNext()) endTimer("All lessons finished");
      }
    }
  },
});

/* ---------- Pop-up video player ---------- */
video = createVideoPlayer({
  stage: $("stage"), player, speeds: SPEEDS, languages: LANGUAGES, onSpeed: setSpeed, onLanguage: (code) => setLanguage(code),
  onPrev: () => step(-1),
  onNext: () => step(1, player.state.playing || player.state.ended),
  onDoubt: (wasPlaying) => openDoubt(wasPlaying),
  onQuiz: () => openQuiz("Lesson finished"),
  onMode: (mode) => { if (mode !== "popup") closeDoubt(); if (mode !== "page") loadTeacher(); teacher?.setCentred(mode === "mini"); teacher?.setAside(mode === "popup"); visuals.setShown(mode === "popup"); },
  onCharacter: () => {
    const kinds = Object.keys(TEACHERS);
    setCharacter(kinds[(kinds.indexOf(page.character) + 1) % kinds.length]);
  },
});
function setSpeed(speed) {
  player.setSpeed(speed);
  $("speed").value = String(speed);
  try { localStorage.setItem("learnx.speed", String(speed)); } catch { /* private window */ }
}

/* ---------- Lesson language: English, Tamil or Telugu ---------- */
/* Put the lesson into the player in page.language. */
function loadScript(translated, index = 0) {
  const { lesson } = page;
  const all = translated || lesson.lines;
  const numbers = page.recap ? lesson.recap : null;
  // In a timed class the next lesson follows, so "now try the questions" is not said yet.
  const goesOn = timer.left && nextLesson();
  page.lines = numbers ? numbers.map((i) => all[i]) : goesOn ? all.filter((line) => line.kind !== "close") : all;
  page.sentences = page.lines.map((line) => line.text);
  const words = SECTION_WORDS[page.language];
  page.sections = numbers ? [{ title: "1 minute recap", start: 0 }] : findSections(page.lines).map((s) => ({ ...s, title: words ? s.title.replace(/Explanation|Example|Summary/, (w) => words[w]) : s.title }));
  page.shownIndex = -1;
  visuals.reset();
  for (const id of ["transcript", "slide-text", "slide-section", "screen-label", "board-text"]) $(id).lang = page.language;
  $("translated").hidden = !translated;
  $("seek").max = String(Math.max(0, page.sentences.length - 1));
  renderOutline();
  renderTranscript();
  const lessons = allLessons();
  const at = lessons.findIndex((l) => l.id === lesson.id);
  video.load({ title: lesson.lesson_title, sentences: page.sentences, sections: page.sections, language: page.language,
    hasPrev: at > 0, hasNext: at < lessons.length - 1, hasQuiz: lesson.content.quiz.length > 0 });
  if (page.wanted !== page.language) video.showLanguage(page.wanted);
  player.load(page.sentences, { kinds: page.lines.map((line) => line.kind), language: page.language, index, numbers });
}

/* ---------- One-minute recap: the most important lines again, in the chosen language ---------- */
function showRecap(on) {
  if (page.recap === on) return;
  player.pause();
  if (on) savePlace();
  page.recap = on;
  if (!timer.left) timer.played = 0;
  $("recap-btn").setAttribute("aria-pressed", String(on));
  $("recap-btn").textContent = on ? "↩ Full lesson" : "⚡ 1 min recap";
  loadScript(page.language === "en" ? null : page.translations.get(`${page.lesson.id}:${page.language}`), on ? 0 : page.lesson.position);
  if (on) { loadTeacher(); video.open(); }
}

/* The translation, or { ready: false, message } while the server still prepares it. */
async function askTranslation(lesson, language) {
  const id = `${lesson.id}:${language}`;
  if (!page.translations.has(id)) {
    const answer = await api.get(`/api/student/lessons/${lesson.id}/translation?language=${language}`, { quiet: true });
    if (!answer.ready) return answer;
    page.translations.set(id, answer.sentences);
    if (page.lesson === lesson) serverVoice.addLanguage(language);
  }
  return { ready: true, sentences: page.translations.get(id) };
}

const pause = (ms) => new Promise((done) => setTimeout(done, ms));
const ASK_AGAIN_MS = 8000;

/* Fetch both translations quietly after a lesson opens, so changing the language takes no time. */
async function prepareLanguages(lesson) {
  const missing = new Set(["ta", "te"]);
  while (missing.size && page.lesson === lesson) {
    for (const language of [...missing]) {
      try {
        const { ready } = await askTranslation(lesson, language);
        if (page.lesson !== lesson) return;
        if (!ready) continue;
        missing.delete(language);
        const { gender } = player.state;
        const index = page.recap ? page.lesson.recap[player.state.index] : player.state.index;
        if (language !== page.language) serverVoice.prepare({ index, count: index + 1, language, gender });
      } catch { missing.delete(language); }           // asked for again when the student chooses the language
    }
    if (missing.size) await pause(ASK_AGAIN_MS * 2);
  }
}

function tellAboutLanguage(text, seconds = 0) {
  $("language-note").textContent = text;
  $("language-note").hidden = !text;
  video.notice(text, seconds);
}

/* The chosen language is not ready yet: the lesson goes on in the present one, and
 * changes by itself as soon as the translation is there. */
async function waitForLanguage(lesson, language) {
  const present = ENGLISH_NAMES[page.language];
  while (true) {
    const answer = await askTranslation(lesson, language);
    if (page.lesson !== lesson || page.wanted !== language) return null;      // the student chose something else
    if (answer.ready) { tellAboutLanguage(""); return answer.sentences; }
    tellAboutLanguage(`${answer.message} The lesson goes on in ${present} and changes to ${ENGLISH_NAMES[language]} by itself.`);
    await pause(ASK_AGAIN_MS);
    if (page.lesson !== lesson || page.wanted !== language) return null;
  }
}

/* Without a voice for the language the lesson still plays, with captions. */
function setCharacter(character) {
  page.character = character;
  for (const b of document.querySelectorAll("[data-character]")) b.setAttribute("aria-pressed", String(b.dataset.character === character));
  $("poster").src = `img/teacher-${character}.webp`;
  teacher?.setCharacter(character);
  player.setGender(TEACHERS[character]);
  video.showCharacter?.(character);
  try { localStorage.setItem("learnx.teacher", character); } catch { /* private window */ }
}

/* The student always sees why the teacher sounds different, or is silent. */
function tellAboutVoice() {
  if (page.wanted !== page.language) return;          // the note says when the language is ready
  const { source, playing, voice, voiceAvailable } = player.state;
  page.toldSource = playing ? source : "";       // told once, not for every line
  if (!voice || (playing ? source === "server" || !source : voiceAvailable)) { $("language-note").hidden = true; return; }
  const why = serverVoice.reason || "The voice service did not answer";
  if (playing && source === "browser") {
    $("language-note").textContent = `${why}. This browser's own voice reads the lesson.`;
    $("language-note").hidden = false;
    video.notice($("language-note").textContent, 6);
    return;
  }
  const text = `${why}, and this browser has no ${ENGLISH_NAMES[page.language]} voice, so the lesson plays with captions only.`;
  $("language-note").textContent = text;
  $("language-note").hidden = false;
  video.notice(text, 7);
}

function useLanguage(language, translated) {
  const wasPlaying = player.state.playing;
  const index = player.state.ended ? 0 : player.state.index;
  page.language = language;
  loadScript(translated, index);
  tellAboutVoice();
  if (wasPlaying) player.play();
}

async function setLanguage(language) {
  const { lesson } = page;
  if (!lesson) return;
  page.wanted = language;
  showLanguage(language);
  showError("");
  try { localStorage.setItem("learnx.language", language); } catch { /* private window */ }
  if (language === page.language) { tellAboutLanguage(""); return; }
  try {
    // With the translation at hand the change happens in this very moment.
    const ready = language === "en" ? null : page.translations.get(`${lesson.id}:${language}`);
    if (language === "en" || ready) { tellAboutLanguage(""); useLanguage(language, ready); return; }
    tellAboutLanguage(`The ${ENGLISH_NAMES[language]} lesson is being prepared. The lesson goes on in ${ENGLISH_NAMES[page.language]} until then.`);
    const translated = await waitForLanguage(lesson, language);
    if (translated) useLanguage(language, translated);
  } catch (err) {
    if (page.lesson !== lesson || page.wanted !== language) return;
    page.wanted = page.language;
    tellAboutLanguage("");
    showError(err);
    video.notice(err.message, 7);
    showLanguage(page.language);
  }
}
function showLanguage(language) {
  $("language").value = language;
  video.showLanguage(language);
}

function playVideo() {
  loadTeacher();
  closeDoubt();
  if (player.state.playing) player.pause();
  else if (video.mode === "page") video.open();
  else player.play();
}

/* ---------- Activities and quiz ---------- */
const REF_ICONS = { image: "camera", video: "play", link: "file" };
function renderReferences(references) {
  $("refs-card").hidden = !references.length;
  $("refs").innerHTML = references.map((r) => `<li><a href="${escapeHtml(r.url)}" target="_blank" rel="noopener noreferrer">
    <span class="lx-tile" data-tone="cyan"><i class="lx-i" data-icon="${REF_ICONS[r.kind]}"></i></span><span>${escapeHtml(r.title)}<small>${escapeHtml(new URL(r.url).hostname)}</small></span></a></li>`).join("");
}

function renderPractice(content) {
  page.questions = null;
  $("activities-card").hidden = !content.activities.length;
  $("activities").innerHTML = content.activities.map((a) => `<li>${escapeHtml(a)}</li>`).join("");
  $("quiz-card").hidden = !content.quiz.length;
  $("quiz-score").textContent = `${content.quiz.length} question${content.quiz.length === 1 ? "" : "s"}`;
  $("quiz-info").textContent = `${quizTime(content.quiz.length)} minutes, full window`;
  $("quiz-start").textContent = "📝 Take the quiz";
  $("quiz").innerHTML = "";
}

/* ---------- Open a lesson ---------- */
async function openLesson(id, { push = true, autoplay = false } = {}) {
  const request = ++page.opening;
  player.pause();
  savePlace();
  closeDoubt();
  showError("");
  try {
    const lesson = await api.get(`/api/student/lessons/${id}`);
    if (request !== page.opening) return;            // another lesson was chosen meanwhile
    let translated = null;
    if (page.wanted !== "en") {
      // Ready translations answer at once. Otherwise the lesson opens in English and changes later.
      const answer = await Promise.race([askTranslation(lesson, page.wanted).catch(() => null), pause(1500)]);
      if (request !== page.opening) return;
      if (answer?.ready) translated = answer.sentences;
    }
    page.language = translated ? page.wanted : "en";
    page.lesson = lesson;
    page.recap = false;
    $("recap-btn").setAttribute("aria-pressed", "false");
    $("recap-btn").textContent = "⚡ 1 min recap";
    $("recap-btn").hidden = !lesson.recap.length;
    if (!timer.left) timer.played = 0;
    $("quiz-note").hidden = true;
    serverVoice.setLesson(lesson.id);
    if (translated) serverVoice.addLanguage(page.language);
    if (push) history.pushState({ lesson: id }, "", urlFor("lessonView", { course: lesson.course_id, lesson: id }));
    document.title = `${lesson.lesson_title} · LearnX`;
    $("lesson-title").textContent = lesson.lesson_title;
    $("crumb").textContent = `${lesson.course_name} › ${lesson.unit_name} · ${lesson.teacher_name}`;
    $("slide-title").textContent = lesson.lesson_title;
    $("done-badge").hidden = !lesson.completed;
    renderPractice(lesson.content);
    renderReferences(lesson.references);
    $("lesson").hidden = false;
    tellAboutLanguage("");
    loadScript(translated, lesson.position);
    tellAboutVoice();
    showLanguage(page.wanted);
    prepareLanguages(lesson);
    prepareNext();
    if (autoplay) player.play();
    if (page.wanted !== page.language) setLanguage(page.wanted);
  } catch (err) {
    if (request === page.opening) showError(err);
  }
}

function step(offset, autoplay = player.state.playing) {
  const lessons = allLessons();
  const next = lessons[lessons.findIndex((l) => l.id === page.lesson.id) + offset];
  return next ? openLesson(next.id, { autoplay }) : null;
}

/* ---------- Ask a Doubt (M2-K07) ----------
 * Everything happens inside the lesson video: the student asks, and the teacher explains the answer
 * on the same board, with pictures and gestures, as in the lesson. */
const ASK_ME = { en: "Yes, tell me your doubt", ta: "சொல்லுங்க, என்ன doubt?", te: "చెప్పండి, మీ doubt ఏమిటి?" };
const IS_CLEAR = { en: "Is it clear now?", ta: "இப்போ புரிஞ்சுதா?", te: "ఇప్పుడు అర్థమైందా?" };
function showOnBoard(text, meaning, kind) {
  showBoard({ kind: "teach", source: meaning }, text);
  visuals.show({ sentence: meaning, topic: page.doubtAbout, kind });
  visuals.setPlaying(true);
}
/* Somebody speaks without raising a hand. After two times without a doubt the lesson is not stopped again, only a note appears. */
const REST_MS = 15000;
let emptyStops = 0;
const speechWatch = createSpeechWatch({
  onSpeech() {
    speechWatch.rest(performance.now(), REST_MS);
    if (emptyStops >= 2) video.notice("Please listen quietly. For a doubt, raise your hand: press ✋ Ask a Doubt.", 6);
    else openDoubt(true, { interrupted: true });
  },
});
function hearClass(level) {
  if (player.state.playing && !player.state.loading && video.mode === "popup" && !page.doubt) speechWatch.feed(level, performance.now());
}
function openDoubt(wasPlaying = player.state.playing, { interrupted = false } = {}) {
  if (page.doubt || !page.lesson) return;
  resumeAfterDoubt = wasPlaying;
  player.pause();
  loadTeacher();
  video.setMode("popup");
  page.doubt = true;
  $("stage").classList.add("lv-doubting");
  $("doubt-panel").hidden = false;
  teacher?.setState("listening");
  $("doubt-title").lang = page.language;
  $("doubt-at").textContent = `Lesson paused at: “${page.sentences[player.state.index] || ""}”`;
  $("begin-btn").hidden = player.state.index === 0;
  document.dispatchEvent(new CustomEvent("lx:ask-doubt", {
    detail: {
      lessonId: page.lesson.id, sentence: page.lines[player.state.index]?.source || "", container: $("doubt-chat"),
      language: () => page.language, voice: () => player.state.gender, aloud: () => player.state.voice, speed: () => player.state.speed,
      onStep(step) {
        $("doubt-panel").dataset.step = $("stage").dataset.doubt = step;
        $("doubt-title").textContent = (step === "done" ? IS_CLEAR : ASK_ME)[page.language];
      },
      onThink(question) {
        emptyStops = 0;
        page.doubtAbout = keywords(question, 1)[0] || "";       // the centre of the pictures; a Tamil doubt can have no English word
        $("screen-label").textContent = "Your doubt";
        showOnBoard(question, question, "check");
      },
      interrupted, resume() { closeDoubt({ resume: true, always: true }); }, noDoubt() { emptyStops += 1; },
      onStart(text, meaning, isLast, isInstruction) {
        if (isInstruction) {
          $("screen-label").textContent = "Classroom";
          page.doubtAbout = page.lesson.lesson_title;
          showOnBoard(text, meaning, "listen");
          return;
        }
        page.doubtAbout ||= keywords(meaning, 1)[0] || page.lesson.lesson_title;
        const check = isLast && meaning.endsWith("?");
        $("screen-label").textContent = check ? "Is it clear?" : "Your doubt, explained";
        showOnBoard(text, meaning, check ? "check" : undefined);
      },
      onSpeak(text, char, meaning, hasVoice) {
        teacher?.say(text, char, { speed: player.state.speed, voice: hasVoice, meaning });
        teacher?.setState("speaking");
        visuals.setPlaying(true);
        lightWords({ playing: true, char }, text.length);
        visuals.follow(char / Math.max(1, text.length));
      },
      onVoice(source) { page.doubtVoice = source; },
      onQuiet() { teacher?.setState("listening"); visuals.setPlaying(false); },
    },
  }));
}
function closeDoubt({ resume = false, always = false } = {}) {
  if (!page.doubt) return;
  document.dispatchEvent(new CustomEvent("lx:doubt-closed"));
  page.doubt = false;
  $("doubt-panel").hidden = true;
  $("stage").classList.remove("lv-doubting");
  visuals.setPlaying(false);
  teacher?.setState("idle");
  page.shownIndex = -1;               // the board goes back to the line of the lesson
  showSentence(player.state);
  if (resume && (resumeAfterDoubt || always)) video.open();
  resumeAfterDoubt = false;
  speechWatch.rest(performance.now(), REST_MS);
}

/* ---------- Hologram mode: only the teacher, on black, full screen ---------- */
let hintTimer = 0;
function setHologram(on) {
  $("stage").classList.toggle("lv-holo", on);
  document.body.classList.toggle("lv-holo-open", on);
  $("stage").classList.toggle("lv-holo-panel", on && page.panel);
  teacher?.setHologram(on, page.panel);
  visuals.setClear(on);
  visuals.setShown(on ? page.panel : video.mode === "popup");
  $("holo-hint").hidden = !on;
  clearTimeout(hintTimer);
  if (on) hintTimer = setTimeout(() => { $("holo-hint").hidden = true; }, 3500);
  else $("holo-btn").focus();
}
async function enterHologram() {
  video.setMode("page");
  loadTeacher();
  setHologram(true);
  try { await $("stage").requestFullscreen(); } catch { /* the page still shows it over everything */ }
}
document.addEventListener("fullscreenchange", () => {
  if (!document.fullscreenElement && $("stage").classList.contains("lv-holo")) setHologram(false);
});

/* ---------- 3D teacher ----------
 * The page opens with a still picture of the teacher. The 3D teacher replaces it at
 * the first mouse, touch, scroll or key action, so opening a lesson stays fast. */
const FIRST_ACTIONS = ["pointermove", "pointerdown", "touchstart", "wheel", "keydown"];
let teacherRequested = false;
async function loadTeacher() {
  if (teacherRequested) return;
  teacherRequested = true;
  for (const type of FIRST_ACTIONS) window.removeEventListener(type, loadTeacher);
  try {
    const { createTeacher } = await import("./teacher3d.js?v=2");
    teacher = createTeacher($("teacher"), { character: page.character, reducedMotion: matchMedia("(prefers-reduced-motion: reduce)").matches });
    teacher.followVoice(() => (page.doubt ? page.doubtVoice?.() : player.voiceNow()));
    window.learnxTeacher = teacher;      // for checking teacher.quality in the browser console
    if ($("stage").classList.contains("lv-holo")) teacher.setHologram(true, page.panel);
    teacher.setCentred(video.mode === "mini");
    teacher.setAside(video.mode === "popup");
    teacher.setState(page.doubt ? "listening" : player.state.playing ? "speaking" : "idle");
    $("stage").classList.add("lv-ready");
  } catch (err) {
    // No WebGL on this computer: the still picture of the teacher stays.
    teacher = null;
    console.info("3D teacher not available, showing the picture instead:", err.message);
  }
}

/* ---------- Events ---------- */
function readSpeed() {
  try { return Number(localStorage.getItem("learnx.speed")) || 1; } catch { return 1; }
}

/* The topics can stand on either side of the video, or be hidden. */
function setupLayout() {
  const layout = $("lesson");
  const choice = (id, name, className) => {
    const show = (on) => { layout.classList.toggle(className, on); $(id).setAttribute("aria-pressed", String(id === "topics-btn" ? !on : on)); };
    try { show(localStorage.getItem(name) === "1"); } catch { show(false); }
    $(id).addEventListener("click", () => {
      const on = !layout.classList.contains(className);
      show(on);
      try { localStorage.setItem(name, on ? "1" : ""); } catch { /* private window */ }
    });
  };
  choice("topics-btn", "learnx.topics-hidden", "lv-no-topics");
  choice("swap-btn", "learnx.topics-right", "lv-swapped");
}

function bindEvents() {
  const speed = SPEEDS.includes(readSpeed()) ? readSpeed() : 1;
  $("speed").innerHTML = SPEEDS.map((s) => `<option value="${s}" ${s === speed ? "selected" : ""}>${s}x</option>`).join("");
  player.setSpeed(speed);
  $("speed").addEventListener("change", () => setSpeed(Number($("speed").value)));
  try { page.language = localStorage.getItem("learnx.language") || "en"; } catch { /* private window */ }
  if (!LANGUAGES[page.language]) page.language = "en";
  page.wanted = page.language;
  $("language").innerHTML = Object.entries(LANGUAGES).map(([code, name]) => `<option value="${code}" lang="${code}">${name}</option>`).join("");
  $("language").value = page.language;
  $("language").addEventListener("change", () => setLanguage($("language").value));
  window.speechSynthesis?.addEventListener?.("voiceschanged", () => { if (player.state.voiceAvailable && page.wanted === page.language) $("language-note").hidden = true; });
  let character = null;
  try { character = localStorage.getItem("learnx.teacher"); } catch { /* private window */ }
  setCharacter(TEACHERS[character] ? character : FIRST_TEACHER);
  for (const b of document.querySelectorAll("[data-character]")) b.addEventListener("click", () => { loadTeacher(); setCharacter(b.dataset.character); });
  $("play-btn").addEventListener("click", playVideo);
  $("voice-btn").addEventListener("click", () => player.setVoice(!player.state.voice));
  $("prev-btn").addEventListener("click", () => step(-1));
  $("next-btn").addEventListener("click", () => step(1));
  $("quiz-next").addEventListener("click", () => { step(1); scrollTo({ top: 0, behavior: "smooth" }); });
  $("recap-btn").addEventListener("click", () => { if (page.lesson) showRecap(!page.recap); });
  $("seek").addEventListener("input", () => player.seek(Number($("seek").value)));
  $("holo-btn").addEventListener("click", enterHologram);
  $("doubt-btn").addEventListener("click", () => openDoubt());
  $("resume-btn").addEventListener("click", () => closeDoubt({ resume: true, always: true }));
  $("begin-btn").addEventListener("click", () => { player.seek(0); closeDoubt({ resume: true, always: true }); });
  $("timer").innerHTML = `<option value="0">⏱ Timer</option>${TIMER_MINUTES.map((m) => `<option value="${m}">⏱ ${m} min</option>`).join("")}<option value="custom">⏱ My time</option>`;
  $("timer").addEventListener("change", chooseTimer);
  $("timer-custom").addEventListener("change", chooseTimer);
  setupLayout();
  for (const box of [$("transcript"), $("outline")]) {
    box.addEventListener("click", (e) => {
      const seek = e.target.closest("[data-seek]");
      const link = e.target.closest("[data-lesson]");
      if (seek) player.seek(Number(seek.dataset.seek));
      else if (link && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
        e.preventDefault();
        openLesson(Number(link.dataset.lesson));
      }
    });
  }
  $("quiz-start").addEventListener("click", () => openQuiz(""));
  document.addEventListener("keydown", (e) => {
    if (quizRoom.open || page.doubt) return;             // doubt.js has its own keys
    const holo = $("stage").classList.contains("lv-holo");
    if (holo && e.key.toLowerCase() === "v") { page.panel = !page.panel; setHologram(true); return; }
    if (!holo && video.key(e)) return;
    if (e.key === "Escape" && holo && !document.fullscreenElement) setHologram(false);
    // Space plays and pauses, unless a control that uses Space has the focus.
    if (e.key === " " && (holo || !e.target.closest("button, a, input, select, textarea, video"))) {
      e.preventDefault();
      if (holo) player.toggle(); else playVideo();
    }
  });
  window.addEventListener("popstate", () => {
    const id = Number(new URLSearchParams(location.search).get("lesson"));
    if (id) openLesson(id, { push: false });
  });
  window.addEventListener("pagehide", () => { savePlace(); player.stop(); });
  // The video goes on when a device is blocked or missing; the note says why.
  const problems = {};
  const onError = (kind) => (text) => { problems[kind] = text; tellAboutDevices(Object.values(problems).filter(Boolean).join(" ")); };
  const view = createSelfView({ box: $("self-view"), video: $("self-video"), level: $("self-level"), onLevel: hearClass });
  const microphone = setupDeviceBadge($("mic-btn"), "audio", { onError: onError("mic"), onChange: view.microphone });
  const camera = setupDeviceBadge($("cam-btn"), "video", { onError: onError("cam"), onChange: view.camera });
  // One question after the other: some browsers drop the second one when both are asked together.
  devices.follow = (playing) => { camera.auto(playing).then(() => microphone.auto(devices.playing)); };
}

function showEmpty(text) {
  $("empty-text").textContent = text;
  $("empty-link").href = urlFor("studentHome");
  $("empty").hidden = false;
}

async function start() {
  const params = new URLSearchParams(location.search);
  let courseId = Number(params.get("course"));
  let lessonId = Number(params.get("lesson"));
  try {
    if (!courseId) {
      const { continue_learning: next, courses } = await api.get("/api/student/dashboard");
      courseId = next ? next.course_id : courses.find((c) => c.approved_lessons)?.id;
      lessonId = next ? next.lesson_id : 0;
      if (!courseId) { showEmpty("Open a course from your dashboard to start a lesson."); return; }
    }
    page.course = await api.get(`/api/student/courses/${courseId}/lessons`);
    const lessons = allLessons();
    if (!lessons.length) { showEmpty("This course has no approved lessons yet. Your teacher is still reviewing them."); return; }
    if (!lessonId) lessonId = (lessons.find((l) => !l.completed) || lessons[0]).id;
    await openLesson(lessonId, { push: false });
    if (!page.lesson) { showEmpty("This lesson is not available. Choose another one from your dashboard."); return; }
    history.replaceState({ lesson: lessonId }, "", urlFor("lessonView", { course: courseId, lesson: lessonId }));
    for (const type of FIRST_ACTIONS) window.addEventListener(type, loadTeacher, { passive: true });
  } catch (err) {
    showError(err);
    showEmpty("Choose a course from your dashboard.");
  }
}

const user = requireRole("student");
if (user) {
  renderShell({ user, active: "lessonView", title: "Lesson View" });
  bindEvents();
  start();
}
