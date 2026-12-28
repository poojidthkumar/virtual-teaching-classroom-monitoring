/*
 * Answer of the AI teacher to a doubt: chat bubbles, and the answer taught like the lesson (M2-G07).
 *
 *   const chat = createAnswerChat({ box, bar, voice(): "male" | "female", aloud(), speed(),
 *                                   onStart(sentence, meaning, isLast), onSpeak(sentence, char, meaning, hasVoice), onQuiet(), onVoice(lips), onStep(step), onSimpler() });
 *   const wait = chat.ask("What is paging?");        question and thinking dots
 *   wait.answer({ id, question, sentences, meanings, language });  or  wait.fail("reason");  or  wait.remove();
 *   await chat.instruct("interrupted", "en");        a fixed instruction of the teacher; false when it was stopped
 *
 * box holds the bubbles, bar the buttons. Steps: "ask", "think", "teach", "tell" (an instruction), "done".
 * The voice comes from GET /api/doubt/{id}/speech/{n}, then from the browser. Without a voice the words go on in reading speed.
 */
import { api } from "/ui/core/js/api.js";
import { escapeHtml } from "/ui/core/js/layout.js";
import { createLips } from "/ui/student/student-lesson-view/lip-sync.js";

const LOCALE = { en: "en-IN", ta: "ta-IN", te: "te-IN" };
const SLOW_MS = 7000;
const CHARS_PER_SECOND = 14;        // the reading speed of the lesson player

