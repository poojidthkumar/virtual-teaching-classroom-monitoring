/*
 * Lesson player (M2-K08): plays the lesson line by line.
 * No page code here, so the state is easy to test:
 *
 *   const player = createPlayer({ onChange, server });
 *   player.load(texts, { kinds }); player.play(); player.pause(); player.seek(4); player.setSpeed(1.5);
 *
 * onChange receives { index, char, playing, loading, ended, speed, language, gender, voice, voiceAvailable, source }.
 * source is what reads the line: "server", "browser", "none", or "" while that is not known yet.
 * Sound comes from the server voice (voice.js), else from the browser's own voice,
 * else a timer moves the transcript at reading speed.
 */
import { createLips } from "./lip-sync.js";

export const SPEEDS = [0.75, 1, 1.25, 1.5, 2];
export const LANGUAGES = { en: "English", ta: "தமிழ்", te: "తెలుగు" };
const CHARS_PER_SECOND = 14;     // average speaking speed at 1x
const VOICE_START_MS = 3000;     // no sound from a browser voice by then: try the next one
const AFTER_CANCEL_MS = 80;      // Chrome can lose speech that starts right after a cancel
const SERVER_WAIT_MS = 5000;     // no sound from the server by then: use the browser voice
const ONLY_SERVER_WAIT_MS = 25000;   // this browser has no voice for the language: wait longer, no line stays silent

const ABBREVIATIONS = /\b(e\.g|i\.e|etc|vs|Dr|Mr|Mrs|Ms|Prof|Fig|No)\.$/i;

