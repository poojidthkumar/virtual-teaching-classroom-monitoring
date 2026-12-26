/*
 * Quiz in the full window, with a timer.
 *
 * A web page cannot lock a computer. It covers the questions when the student leaves
 * the quiz, counts it, and hands the quiz in the third time. Copying, the menu of the
 * right mouse button and printing are switched off while the quiz is open.
 */
import { escapeHtml } from "/ui/core/js/layout.js";
import { clock } from "./video-player.js";

const SECONDS_PER_QUESTION = 60;
const LEAVES_ALLOWED = 2;
const BLOCKED_KEYS = ["c", "x", "a", "p", "s", "u"];

/* onOpen() runs before the quiz covers the page; onDone({ answers, right, total, seconds, leaves, reason }) after it. */
export function createQuizRoom({ onOpen, onDone, onClose }) {
  let box = null;
  let quiz = [];
  let answers = [];
  let deadline = 0;
  let begun = 0;
  let leaves = 0;
  let running = false;
  let away = false;
  let full = false;                 // the browser gave the full screen
  let timer = 0;
  let focusBefore = null;

  const seconds = () => quiz.length * SECONDS_PER_QUESTION;
  const part = (name) => box.querySelector(`[data-part="${name}"]`);

  /* First card: the student starts the quiz with a click, which the browser needs for the full screen. */
  function offer(questions, { title, text }) {
    if (box) return;
    onOpen?.();
    quiz = questions;
    focusBefore = document.activeElement;
    box = document.createElement("div");
    box.className = "lv-exam";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.setAttribute("aria-labelledby", "exam-title");
    box.innerHTML = `<div class="lv-exam-card"><h2 id="exam-title"></h2><p data-part="text"></p>
      <ul><li>${quiz.length} question${quiz.length === 1 ? "" : "s"}, ${clock(seconds())} minutes in total</li><li>The quiz opens in the full window. Do not go to another window or tab</li>
        <li>After leaving it ${LEAVES_ALLOWED + 1} times the quiz is handed in</li><li>Copying is switched off</li></ul>
      <div class="lx-row"><button class="lx-btn lx-btn-primary" data-exam="start" type="button">Take the quiz</button>
        <button class="lx-btn lx-btn-secondary" data-exam="later" type="button">Later</button></div></div>`;
    box.querySelector("h2").textContent = title;
    part("text").textContent = text;
    document.body.append(box);
    document.body.classList.add("lv-exam-open");
    for (const other of document.body.children) if (other !== box && other.tagName !== "SCRIPT") other.inert = true;
    box.addEventListener("click", click);
    box.querySelector("button").focus();
  }

  async function start() {
    if (document.fullscreenElement) await document.exitFullscreen().catch(() => {});
    full = await box.requestFullscreen?.({ navigationUI: "hide" }).then(() => true, () => false) ?? false;       // iPhones have no full screen for pages
    if (!box) return;
    answers = quiz.map(() => null);
    leaves = 0;
    away = false;
    box.innerHTML = `<header class="lv-exam-top"><strong id="exam-title">Quiz</strong><span class="lx-badge" data-part="count"></span>
        <span class="lx-badge lx-badge-warning" data-part="leaves" hidden></span><span class="lv-exam-time" role="timer" data-part="time"></span></header>
      <div class="lv-exam-body">${quiz.map((q, i) => `
        <fieldset class="lv-question" data-question="${i}"><legend>${i + 1}. ${escapeHtml(q.question)}</legend>
          <div class="lv-options">${q.options.map((o, j) => `<button type="button" class="lv-option" data-option="${j}" aria-pressed="false"><b>${"ABCD"[j]}</b><span>${escapeHtml(o)}</span></button>`).join("")}</div></fieldset>`).join("")}
        <div class="lv-exam-end"><button class="lx-btn lx-btn-success" data-exam="finish" type="button">Finish the quiz</button><span class="lx-regular" role="status" data-part="open"></span></div></div>
      <div class="lv-exam-card lv-exam-away" data-part="away" role="alertdialog" aria-label="You left the quiz" hidden><h2>You left the quiz</h2><p data-part="away-text"></p>
        <button class="lx-btn lx-btn-primary" data-exam="back" type="button">Back to the quiz</button></div>`;
    begun = Date.now();
    deadline = begun + seconds() * 1000;
    running = true;
    listen(true);
    showCount();
    tick();
    timer = setInterval(tick, 250);
    box.querySelector(".lv-option").focus({ preventScroll: true });
  }

  function tick() {
    const left = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
    part("time").textContent = `⏱ ${clock(left)}`;
    part("time").classList.toggle("is-low", left <= 30);
    if (!left) finish("Time is over.");
  }
  function showCount() {
    const done = answers.filter((a) => a !== null).length;
    part("count").textContent = `${done} of ${quiz.length} answered`;
    part("open").textContent = "";
  }

  function click(e) {
    const option = e.target.closest(".lv-option");
    if (option && running && !away) {
      const question = option.closest("[data-question]");
      answers[Number(question.dataset.question)] = Number(option.dataset.option);
      for (const b of question.querySelectorAll(".lv-option")) b.setAttribute("aria-pressed", String(b === option));
      showCount();
      return;
    }
    const action = e.target.closest("[data-exam]")?.dataset.exam;
    if (action === "start") start();
    else if (action === "later") close();
    else if (action === "back") back();
    else if (action === "finish") {
      const open = answers.filter((a) => a === null).length;
      if (open && !part("open").textContent) part("open").textContent = `${open} not answered. Press Finish again to hand in the quiz.`;
      else finish("");
    }
  }

  /* ---------- Leaving the quiz ---------- */
  function left() {
    if (!running || away) return;
    away = true;
    leaves += 1;
    if (leaves > LEAVES_ALLOWED) { finish(`You left the quiz ${leaves} times, so it was handed in.`); return; }
    part("leaves").hidden = false;
    part("leaves").textContent = `Left ${leaves} of ${LEAVES_ALLOWED}`;
    part("away-text").textContent = `The time goes on. ${leaves === LEAVES_ALLOWED ? "Leaving once more hands in the quiz." : "This was counted."}`;
    part("away").hidden = false;
    part("away").querySelector("button").focus();
  }
  async function back() {
    if (full && !document.fullscreenElement) await box.requestFullscreen({ navigationUI: "hide" }).catch(() => {});
    if (!running) return;
    part("away").hidden = true;
    away = false;
  }
  const hidden = () => { if (document.hidden) left(); };
  const smaller = () => { if (full && !document.fullscreenElement) left(); };
  const block = (e) => e.preventDefault();
  function keys(e) {
    if ((e.ctrlKey || e.metaKey) && BLOCKED_KEYS.includes(e.key.toLowerCase())) e.preventDefault();
    e.stopPropagation();              // the keys of the video player rest
  }
  function listen(on) {
    const change = on ? "addEventListener" : "removeEventListener";
    document[change]("visibilitychange", hidden);
    document[change]("fullscreenchange", smaller);
    window[change]("blur", left);
    window[change]("keydown", keys, true);
    for (const type of ["copy", "cut", "contextmenu", "dragstart", "selectstart"]) document[change](type, block);
  }

  function finish(reason) {
    if (!running) return;
    running = false;
    clearInterval(timer);
    listen(false);
    const result = { answers, total: quiz.length, right: answers.filter((a, i) => a === quiz[i].answer).length,
      seconds: Math.min(seconds(), Math.round((Date.now() - begun) / 1000)), leaves, reason };
    close();
    onDone(result);
  }
  function close() {
    if (document.fullscreenElement === box) document.exitFullscreen().catch(() => {});
    box.remove();
    box = null;
    document.body.classList.remove("lv-exam-open");
    for (const other of document.body.children) other.inert = false;
    focusBefore?.focus?.({ preventScroll: true });
    onClose?.();
  }

  return { offer, get open() { return Boolean(box); } };
}

export const quizTime = (questions) => clock(questions * SECONDS_PER_QUESTION);
