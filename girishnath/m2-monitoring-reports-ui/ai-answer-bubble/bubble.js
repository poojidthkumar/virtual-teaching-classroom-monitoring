/*
 * Chat of a doubt: question of the student, answer of the AI teacher, Replay and Resume (M2-G07).
 *
 *   const chat = createAnswerChat(box, { voice(): "male" | "female", onSpeak(sentence, char), onQuiet(), onResume() });
 *   const wait = chat.ask("What is paging?");      question and typing dots
 *   wait.answer({ id, sentences });  or  wait.fail("reason");
 *
 * The voice comes from GET /api/doubt/{id}/speech/{n}. Without it the voice of the browser reads the answer.
 */
import { api } from "/ui/core/js/api.js";
import { escapeHtml } from "/ui/core/js/layout.js";

const LOCALE = { en: "en-IN", ta: "ta-IN", te: "te-IN" };

export function createAnswerChat(box, { voice, onSpeak, onQuiet, onResume }) {
  let run = 0;                    // number of the current reading; a new one or stop() ends the old one
  let sound = null;
  let last = null;                // { id, sentences, language, bubble }
  box.classList.add("ab-chat");
  box.setAttribute("role", "log");
  box.setAttribute("aria-label", "Your doubts and the answers");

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
    show(-1);
  }
  /* Marks the sentence that is spoken, and what the Replay button does now. */
  function show(index) {
    if (!last) return;
    last.bubble.querySelectorAll("[data-n]").forEach((s, i) => s.classList.toggle("is-spoken", i === index));
    last.bubble.querySelector('[data-ab="replay"]').textContent = index < 0 ? "🔁 Replay answer" : "⏹ Stop voice";
    last.speaking = index >= 0;
  }

  const speech = (doubt, n) => (doubt.sounds[n] ||= api.get(`/api/doubt/${doubt.id}/speech/${n}?voice=${doubt.gender}`).catch((err) => { delete doubt.sounds[n]; throw err; }));

  function playServer({ audio, marks }, text, mine) {
    return new Promise((done, failed) => {
      const url = URL.createObjectURL(new Blob([Uint8Array.from(atob(audio), (c) => c.charCodeAt(0))], { type: "audio/mpeg" }));
      const player = new Audio(url);
      sound = player;
      const follow = setInterval(() => {
        if (mine !== run) return;
        const now = player.currentTime * 1000;
        onSpeak(text, marks.findLast(([start]) => start <= now)?.[1] ?? 0);
      }, 60);
      const end = (finish) => () => { clearInterval(follow); URL.revokeObjectURL(url); finish(); };
      player.addEventListener("ended", end(done));
      player.addEventListener("pause", () => { if (mine !== run) end(done)(); });
      player.addEventListener("error", end(() => failed(new Error("sound"))));
      player.play().catch(end(() => failed(new Error("sound"))));
    });
  }
  function playBrowser(text, language, mine) {
    return new Promise((done, failed) => {
      const synth = globalThis.speechSynthesis;
      const found = synth?.getVoices().find((v) => v.lang.replace("_", "-").startsWith(language));
      if (!found) { failed(new Error("no voice")); return; }
      const line = new SpeechSynthesisUtterance(text);
      line.voice = found;
      line.lang = LOCALE[language];
      line.onboundary = (e) => { if (mine === run) onSpeak(text, e.charIndex); };
      line.onend = done;
      line.onerror = () => (mine === run ? failed(new Error("voice")) : done());
      onSpeak(text, 0);
      synth.speak(line);
    });
  }

  async function read() {
    stop();
    const doubt = last;
    const mine = run;
    if (doubt.gender !== voice()) Object.assign(doubt, { gender: voice(), sounds: [] });
    const note = doubt.bubble.querySelector(".ab-note");
    note.textContent = "";
    let server = true;
    for (const [n, text] of doubt.sentences.entries()) {
      show(n);
      try {
        if (server) {
          const data = await speech(doubt, n);
          if (mine !== run) return;
          if (n + 1 < doubt.sentences.length) speech(doubt, n + 1).catch(() => {});     // the next sentence starts without a gap
          await playServer(data, text, mine);
        } else await playBrowser(text, doubt.language, mine);
      } catch {
        if (mine !== run) return;
        try {
          if (!server) throw new Error("no voice");
          server = false;
          await playBrowser(text, doubt.language, mine);
        } catch {
          note.textContent = "The voice is not available now. Please read the answer.";
          break;
        }
      }
      if (mine !== run) return;
    }
    show(-1);
    onQuiet();
  }

  box.addEventListener("click", (e) => {
    const action = e.target.closest("[data-ab]")?.dataset.ab;
    if (action === "resume") { stop(); onResume(); }
    if (action === "replay") { if (last.speaking) { stop(); onQuiet(); } else read(); }
  });

  return {
    stop,
    clear() { stop(); last = null; box.innerHTML = ""; },
    ask(question) {
      stop();
      last?.bubble.querySelector(".ab-actions").remove();       // only the newest answer has buttons
      last = null;
      add("me", `<p><b class="lx-sr-only">You: </b>${escapeHtml(question)}</p>`);
      const wait = add("ai", '<p class="ab-dots" aria-label="The AI teacher is thinking"><i></i><i></i><i></i></p>');
      return {
        answer({ id, sentences, language }, { aloud = true } = {}) {
          wait.innerHTML = `<div><b class="ab-name">AI teacher</b><p lang="${language}">${sentences.map((s, n) => `<span data-n="${n}">${escapeHtml(s)}</span>`).join(" ")}</p>
            <div class="ab-actions"><button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" data-ab="replay">🔁 Replay answer</button>
              <button class="lx-btn lx-btn-primary lx-btn-sm" type="button" data-ab="resume">▶ Resume lesson</button></div>
            <small class="ab-note" role="status"></small></div>`;
          last = { id, sentences, language, bubble: wait, sounds: [], gender: voice(), speaking: false };
          box.scrollTop = box.scrollHeight;
          if (aloud) read();
        },
        fail(reason) {
          wait.classList.add("ab-failed");
          wait.innerHTML = `<p role="alert">${escapeHtml(reason)}</p>`;
          box.scrollTop = box.scrollHeight;
        },
      };
    },
  };
}