/* Split a script into sentences. "Example 1." stays with the sentence after it. */
export function splitSentences(text) {
  const parts = String(text || "").replace(/\s+/g, " ").trim().match(/[^.!?]+(?:[.!?]+(?!\s|$)[^.!?]*)*[.!?]*["')\]]*\s*/g) || [];
  const out = [];
  for (const raw of parts) {
    const part = raw.trim();
    if (!part) continue;
    const previous = out[out.length - 1];
    if (previous && (/^Example \d+\.$/i.test(previous) || ABBREVIATIONS.test(previous))) out[out.length - 1] = `${previous} ${part}`;
    else out.push(part);
  }
  return out;
}

/* Sections of the lesson from its English lines: the explanation, one per "Example N.", and the closing. */
export function findSections(lines) {
  const sections = [{ title: "Explanation", start: 0 }];
  lines.forEach(({ kind, source }, i) => {
    const match = /^(Example \d+)\b/i.exec(source);
    // The sentence that leads to the first example belongs to it.
    if (match && i > 0) sections.push({ title: match[1], start: lines[i - 1].kind === "link" ? i - 1 : i });
    else if (kind === "check" && i > 0) sections.push({ title: "Summary", start: i });
  });
  return sections;
}

/* A teacher waits a moment after a question, and between two parts of the lesson. */
export function pauseAfter(text, kind) {
  if (/\?\S*$/.test(text)) return 0.95;
  if (kind === "greet" || kind === "link" || kind === "example") return 0.65;
  return 0.35;
}

/* Browser voices, used when the server voice is not available */
const NAMES = {
  male: /prabhat|ravi|valluvar|mohan|david|mark|guy|\bmale\b/i,
  female: /neerja|heera|pallavi|shruti|zira|jenny|aria|chitra|vani|geeta|\bfemale\b/i,
};
export function pickVoice(voices, language, gender) {
  const all = voices.filter((v) => v.lang.toLowerCase().startsWith(language));
  const indian = all.filter((v) => /in$/i.test(v.lang));
  const fits = (list) => list.find((v) => NAMES[gender].test(v.name || ""));
  const exact = fits(indian) || fits(all);
  const voice = exact || indian[0] || all.find((v) => v.default) || all[0] || null;
  // Only the other voice is there: move its pitch towards the chosen one.
  return voice && { voice, pitch: exact ? 1 : gender === "male" ? 0.75 : 1.3 };
}

export function createPlayer({ onChange, server = null, synth = globalThis.speechSynthesis, Sound = globalThis.Audio } = {}) {
  let lines = [];
  let kinds = [];
  let numbers = null;     // recap: number of each line in the whole lesson
  let run = 0;            // changes whenever the current line is stopped, so late events are ignored
  let timer = 0;
  let utterance = null;   // kept here: Chrome drops events of an utterance nobody holds
  let heldAt = 0;         // seconds into the line where the sound was paused
  const sound = Sound ? new Sound() : null;
  let lips = null;                         // of the server sound that plays now
  const failed = new Set();                // names of browser voices that did not start
  const state = { index: 0, char: 0, playing: false, loading: false, ended: false, speed: 1, language: "en", gender: "male", voice: true, voiceAvailable: false, source: "" };

  const emit = () => onChange?.({ ...state });
  const serverReady = () => Boolean(server?.available && sound);
  const nameOf = (voice) => `${voice.name}|${voice.lang}`;
  const browserVoice = () => (synth ? pickVoice(synth.getVoices().filter((v) => !failed.has(nameOf(v))), state.language, state.gender) : null);
  const checkVoice = () => { state.voiceAvailable = serverReady() || browserVoice() !== null; };
  // Browsers load the voice list late, so look again when it changes.
  synth?.addEventListener?.("voiceschanged", () => { checkVoice(); emit(); });

  function stopLine() {
    run += 1;
    clearInterval(timer);
    clearTimeout(timer);
    const hadUtterance = utterance !== null;
    utterance = null;
    state.loading = false;
    if (sound) { sound.onended = sound.onerror = null; sound.pause(); }
    if (synth && (hadUtterance || synth.speaking || synth.pending)) synth.cancel();
  }

  function next() {
    stopLine();
    heldAt = 0;
    if (state.index >= lines.length - 1) {
      state.char = lines.length ? lines[state.index].length : 0;
      state.playing = false;
      state.ended = true;
      emit();
      return;
    }
    state.index += 1;
    state.char = 0;
    startLine();
    emit();
  }
  function finishLine(id) {
    if (id !== run) return;
    clearInterval(timer);
    state.char = lines[state.index].length;
    emit();
    timer = setTimeout(() => { if (id === run) next(); }, (pauseAfter(lines[state.index], kinds[state.index]) * 1000) / state.speed);
  }

  function runTimer(id) {
    state.source = "none";
    const length = lines[state.index].length;
    let position = state.char;
    let last = performance.now();
    timer = setInterval(() => {
      if (id !== run) return;
      const now = performance.now();
      position += ((now - last) / 1000) * CHARS_PER_SECOND * state.speed;
      last = now;
      if (position >= length) { finishLine(id); return; }
      state.char = Math.floor(position);
      emit();
    }, 100);
  }

  async function runServer(id) {
    const { index, language, gender } = state;
    state.source = "";
    const alone = browserVoice() === null;
    const ask = () => server.get(numbers ? numbers[index] : index, language, gender);
    const line = alone ? ask().catch(() => { if (id === run && server.available) return ask(); throw new Error("no voice"); }) : ask();
    let item = null;
    // A line that is already here starts in the same moment, without a "loading" flash.
    const wait = setTimeout(() => { if (id === run) { state.loading = true; emit(); } }, 60);
    try {
      item = await Promise.race([line, new Promise((_, no) => { setTimeout(() => no(new Error("too slow")), alone ? ONLY_SERVER_WAIT_MS : SERVER_WAIT_MS); })]);
    } catch (err) {
      if (err.message === "too slow") server.tooSlow();      // do not wait again for every line
    }
    clearTimeout(wait);
    if (id !== run) return;
    state.loading = false;
    if (!item) { checkVoice(); runBrowser(id); emit(); return; }
    lips = item.lips ||= createLips(item.bytes, item.marks);
    sound.src = item.url;
    sound.playbackRate = state.speed;
    if (heldAt) sound.currentTime = heldAt;
    sound.onended = () => finishLine(id);
    sound.onerror = () => { if (id === run) { sound.onended = null; runBrowser(id); } };
    timer = setInterval(() => {
      if (id !== run) return;
      const now = sound.currentTime * 1000 + 40;
      const mark = item.marks.findLast(([start]) => start <= now);
      if (mark && mark[1] !== state.char) { state.char = mark[1]; emit(); }
    }, 40);
    try {
      await sound.play();
    } catch (err) {
      if (id === run && err.name !== "AbortError") { clearInterval(timer); runBrowser(id); }
      return;
    }
    if (id === run) {
      state.source = "server";
      emit();
      server.prepare({ index, count: lines.length, language, gender, numbers });
    }
  }

  function runBrowser(id) {
    const found = browserVoice();
    if (!found) { runTimer(id); return; }
    state.source = "browser";
    const text = lines[state.index];
    const speech = new SpeechSynthesisUtterance(text);
    utterance = speech;
    speech.voice = found.voice;
    speech.lang = found.voice.lang.replace("_", "-");
    speech.pitch = found.pitch;
    speech.rate = state.speed;
    let started = false;
    let begun = performance.now();
    const limit = (text.length / CHARS_PER_SECOND / state.speed) * 2500 + 5000;
    const tryNext = () => {            // another browser voice, or the timer when none is left
      failed.add(nameOf(found.voice));
      checkVoice();
      stopLine();
      runBrowser(run);
      emit();
    };
    speech.onstart = () => { started = true; };
    speech.onboundary = (e) => { if (id === run) { state.char = e.charIndex; emit(); } };
    speech.onend = () => finishLine(id);
    speech.onerror = (e) => { if (id === run && e.error !== "canceled" && e.error !== "interrupted") tryNext(); };
    // Watchdog: some computers list a voice that never starts, or stop without an "end" event.
    timer = setInterval(() => {
      if (id !== run) return;
      const waited = performance.now() - begun;
      if (!started && waited > VOICE_START_MS) tryNext();
      else if (started && waited > limit) finishLine(id);
    }, 500);
    state.char = 0;
    setTimeout(() => {
      if (id !== run) return;
      begun = performance.now();
      synth.resume?.();                // a paused speech queue stays silent
      synth.speak(speech);
    }, AFTER_CANCEL_MS);
  }

  function startLine() {
    const id = run;
    server?.retry();
    checkVoice();
    if (!state.voice || !state.voiceAvailable) runTimer(id);
    else if (serverReady()) runServer(id);
    else runBrowser(id);
  }
  /* Say the current line again from its start, after a change. */
  function restart() {
    stopLine();
    heldAt = 0;
    state.char = 0;
    checkVoice();
    if (state.playing) startLine();
    emit();
  }

  return {
    get state() { return { ...state }; },
    /* For the lips of the teacher: { char, level } of the sound that is heard now, or null. */
    voiceNow() { return lips && state.source === "server" && !sound.paused ? lips.at(sound.currentTime * 1000, lines[state.index]) : null; },
    /* A lesson in one language; index keeps the place when only the language changes. */
    load(list, { kinds: lineKinds = [], language = "en", index = 0, numbers: lineNumbers = null } = {}) {
      stopLine();
      lines = list;
      kinds = lineKinds;
      numbers = lineNumbers;
      heldAt = 0;
      Object.assign(state, { language, index: Math.min(index, Math.max(0, list.length - 1)), char: 0, playing: false, ended: false });
      checkVoice();
      if (list.length && serverReady()) server.prepare({ index: state.index, count: list.length, language, gender: state.gender, numbers });
      emit();
    },
    play() {
      if (state.playing || !lines.length) return;
      if (state.ended) { Object.assign(state, { index: 0, char: 0, ended: false }); heldAt = 0; }
      state.playing = true;
      startLine();
      emit();
    },
    pause() {
      if (!state.playing) return;
      heldAt = sound && sound.onended ? sound.currentTime : 0;      // go on from the same word
      state.playing = false;
      stopLine();
      emit();
    },
    toggle() { if (state.playing) this.pause(); else this.play(); },
    seek(index) { state.index = Math.max(0, Math.min(lines.length - 1, index)); state.ended = false; restart(); },
    setSpeed(speed) {
      state.speed = speed;
      if (sound && sound.onended) { sound.playbackRate = speed; emit(); } else restart();     // no break in the server voice
    },
    setGender(gender) { if (gender !== state.gender) { state.gender = gender; restart(); } },
    setVoice(on) { state.voice = on; restart(); },
    stop() { state.playing = false; stopLine(); },
  };
}
