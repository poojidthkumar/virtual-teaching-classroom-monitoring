/*
 * Teacher voice from the LearnX server: the same male and female voices in every
 * browser, with the time of each word. Lines are fetched before they are needed,
 * so the next line, or the same line in another language, starts at once.
 */
import { api } from "/ui/core/js/api.js";

const KEEP = 60;            // lines kept in memory
const AT_ONCE = 3;          // requests at the same time
const RETRY_MS = 30000;     // after a failure, ask the service again at the next Play

export function createServerVoice() {
  const store = new Map();  // key -> { promise, url, marks }
  const waiting = [];
  let lessonId = 0;
  const languages = new Set(["en"]);      // languages whose text the server already has
  let running = 0;
  let available = true;
  let switchedOff = false;
  let reason = "";          // why the voice is not available, shown to the student
  let failedAt = 0;

  function fail(text) {
    available = false;
    reason = text;
    failedAt = performance.now();
  }

  const keyOf = (index, language, gender) => `${lessonId}:${language}:${gender}:${index}`;

  function next() {
    while (running < AT_ONCE && waiting.length) {
      running += 1;
      waiting.shift()().finally(() => { running -= 1; next(); });
    }
  }
  function load(index, language, gender, urgent) {
    const key = keyOf(index, language, gender);
    const known = store.get(key);
    if (known) { store.delete(key); store.set(key, known); return known.promise; }       // newest last
    const item = {};
    const path = `/api/student/lessons/${lessonId}/speech/${index}?language=${language}&voice=${gender}`;
    item.promise = new Promise((resolve, reject) => {
      const start = () => api.get(path).then(({ audio, marks }) => {
        const bytes = Uint8Array.from(atob(audio), (c) => c.charCodeAt(0));
        item.url = URL.createObjectURL(new Blob([bytes], { type: "audio/mpeg" }));
        item.marks = marks;
        available = true;       // a late answer brings the voice back for the next line
        resolve(item);
      }).catch((err) => {
        store.delete(key);
        // One missing line (404) says nothing about the service; every other failure does.
        if (err.status !== 404) {
          switchedOff = /switched off|not installed/.test(err.message);
          fail(err.message);
        }
        reject(err);
      });
      if (urgent) start(); else { waiting.push(start); next(); }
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
    tooSlow() { if (available) fail("The voice service is slow"); },
    retry() { if (!available && !switchedOff && performance.now() - failedAt > RETRY_MS) available = true; },
    setLesson(id) { lessonId = id; available = !switchedOff; waiting.length = 0; languages.clear(); languages.add("en"); },
    addLanguage(code) { languages.add(code); },
    get: (index, language, gender) => load(index, language, gender, true),
    /* Fetch quietly: the coming lines, and this line in the other languages and the other voice. */
    prepare({ index, count, language, gender }) {
      if (!available) return;
      for (let i = index; i < Math.min(count, index + 3); i++) load(i, language, gender, false);
      for (const other of languages) if (other !== language) load(index, other, gender, false);
      load(index, language, gender === "male" ? "female" : "male", false);
    },
  };
}