export function createAnswerChat({ box, bar, voice, aloud, speed, onStart, onSpeak, onQuiet, onVoice, onStep, onSimpler }) {
  let run = 0;                    // number of the current reading; a new one or stop() ends the old one
  let sound = null;
  let paused = false;
  let last = null;                // { id, sentences, meanings, language, bubble }
  box.classList.add("ab-chat");
  box.setAttribute("role", "log");
  box.setAttribute("aria-label", "Your doubts and the answers");
  bar.classList.add("ab-bar");
  bar.innerHTML = `
    <button type="button" class="lx-btn lx-btn-secondary lx-btn-sm" data-ab="pause">⏸ Pause</button>
    <button type="button" class="lx-btn lx-btn-secondary lx-btn-sm" data-ab="stop">✋ Ask more</button>
    <button type="button" class="lx-btn lx-btn-secondary lx-btn-sm" data-ab="replay">🔁 Replay answer</button>
    <button type="button" class="lx-btn lx-btn-secondary lx-btn-sm" data-ab="simpler">🤔 Explain it simpler</button>`;
  const button = (name) => bar.querySelector(`[data-ab="${name}"]`);

  function setStep(step) {
    button("pause").hidden = button("stop").hidden = step !== "teach";
    button("replay").hidden = button("simpler").hidden = step !== "done" || !last;
    onStep(step);
    if (step === "done" && last) box.scrollTop = last.bubble.offsetTop - box.offsetTop;      // the box was hidden while the teacher spoke
  }
  function add(kind, html) {
    const item = document.createElement("div");
    item.className = `ab-row ab-${kind}`;
    item.innerHTML = html;
    box.append(item);
    box.scrollTop = box.scrollHeight;
    return item;
  }

  function stop() {
    run += 1;
    sound?.pause();
    sound = null;
    globalThis.speechSynthesis?.cancel();
    setPaused(false);
  }
  function setPaused(on) {
    paused = on;
    button("pause").textContent = on ? "▶ Play" : "⏸ Pause";
  }
  function togglePause() {
    setPaused(!paused);
    if (paused) { sound?.pause(); globalThis.speechSynthesis?.pause(); onQuiet(); }
    else { sound?.play().catch(() => {}); globalThis.speechSynthesis?.resume(); }
  }

  const speech = (doubt, n) => (doubt.sounds[n] ||= doubt.isInstruction ? Promise.reject(new Error("no voice")) : api.get(`/api/doubt/${doubt.id}/speech/${n}?voice=${doubt.gender}`, { quiet: true }).catch((err) => { delete doubt.sounds[n]; throw err; }));

  /* The three ways to say a sentence. Each ends at once when another reading starts. */
  function playServer({ audio, marks }, text, mine, tell) {
    return new Promise((done, failed) => {
      const bytes = Uint8Array.from(atob(audio), (c) => c.charCodeAt(0));
      const url = URL.createObjectURL(new Blob([bytes], { type: "audio/mpeg" }));
      const lips = createLips(bytes, marks);
      const player = new Audio(url);
      player.playbackRate = speed();
      sound = player;
      onVoice(() => (sound === player && !player.paused ? lips.at(player.currentTime * 1000, text) : null));
      const follow = setInterval(() => {
        if (mine !== run || player.paused) return;
        const now = player.currentTime * 1000;
        tell(marks.findLast(([start]) => start <= now)?.[1] ?? 0, true);
      }, 60);
      const end = (finish) => () => { clearInterval(follow); URL.revokeObjectURL(url); finish(); };
      player.addEventListener("ended", end(done));
      player.addEventListener("pause", () => { if (mine !== run) end(done)(); });
      player.addEventListener("error", end(() => failed(new Error("sound"))));
      if (!paused) player.play().catch((err) => { if (err.name !== "AbortError") end(() => failed(err))(); });
    });
  }
  function playBrowser(text, language, mine, tell) {
    return new Promise((done, failed) => {
      const synth = globalThis.speechSynthesis;
      const found = synth?.getVoices().find((v) => v.lang.replace("_", "-").startsWith(language));
      if (!found) { failed(new Error("no voice")); return; }
      const line = new SpeechSynthesisUtterance(text);
      line.voice = found;
      line.lang = LOCALE[language];
      line.rate = speed();
      line.onboundary = (e) => { if (mine === run) tell(e.charIndex, true); };
      line.onend = done;
      line.onerror = () => (mine === run ? failed(new Error("voice")) : done());
      tell(0, true);
      synth.speak(line);
    });
  }
  function playSilent(text, mine, tell) {
    return new Promise((done) => {
      let char = 0;
      let before = performance.now();
      const follow = setInterval(() => {
        const now = performance.now();
        if (!paused) char += ((now - before) / 1000) * CHARS_PER_SECOND * speed();
        before = now;
        if (mine !== run || char > text.length + CHARS_PER_SECOND / 2) { clearInterval(follow); done(); return; }
        if (!paused) tell(Math.min(text.length, Math.floor(char)), false);
      }, 60);
    });
  }

  /* Says every sentence. True at the end, undefined when something else started meanwhile. */
  async function read(doubt = last) {
    stop();
    const mine = run;
    if (!doubt.isInstruction && doubt.gender !== voice()) Object.assign(doubt, { gender: voice(), sounds: [] });
    const note = doubt.bubble?.querySelector(".ab-note");
    if (note) note.textContent = "";
    setStep(doubt.isInstruction ? "tell" : "teach");
    const ways = aloud() ? ["server", "browser", "silent"] : ["silent"];
    for (const [n, text] of doubt.sentences.entries()) {
      const meaning = doubt.meanings[n];
      const tell = (char, hasVoice) => onSpeak(text, char, meaning, hasVoice);
      onStart(text, meaning, n === doubt.sentences.length - 1, Boolean(doubt.isInstruction));
      for (;;) {
        try {
          if (ways[0] === "server") {
            const data = await speech(doubt, n);
            if (mine !== run) return;
            if (n + 1 < doubt.sentences.length) speech(doubt, n + 1).catch(() => {});     // the next sentence starts without a gap
            await playServer(data, text, mine, tell);
          } else if (ways[0] === "browser") await playBrowser(text, doubt.language, mine, tell);
          else await playSilent(text, mine, tell);
          break;
        } catch {
          if (mine !== run) return;
          ways.shift();
          if (ways[0] === "silent" && note) note.textContent = "The voice is not available now, so the answer was only shown.";
        }
      }
      if (mine !== run) return;
    }
    onQuiet();
    if (!doubt.isInstruction) {
      setStep("done");
      button("replay").focus({ preventScroll: true, focusVisible: false });
    }
    return true;
  }

  bar.addEventListener("click", (e) => {
    const action = e.target.closest("[data-ab]")?.dataset.ab;
    if (action === "pause") togglePause();
    if (action === "stop") { stop(); onQuiet(); setStep("done"); }
    if (action === "replay") read();
    if (action === "simpler") onSimpler();
  });

  return {
    stop,
    setStep,
    togglePause,
    get last() { return last; },
    clear() { stop(); last = null; box.innerHTML = ""; },
    async instruct(name, language) {
      stop();
      const mine = run;
      setStep("tell");
      let parts = [];
      try { parts = await api.get(`/api/doubt/say/${name}?language=${language}&voice=${voice()}`, { quiet: true }); } catch { /* the class goes on without it */ }
      if (mine !== run) return false;
      if (!parts.length) return true;
      return Boolean(await read({ isInstruction: true, language, sentences: parts.map((p) => p.text), meanings: parts.map((p) => p.meaning),
        sounds: parts.map((p) => (p.speech ? Promise.resolve(p.speech) : undefined)) }));
    },
    ask(question) {
      stop();
      const mine = run;
      const mineRow = add("me", `<p><b class="lx-sr-only">You: </b><span>${escapeHtml(question)}</span></p>`);
      const wait = add("ai", '<p class="ab-dots" aria-label="The AI teacher is thinking"><i></i><i></i><i></i></p>');
      setStep("think");
      const slow = setTimeout(() => { wait.querySelector(".ab-dots")?.insertAdjacentHTML("beforeend", '<span role="status">Please wait a little...</span>'); }, SLOW_MS);
      return {
        answer(doubt) {
          clearTimeout(slow);
          mineRow.querySelector("span").textContent = doubt.question;
          wait.innerHTML = `<div><b class="ab-name">AI teacher</b><p lang="${doubt.language}">${escapeHtml(doubt.sentences.join(" "))}</p><small class="ab-note" role="status"></small></div>`;
          last = { ...doubt, bubble: wait, sounds: [], gender: voice() };
          if (mine === run) read(); else setStep("done");     // not aloud when the student closed the video meanwhile
        },
        remove() { clearTimeout(slow); mineRow.remove(); wait.remove(); },
        fail(reason) {
          clearTimeout(slow);
          wait.classList.add("ab-failed");
          wait.innerHTML = `<p role="alert">${escapeHtml(reason)}</p>`;
          box.scrollTop = box.scrollHeight;
          if (mine === run) setStep(last ? "done" : "ask");
        },
      };
    },
  };
}
