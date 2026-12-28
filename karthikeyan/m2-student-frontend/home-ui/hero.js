/*
 * Live scene at the top of the home page: the 3D teacher explains a few lines on the animated board, without sound.
 *
 *   const hero = createHero(box);   hero.setLanguage("ta");
 *
 * The still picture stays until the scene is ready, and also without WebGL or with reduced motion.
 * Nothing is drawn while the scene is outside the screen.
 */
import { createVisuals, keywords } from "/ui/student/student-lesson-view/visuals.js";
import { escapeHtml } from "/ui/core/js/layout.js";

/* The English line also chooses the picture and the gesture. A Tamil and a Telugu reader should check the others. */
const LINES = [
  { en: "An operating system runs every program.", ta: "எல்லா program-ஐயும் operating system தான் ஓட்டும்.", te: "ప్రతి program ను operating system నడుపుతుంది." },
  { en: "It gives memory to each program.", ta: "ஒவ்வொரு program-க்கும் அது memory குடுக்கும்.", te: "ప్రతి program కు అది memory ఇస్తుంది." },
  { en: "It keeps your files in folders.", ta: "உங்க files-அ folder-ல பத்திரமா வெச்சிருக்கும்.", te: "మీ files ను folder లో భద్రంగా ఉంచుతుంది." },
  { en: "It connects the keyboard, the screen and the printer.", ta: "Keyboard, screen, printer எல்லாத்தையும் இணைக்கும்.", te: "Keyboard, screen, printer అన్నిటినీ కలుపుతుంది." },
];
const TOPIC = "Operating System";
const CHARS_PER_SECOND = 13;
const REST_MS = 1500;
const STEP_MS = 60;

export function createHero(box) {
  const board = box.querySelector("[data-hero='words']");
  const button = box.querySelector("button");
  let language = "en";
  let teacher = null;
  let visuals = null;
  let line = -1;
  let char = 0;
  let restUntil = 0;
  let timer = 0;
  let onScreen = false;
  let paused = false;

  function next() {
    line = (line + 1) % LINES.length;
    char = 0;
    const source = LINES[line].en;
    const text = LINES[line][language];
    const important = new Set(keywords(source, 3));
    let at = 0;
    board.lang = language;
    board.innerHTML = text.split(" ").map((word) => {
      const isKey = language === "en" ? important.has(word.replace(/\W/g, "")) : /[A-Za-z]{3}/.test(word);
      const span = `<span data-at="${at}"${isKey ? ' class="is-key"' : ""}>${escapeHtml(word)}</span>`;
      at += word.length + 1;
      return span;
    }).join(" ");
    visuals.show({ sentence: source, topic: TOPIC });
    teacher.setState("speaking");
  }
  function step() {
    const now = performance.now();
    if (restUntil) {
      if (now < restUntil) return;
      restUntil = 0;
      next();
    }
    const { [language]: text, en: meaning } = LINES[line];
    char += (CHARS_PER_SECOND * STEP_MS) / 1000;
    teacher.say(text, Math.min(text.length, Math.floor(char)), { meaning });
    visuals.follow(Math.min(1, char / text.length));
    for (const word of board.children) word.classList.toggle("is-said", Number(word.dataset.at) <= char);
    if (char >= text.length) {
      teacher.setState("idle");
      restUntil = now + REST_MS;
    }
  }
  function run() {
    clearInterval(timer);
    const on = Boolean(teacher) && onScreen && !paused && !document.hidden;
    visuals?.setPlaying(on);
    if (on) timer = setInterval(step, STEP_MS); else if (!restUntil) teacher?.setState("idle");
  }

  async function start() {
    try {
      const { createTeacher } = await import("/ui/student/student-lesson-view/teacher3d.js?v=2");
      teacher = createTeacher(box.querySelector("[data-hero='teacher']"), { character: "male" });
      teacher.setAside(true);
      visuals = createVisuals(box.querySelector("[data-hero='board']"));
      visuals.setShown(true);
      next();
      box.classList.add("is-live");
      button.hidden = false;
      run();
    } catch (err) {
      teacher = null;
      console.info("Live scene not available, showing the picture instead:", err.message);
    }
  }

  button.addEventListener("click", () => {
    paused = !paused;
    button.textContent = paused ? "▶" : "⏸";
    button.setAttribute("aria-label", paused ? "Play the animation" : "Pause the animation");
    box.classList.toggle("is-paused", paused);
    run();
  });
  document.addEventListener("visibilitychange", run);
  new IntersectionObserver(([entry]) => { onScreen = entry.isIntersecting; run(); }, { threshold: 0.15 }).observe(box);
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    // After the page itself, so the text and the buttons are there first
    if (document.readyState === "complete") start(); else window.addEventListener("load", start, { once: true });
  }

  return {
    setLanguage(code) {
      if (code === language) return;
      language = code;
      if (!teacher) return;
      restUntil = 0;
      line -= 1;             // the same line again, in the new language
      next();
    },
  };
}
