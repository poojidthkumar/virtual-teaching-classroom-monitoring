/*
 * Lesson player (M2-K08): plays the lesson script sentence by sentence.
 * No page code here, so the state is easy to test:
 *
 *   const player = createPlayer({ onChange });
 *   player.load(sentences); player.play(); player.pause(); player.seek(4); player.setSpeed(1.5);
 *
 * onChange receives { index, char, playing, ended, speed, language, voice, voiceAvailable }.
 * The browser's own speech voice reads the script when there is one; otherwise a
 * timer moves the transcript at reading speed. The final voice comes in Module 3/5.
 */
export const SPEEDS = [0.75, 1, 1.25, 1.5, 2];
const CHARS_PER_SECOND = 14;     // average speaking speed at 1x
const PAUSE_SECONDS = 0.35;      // between sentences
const VOICE_START_MS = 3000;     // no sound by then: use the timer

const ABBREVIATIONS = /\b(e\.g|i\.e|etc|vs|Dr|Mr|Mrs|Ms|Prof|Fig|No)\.$/i;

/* Split a script into sentences. "Example 1." stays with the sentence after it. */
export function splitSentences(text) {
  const parts = String(text || "").replace(/\s+/g, " ").trim().match(/[^.!?]+(?:[.!?]+(?!\s|$)[^.!?]*)*[.!?]*["')\]]*\s*/g) || [];
  const out = [];
  for (const raw of parts) {
    const part = raw.trim();
    if (!part) continue;
    const previous = out[out.length - 1];
    if (previous && (/^Example \d+\.$/i.test(previous) || ABBREVIATIONS.test(previous))) {
      out[out.length - 1] = `${previous} ${part}`;
    } else {
      out.push(part);
    }
  }
  return out;
}

/* Sections of the script: the explanation, then one section per "Example N." */
export function findSections(sentences) {
  const sections = [{ title: "Explanation", start: 0 }];
  sentences.forEach((sentence, i) => {
    const match = /^(Example \d+)\b/i.exec(sentence);
    if (match && i > 0) sections.push({ title: match[1], start: i });
  });
  return sections;
}

export const LANGUAGES = { en: "English", ta: "தமிழ்", te: "తెలుగు" };
/* Male voices of Microsoft Edge and Windows that suit the teacher character. */
const PREFERRED = { en: /Prabhat|Ravi/i, ta: /Valluvar/i, te: /Mohan/i };

function pickVoice(synth, language) {
  const voices = synth.getVoices().filter((v) => v.lang.toLowerCase().startsWith(language));
  const indian = voices.filter((v) => /in$/i.test(v.lang));
  return voices.find((v) => PREFERRED[language].test(v.name || "")) || indian[0] || voices.find((v) => v.default) || voices[0] || null;
}

export function createPlayer({ onChange, synth = window.speechSynthesis } = {}) {
  let sentences = [];
  let run = 0;            // changes whenever the current sentence is stopped, so late events are ignored
  let timer = 0;
  let utterance = null;   // kept here: Chrome drops events of an utterance nobody holds
  const state = { index: 0, char: 0, playing: false, ended: false, speed: 1, language: "en", voice: true, voiceAvailable: false };

  const emit = () => onChange?.({ ...state });

  /* Browsers load the voice list late, so look again when it changes. */
  const voiceFailed = new Set();          // languages whose voice did not start on this computer
  function checkVoices() {
    state.voiceAvailable = !voiceFailed.has(state.language) && Boolean(synth) && pickVoice(synth, state.language) !== null;
    emit();
  }
  synth?.addEventListener?.("voiceschanged", checkVoices);

  function stopSentence() {
    run += 1;
    clearInterval(timer);
    utterance = null;
    if (synth) synth.cancel();
  }

  function next() {
    stopSentence();
    if (state.index >= sentences.length - 1) {
      state.char = sentences.length ? sentences[state.index].length : 0;
      state.playing = false;
      state.ended = true;
      emit();
      return;
    }
    state.index += 1;
    state.char = 0;
    emit();
    startSentence();
  }

  function runTimer(id) {
    const length = sentences[state.index].length;
    let position = state.char;
    let last = performance.now();
    clearInterval(timer);
    timer = setInterval(() => {
      if (id !== run) return;
      const now = performance.now();
      position += ((now - last) / 1000) * CHARS_PER_SECOND * state.speed;
      last = now;
      if (position >= length + PAUSE_SECONDS * CHARS_PER_SECOND) { next(); return; }
      state.char = Math.min(length, Math.floor(position));
      emit();
    }, 100);
  }

  function runVoice(id) {
    const text = sentences[state.index];
    const speech = new SpeechSynthesisUtterance(text);
    utterance = speech;
    const voice = pickVoice(synth, state.language);
    if (voice) speech.voice = voice;
    speech.lang = voice ? voice.lang.replace("_", "-") : `${state.language}-IN`;
    speech.rate = state.speed;
    let started = false;
    const begun = performance.now();
    const limit = (text.length / CHARS_PER_SECOND / state.speed) * 2500 + 5000;

    const useTimer = () => {
      voiceFailed.add(state.language);
      state.voiceAvailable = false;
      synth.cancel();
      run += 1;
      emit();
      runTimer(run);
    };
    speech.onstart = () => { started = true; };
    speech.onboundary = (e) => { if (id === run) { state.char = e.charIndex; emit(); } };
    speech.onend = () => { if (id === run) next(); };
    speech.onerror = (e) => { if (id === run && e.error !== "canceled" && e.error !== "interrupted") useTimer(); };
    // Watchdog: some computers list a voice that never starts, or stop without an "end" event.
    timer = setInterval(() => {
      if (id !== run) return;
      const waited = performance.now() - begun;
      if (!started && waited > VOICE_START_MS) useTimer();
      else if (started && waited > limit) next();
    }, 500);
    state.char = 0;      // the voice always starts at the beginning of the sentence
    synth.speak(speech);
  }

  function startSentence() {
    const id = run;
    if (state.voice && state.voiceAvailable) runVoice(id);
    else runTimer(id);
  }

  /* Apply a change while playing by starting the current sentence again. */
  function restartIfPlaying() {
    stopSentence();
    if (state.playing) startSentence();
    emit();
  }

  return {
    get state() { return { ...state }; },
    /* A lesson in one language; index keeps the place when only the language changes. */
    load(list, { language = "en", index = 0 } = {}) {
      stopSentence();
      sentences = list;
      state.language = language;
      checkVoices();
      Object.assign(state, { index: Math.min(index, Math.max(0, list.length - 1)), char: 0, playing: false, ended: false });
      emit();
    },
    play() {
      if (state.playing || !sentences.length) return;
      if (state.ended) Object.assign(state, { index: 0, char: 0, ended: false });
      state.playing = true;
      startSentence();
      emit();
    },
    pause() {
      if (!state.playing) return;
      state.playing = false;
      stopSentence();
      emit();
    },
    toggle() { if (state.playing) this.pause(); else this.play(); },
    seek(index) {
      state.index = Math.max(0, Math.min(sentences.length - 1, index));
      state.char = 0;
      state.ended = false;
      restartIfPlaying();
    },
    setSpeed(speed) { state.speed = speed; restartIfPlaying(); },
    setVoice(on) { state.voice = on; restartIfPlaying(); },
    stop() { state.playing = false; stopSentence(); },
  };
}
