/*
 * The speaking introduction on the home and login pages: the hologram teacher
 * explains LearnX, and every sentence is one branch of the mind map.
 *
 *   const intro = createIntro({ stage, map, caption, button });
 *   intro.show("student", "ta");        // texts from GET /api/public/intro/{role}
 *
 * The voice comes from the server, else from the browser, else the texts light up
 * at reading speed.
 *
 *   intro.enter();  intro.leave();      the stage is on the screen, or not: she starts and stops by herself
 *
 * Browsers allow sound only after the first click or key on a site. Until then she speaks
 * without sound, and the first click or key anywhere turns the sound on.
 */
import { api } from "/ui/core/js/api.js";
import { escapeHtml } from "/ui/core/js/layout.js";
import { createLips } from "/ui/student/student-lesson-view/lip-sync.js";
import { pickVoice } from "/ui/student/student-lesson-view/player.js";

const BUTTON = {
  en: ["▶ Listen", "■ Stop"], ta: ["▶ கேளுங்க", "■ நிறுத்து"], te: ["▶ వినండి", "■ ఆపండి"],
};
const SOUND_ON = { en: "🔊 Click for sound", ta: "🔊 Sound-க்கு click பண்ணுங்க", te: "🔊 Sound కోసం click చేయండి" };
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
  let current = 0;             // the line she says
  let muted = false;           // the browser does not allow sound yet
  let silenced = false;        // stopped by the visitor: she does not start again by herself
  let onScreen = false;
  let unlockedAt = -Infinity;
  let lips = null;
  const sounds = new Map();

  function loadTeacher() {
    loading ||= import("/ui/student/student-lesson-view/teacher3d.js?v=2").then(({ createTeacher }) => {
      teacher = createTeacher(canvas, { character: "female", reducedMotion });
      teacher.setClose(true);
      teacher.followVoice(() => (lips && !sound.paused ? lips.at(sound.currentTime * 1000, lines[current].text) : null));
      if (playing) teacher.setState("speaking");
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
    button.textContent = playing && muted ? SOUND_ON[language] : BUTTON[language][playing ? 1 : 0];
    button.classList.toggle("is-calling", playing && muted);
    button.lang = language;
    button.setAttribute("aria-pressed", String(playing));
  }
  function stop() {
    run += 1;
    playing = false;
    sound.pause();
    lips = null;
    window.speechSynthesis?.cancel();
    teacher?.setState("idle");
    showButton();
  }

  const wait = (ms) => new Promise((done) => setTimeout(done, ms));
  /* The sound of a line; asked for once, also when it is fetched early. */
  function fetchLine(index) {
    const key = `${role}/speech/${index}?language=${language}`;
    if (!sounds.has(key)) {
      sounds.set(key, api.get(`/api/public/intro/${key}`, { auth: false, quiet: true }).then(({ audio, marks }) => {
        const bytes = Uint8Array.from(atob(audio), (c) => c.charCodeAt(0));
        return { url: URL.createObjectURL(new Blob([bytes], { type: "audio/mpeg" })), lips: createLips(bytes, marks), marks };
      }));
      sounds.get(key).catch(() => sounds.delete(key));
    }
    return sounds.get(key);
  }
  async function playServer(index, id) {
    const item = await fetchLine(index);
    if (id !== run) return;
    if (index + 1 < lines.length) fetchLine(index + 1).catch(() => {});
    lips = item.lips;
    sound.src = item.url;
    await sound.play();                    // the lips start with the sound, not before it
    const { text } = lines[index];
    teacher?.setState("speaking");
    while (id === run && !sound.ended && !sound.error) {
      const at = item.marks.findLast(([start]) => start <= sound.currentTime * 1000 + 40);
      teacher?.say(text, at ? at[1] : 0, { voice: true });
      await wait(50);
    }
  }
  /* Without sound: the lips follow the text at reading speed. */
  async function playSilent(index, id) {
    const { text } = lines[index];
    teacher?.setState("speaking");
    teacher?.say(text, 0);
    await Promise.race([wait(text.length * MS_PER_LETTER), new Promise((done) => { const timer = setInterval(() => { if (id !== run) { clearInterval(timer); done(); } }, 100); setTimeout(() => clearInterval(timer), text.length * MS_PER_LETTER); })]);
  }

  /* The first click or key on the page: say the line again, with sound. */
  function unlock(e) {
    if (e.type === "keydown" && ["Escape", "Tab", "Shift", "Control", "Alt", "Meta"].includes(e.key)) return;
    listenForUnlock(false);
    muted = false;
    unlockedAt = performance.now();
    if (playing) play(current);
  }
  function listenForUnlock(on) {
    for (const type of ["pointerup", "keydown"]) document[on ? "addEventListener" : "removeEventListener"](type, unlock, true);
  }
  function setMuted() {
    if (muted) return;
    muted = true;
    listenForUnlock(true);
    showButton();
  }
  async function sayLine(i, id) {
    if (!muted) {
      try { await playServer(i, id); return; } catch (err) { if (id === run && err.name === "NotAllowedError") setMuted(); }
    }
    if (id === run && !muted) {
      try { await playBrowser(i, id); return; } catch (err) { if (id === run && err.blocked) setMuted(); }
    }
    if (id === run) await playSilent(i, id);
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
      speech.onstart = () => { clearTimeout(late); teacher?.setState("speaking"); teacher?.say(text, 0, { voice: true }); };
      speech.onboundary = (e) => { if (id === run) teacher?.say(text, e.charIndex, { voice: true }); };
      speech.onend = over(done);
      speech.onerror = (e) => over(() => (id === run ? fail(Object.assign(new Error("no sound"), { blocked: e.error === "not-allowed" })) : done()))();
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
      current = i;
      mark(i);
      await sayLine(i, id);
      if (id !== run) return;
      teacher?.setState("idle");
      await wait(450);
    }
    if (id === run) silenced = true;          // she tells it once by herself
    if (id === run) stop();
  }

  button.addEventListener("click", () => {
    if (performance.now() - unlockedAt < 500) return;          // this click turned the sound on
    if (playing) { silenced = true; stop(); } else { silenced = false; play(); }
  });
  map.addEventListener("click", (e) => { const b = e.target.closest("[data-line]"); if (b) play(Number(b.dataset.line)); });
  function start() { if (onScreen && !playing && !silenced && lines.length && !reducedMotion) play(current < lines.length ? current : 0); }
  window.addEventListener("pagehide", stop);

  let asked = 0;
  return {
    async show(nextRole, nextLanguage) {
      const request = ++asked;
      const goOn = playing;
      if (nextRole !== role) { silenced = false; current = 0; }
      stop();
      const answer = await api.get(`/api/public/intro/${nextRole}?language=${nextLanguage}`, { auth: false });
      if (request !== asked) return;
      [role, language, lines] = [nextRole, nextLanguage, answer.lines];
      map.lang = caption.lang = language;
      drawMap(map, answer.title, lines);
      mark(-1);
      caption.textContent = lines[0].text;
      showButton();
      if (goOn) play(Math.min(current, lines.length - 1)); else start();
    },
    loadTeacher,
    enter() { onScreen = true; start(); },
    leave() { onScreen = false; stop(); },
    /* The visitor is busy with something else, such as the password. */
    silence() { silenced = true; stop(); },
  };
}
