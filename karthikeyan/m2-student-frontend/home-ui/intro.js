/*
 * The speaking introduction on the home and login pages: the hologram teacher
 * explains LearnX, and every sentence is one branch of the mind map.
 *
 *   const intro = createIntro({ stage, map, caption, button });
 *   intro.show("student", "ta");        // texts from GET /api/public/intro/{role}
 *
 * The voice comes from the server, else from the browser, else the texts light up
 * at reading speed. Nothing is spoken before the visitor presses the button.
 */
import { api } from "/ui/core/js/api.js";
import { escapeHtml } from "/ui/core/js/layout.js";
import { pickVoice } from "/ui/student/student-lesson-view/player.js";

const BUTTON = {
  en: ["▶ Listen", "■ Stop"], ta: ["▶ கேளுங்க", "■ நிறுத்து"], te: ["▶ వినండి", "■ ఆపండి"],
};
const MS_PER_LETTER = 72;
const VOICE_START_MS = 3000;
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

export function readLanguage() {
  try { const code = localStorage.getItem("learnx.language"); return BUTTON[code] ? code : "en"; } catch { return "en"; }
}
export function saveLanguage(code) {
  try { localStorage.setItem("learnx.language", code); } catch { /* private window */ }
}

function drawMap(map, title, lines) {
  const step = 100 / lines.length;
  map.innerHTML = `
    <strong class="intro-root">${escapeHtml(title)}</strong>
    <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${lines.map((_, i) => {
      const y = step * (i + 0.5);
      return `<path d="M0 50 C55 50 45 ${y} 100 ${y}"/>`;
    }).join("")}</svg>
    <ol>${lines.map((line, i) => `<li><button type="button" data-line="${i}">${escapeHtml(line.label)}</button></li>`).join("")}</ol>`;
}

export function createIntro({ stage, map, caption, button }) {
  const canvas = stage.querySelector("canvas");
  const sound = new Audio();
  let lines = [];
  let role = "";
  let language = "en";
  let run = 0;                 // changes when the speech stops, so late answers are ignored
  let playing = false;
  let teacher = null;
  let loading = null;

  function loadTeacher() {
    loading ||= import("/ui/student/student-lesson-view/teacher3d.js").then(({ createTeacher }) => {
      teacher = createTeacher(canvas, { character: "female", reducedMotion });
      teacher.setCentred(true);
      stage.classList.add("is-live");
    }).catch((err) => console.info("3D teacher not available, showing the picture instead:", err.message));
    return loading;
  }

  function mark(index) {
    map.querySelectorAll("path").forEach((path, i) => path.classList.toggle("is-on", i === index));
    map.querySelectorAll("button").forEach((b, i) => {
      if (i === index) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
    });
    caption.textContent = lines[index]?.text || "";
  }
  function showButton() {
    [button.textContent] = playing ? [BUTTON[language][1]] : BUTTON[language];
    button.lang = language;
    button.setAttribute("aria-pressed", String(playing));
  }
  function stop() {
    run += 1;
    playing = false;
    sound.pause();
    window.speechSynthesis?.cancel();
    teacher?.setState("idle");
    showButton();
  }

  const wait = (ms) => new Promise((done) => setTimeout(done, ms));
  async function playServer(index, id) {
    const { audio, marks } = await api.get(`/api/public/intro/${role}/speech/${index}?language=${language}`, { auth: false });
    if (id !== run) return;
    sound.src = URL.createObjectURL(new Blob([Uint8Array.from(atob(audio), (c) => c.charCodeAt(0))], { type: "audio/mpeg" }));
    try {
      await sound.play();
      const { text } = lines[index];
      while (id === run && !sound.ended && !sound.error) {
        const at = marks.findLast(([start]) => start <= sound.currentTime * 1000 + 40);
        teacher?.say(text, at ? at[1] : 0, { voice: true });
        await wait(50);
      }
    } finally { URL.revokeObjectURL(sound.src); }
  }
  function playBrowser(index, id) {
    const found = window.speechSynthesis && pickVoice(speechSynthesis.getVoices(), language, "female");
    if (!found) throw new Error("no voice");
    const { text } = lines[index];
    return new Promise((done, fail) => {
      const speech = new SpeechSynthesisUtterance(text);
      speech.voice = found.voice;
      speech.lang = found.voice.lang;
      speech.pitch = found.pitch;
      const late = setTimeout(() => fail(new Error("no sound")), VOICE_START_MS);
      const limit = setTimeout(done, text.length * MS_PER_LETTER * 2.5 + 5000);        // some browsers lose the end event
      const over = (then) => () => { clearTimeout(late); clearTimeout(limit); then(); };
      speech.onstart = () => clearTimeout(late);
      speech.onboundary = (e) => { if (id === run) teacher?.say(text, e.charIndex, { voice: true }); };
      speech.onend = over(done);
      speech.onerror = over(() => (id === run ? fail(new Error("no sound")) : done()));
      speechSynthesis.speak(speech);
    });
  }

  async function play(from = 0) {
    stop();
    const id = run;
    playing = true;
    showButton();
    loadTeacher();
    for (let i = from; i < lines.length && id === run; i++) {
      mark(i);
      teacher?.setState("speaking");
      teacher?.say(lines[i].text, 0);
      await playServer(i, id).catch(() => id === run && playBrowser(i, id)).catch(() => id === run && wait(lines[i].text.length * MS_PER_LETTER));
      if (id !== run) return;
      teacher?.setState("idle");
      await wait(450);
    }
    if (id === run) stop();
  }

  button.addEventListener("click", () => (playing ? stop() : play()));
  map.addEventListener("click", (e) => { const b = e.target.closest("[data-line]"); if (b) play(Number(b.dataset.line)); });
  window.addEventListener("pagehide", stop);

  let asked = 0;
  return {
    async show(nextRole, nextLanguage) {
      const request = ++asked;
      const goOn = playing;
      stop();
      const answer = await api.get(`/api/public/intro/${nextRole}?language=${nextLanguage}`, { auth: false });
      if (request !== asked) return;
      [role, language, lines] = [nextRole, nextLanguage, answer.lines];
      map.lang = caption.lang = language;
      drawMap(map, answer.title, lines);
      mark(-1);
      caption.textContent = lines[0].text;
      showButton();
      if (goOn) play();
    },
    loadTeacher,
    stop,
  };
}
