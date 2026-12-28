/*
 * Teacher voice from the LearnX server: the same male and female voices in every
 * browser, with the time of each word. Lines are fetched before they are needed,
 * so the next line, or the same line in another language, starts at once.
 */
import { api } from "/ui/core/js/api.js";

const KEEP = 60;            // lines kept in memory
const AT_ONCE = 3;          // requests at the same time
const AHEAD = 6;            // lines fetched before they are needed
const RETRY_MS = 30000;     // after giving up, ask the service again at a new line

export function createServerVoice() {
  const store = new Map();  // key -> { promise, url, marks, bytes }
  const waiting = [];
  let lessonId = 0;
  const languages = new Set(["en"]);      // languages whose text the server already has
  let running = 0;
  let available = true;
  let switchedOff = false;
  let reason = "";          // why the voice is not available, shown to the student
  let failedAt = 0;
  let failures = 0;

  /* One failed line is normal on a slow network; the next line asks the server again. */
  function fail(text, giveUp) {
    failures += 1;
    available = !(giveUp || switchedOff || failures >= 3);
    reason = text;
    failedAt = performance.now();
  }

  const keyOf = (index, language, gender) => `${lessonId}:${language}:${gender}:${index}`;

  function next() {
    while (running < AT_ONCE && waiting.length) {
      const item = waiting.shift();
      if (item.started) continue;
      running += 1;
      item.start().finally(() => { running -= 1; next(); });
    }
  }
  function load(index, language, gender, urgent) {
    const key = keyOf(index, language, gender);
    const known = store.get(key);
    if (known) {
      store.delete(key);
      store.set(key, known);                       // newest last
      known.wanted ||= urgent;
      if (urgent && !known.started) known.start();
      return known.promise;
    }
    const item = { key, started: false, wanted: urgent };
    const path = `/api/student/lessons/${lessonId}/speech/${index}?language=${language}&voice=${gender}`;
    item.promise = new Promise((resolve, reject) => {
      item.start = () => { item.started = true; return api.get(path, { quiet: true }).then(({ audio, marks }) => {
        const bytes = Uint8Array.from(atob(audio), (c) => c.charCodeAt(0));
        item.url = URL.createObjectURL(new Blob([bytes], { type: "audio/mpeg" }));
        item.marks = marks;
        item.bytes = bytes;             // for the lips (lip-sync.js)
        failures = 0;
        available = true;       // a late answer brings the voice back for the next line
        resolve(item);
      }).catch((err) => {
        store.delete(key);
        // A line fetched early is simply asked for again when it is needed, and one missing
        // line (404) says nothing about the service.
        switchedOff = /switched off|not installed/.test(err.message);
        if (switchedOff || (item.wanted && err.status !== 404)) fail(err.message);
        reject(err);
      }); };
      if (urgent) item.start(); else { waiting.push(item); next(); }
    });
    item.promise.catch(() => {});
    store.set(key, item);
    for (const [old, value] of store) {
      if (store.size <= KEEP) break;
      if (value.url) URL.revokeObjectURL(value.url);
      store.delete(old);
    }
    return item.promise;
  }

  return {
    get available() { return available; },
    get reason() { return reason; },
    tooSlow() { if (available) fail("The voice service is slow", true); },
    retry() { if (!available && !switchedOff && performance.now() - failedAt > RETRY_MS) available = true; },
    setLesson(id) { lessonId = id; available = !switchedOff; waiting.length = 0; languages.clear(); languages.add("en"); },
    addLanguage(code) { languages.add(code); },
    get: (index, language, gender) => load(index, language, gender, true),
    /* Fetch quietly: the coming lines, and this line in the other languages and the other voice. */
    prepare({ index, count, language, gender, numbers = null }) {
      const line = (i) => (numbers ? numbers[i] : i);       // a recap plays only some lines of the lesson
      if (!available) return;
      // Lines planned earlier but not started yet are no longer the most important ones.
      for (const item of waiting.splice(0)) if (!item.started) store.delete(item.key);
      for (let i = index; i < Math.min(count, index + AHEAD); i++) load(line(i), language, gender, false);
      for (const other of languages) if (other !== language) load(line(index), other, gender, false);
      load(line(index), language, gender === "male" ? "female" : "male", false);
    },
  };
}
