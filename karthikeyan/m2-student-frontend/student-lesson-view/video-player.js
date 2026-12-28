/*
 * Pop-up video player for the lesson (M2-K05, M2-K08), used like a normal online video.
 * The same stage (3D teacher and slide) moves between three places:
 *   page  - the preview box on the Lesson View page
 *   popup - a large player over the page
 *   mini  - a small player in the corner that keeps playing while the student reads
 * Playback itself stays in player.js.
 */
const ICONS = {
  play: "M8 5v14l11-7z", pause: "M6 5h4v14H6zM14 5h4v14h-4z", replay: "M12 5V1L7 6l5 5V7a6 6 0 1 1-6 6H4a8 8 0 1 0 8-8z",
  prev: "M6 6h2v12H6zM9.5 12 18 18V6z", next: "M16 6h2v12h-2zM6 18l8.5-6L6 6z",
  sound: "M3 9v6h4l5 5V4L7 9zM16.5 12A4.5 4.5 0 0 0 14 8v8a4.5 4.5 0 0 0 2.5-4zM14 3.2v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6z",
  mute: "M3 9v6h4l5 5V4L7 9zM21 9.4 19.6 8 17 10.6 14.4 8 13 9.4l2.6 2.6L13 14.6l1.4 1.4 2.6-2.6 2.6 2.6 1.4-1.4-2.6-2.6z",
  captions: "M4 5h16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm2 5v4h4.5v-1.5h-3v-1h3V10zm7 0v4h4.5v-1.5h-3v-1h3V10z",
  mini: "M3 5h18v14H3zM5 7v10h14V7zM12 12h6v4h-6z", popup: "M3 5h18v14H3zM5 9v8h14V9z",
  full: "M5 5h6v2H7v4H5zM13 5h6v6h-2V7h-4zM5 13h2v4h4v2H5zM17 13h2v6h-6v-2h4z", exitFull: "M9 5h2v6H5V9h4zM13 5h2v4h4v2h-6zM5 13h6v6H9v-4H5zM13 13h6v2h-4v4h-2z",
  close: "M18.3 5.7 12 12l6.3 6.3-1.4 1.4L10.6 13.4 4.3 19.7 2.9 18.3 9.2 12 2.9 5.7 4.3 4.3l6.3 6.3 6.3-6.3z", hand: "M7 11V6a1.5 1.5 0 0 1 3 0V4a1.5 1.5 0 0 1 3 0v1.5a1.5 1.5 0 0 1 3 0V8a1.5 1.5 0 0 1 3 0v6a7 7 0 0 1-7 7c-3 0-4.5-1.5-5.7-3.7L3.5 13a1.5 1.5 0 0 1 2.5-1.5z",
};
const icon = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`;
const CHARS_PER_SECOND = 14;      // the same reading speed as player.js
const PAUSE_SECONDS = 0.35;
const HIDE_AFTER = 2800;

export function clock(seconds) {
  const whole = Math.max(0, Math.round(seconds));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

/* Start time of every sentence, and the length of the lesson, at normal speed. */
export function timeline(sentences) {
  const starts = [];
  let total = 0;
  for (const sentence of sentences) {
    starts.push(total);
    total += sentence.length / CHARS_PER_SECOND + PAUSE_SECONDS;
  }
  return { starts, total };
}

export function createVideoPlayer({ stage, player, speeds, languages, onSpeed, onLanguage, onCharacter, onNext, onPrev, onQuiz, onDoubt, onMode }) {
  const home = stage.parentElement;
  const marker = document.createElement("div");           // keeps the space on the page while the stage is away
  marker.className = "lv-away";
  marker.innerHTML = '<p>The lesson is playing in the video player.</p><button class="lx-btn lx-btn-secondary lx-btn-sm" type="button">Bring it back here</button>';

  const popup = document.createElement("dialog");
  popup.className = "lv-popup";
  popup.setAttribute("aria-label", "Lesson video");
  const mini = document.createElement("div");
  mini.className = "lv-mini";
  mini.setAttribute("role", "region");
  mini.setAttribute("aria-label", "Mini player");
  mini.hidden = true;
  document.body.append(popup, mini);

  const ui = document.createElement("div");
  ui.className = "lv-video";
  ui.innerHTML = `
    <div class="lv-start">
      <span class="lv-mark" aria-hidden="true"><img src="/ui/design/img/logo-badge.svg" width="100" height="100" alt=""></span>
      <div><button class="lv-big" data-do="open" type="button"></button>
        <button class="lv-again" data-do="begin" type="button" hidden>Begin again</button></div>
    </div>
    <span class="lv-flash" aria-hidden="true"></span>
    <p class="lv-caption" hidden></p>
    <p class="lv-notice" role="status" hidden></p>
    <div class="lv-top"><img src="/ui/design/img/learnx-mark.svg" width="34" height="34" alt="LearnX"><strong></strong>
      <span class="lv-timer" role="timer"></span>
      <button data-do="popup" type="button" aria-label="Large player" title="Large player (i)">${icon("popup")}</button>
      <button data-do="close" type="button" aria-label="Close the player" title="Close (Esc)">${icon("close")}</button></div>
    <div class="lv-end" hidden>
      <p>✓ Lesson finished</p>
      <div><button data-do="toggle" type="button">${icon("replay")} Replay</button>
        <button data-do="quiz" type="button">Check your understanding</button>
        <button data-do="next" type="button" class="lv-end-next">Next lesson ${icon("next")}</button></div>
    </div>
    <div class="lv-bottom">
      <div class="lv-track"><input type="range" min="0" step="0.1" value="0" aria-label="Time in the lesson"><div class="lv-chapters" aria-hidden="true"></div><output class="lv-tip" hidden></output></div>
      <div class="lv-buttons">
        <button data-do="prev" type="button" aria-label="Previous lesson" title="Previous lesson">${icon("prev")}</button>
        <button data-do="toggle" class="lv-toggle" type="button"></button>
        <button data-do="next" type="button" aria-label="Next lesson" title="Next lesson">${icon("next")}</button>
        <button data-do="voice" type="button"></button>
        <span class="lv-time"></span><span class="lv-chapter"></span>
        <button data-do="doubt" type="button" aria-label="Ask a Doubt" title="Raise your hand: Ask a Doubt (h)">${icon("hand")}<span>Ask a Doubt</span></button>
        <button data-do="captions" type="button" aria-label="Captions" aria-pressed="false" title="Captions (c)">${icon("captions")}</button>
        <button data-do="character" class="lv-who" type="button"></button>
        <select class="lv-pick-language" aria-label="Lesson language" title="Lesson language">${Object.entries(languages).map(([code, name]) => `<option value="${code}">${name}</option>`).join("")}</select>
        <select class="lv-pick-speed" aria-label="Playback speed" title="Playback speed">${speeds.map((s) => `<option value="${s}">${s}x</option>`).join("")}</select>
        <button data-do="mini" type="button" aria-label="Mini player" title="Mini player (i)">${icon("mini")}</button>
        <button data-do="full" type="button" aria-label="Full screen" title="Full screen (f)">${icon("full")}</button>
      </div>
    </div>`;
  stage.append(ui);
  const $ = (selector) => ui.querySelector(selector);
  const seek = $(".lv-track input");
  const caption = $(".lv-caption");

  let mode = "page";
  let lesson = { title: "", sentences: [], sections: [], starts: [], total: 0 };
  let state = player.state;
  let captions = false;
  let hideTimer = 0;
  let noticeTimer = 0;
  let shown = "";
  let timer = null;             // { text, low } of the student's own timer

  /* ---------- Places ---------- */
  function setMode(next) {
    if (next === mode) return;
    const before = mode;
    mode = next;
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    if (next === "page") { marker.replaceWith(stage); }
    else {
      if (before === "page") stage.replaceWith(marker);
      (next === "popup" ? popup : mini).append(stage);
    }
    mini.hidden = next !== "mini";
    if (next === "popup") popup.showModal(); else if (popup.open) popup.close();
    stage.classList.toggle("lv-in-popup", next === "popup");
    stage.classList.toggle("lv-in-mini", next === "mini");
    for (const video of stage.querySelectorAll("video")) if (video.srcObject) video.play().catch(() => {});
    if (next === "popup") $(".lv-toggle").focus({ focusVisible: false });
    onMode?.(next);
    draw(state);
    wake();
  }
  /* Closing stops the video, as on other video sites. The mini player keeps it running. */
  function close() { player.pause(); setMode("page"); }
  popup.addEventListener("cancel", (e) => { e.preventDefault(); close(); });
  popup.addEventListener("click", (e) => { if (e.target === popup) close(); });       // the dark area around the video
  marker.querySelector("button").addEventListener("click", () => setMode("page"));

  function toggleFull() {
    if (document.fullscreenElement) document.exitFullscreen();
    else stage.requestFullscreen().catch(() => {});
  }
  document.addEventListener("fullscreenchange", () => {
    const on = document.fullscreenElement === stage;
    stage.classList.toggle("lv-full", on);
    $('[data-do="full"]').innerHTML = icon(on ? "exitFull" : "full");
  });

  /* ---------- Controls hide while playing ---------- */
  function wake() {
    stage.classList.remove("lv-quiet");
    clearTimeout(hideTimer);
    if (mode !== "page" && state.playing) hideTimer = setTimeout(() => {
      if (!ui.querySelector(".lv-bottom :focus-visible")) stage.classList.add("lv-quiet");
    }, HIDE_AFTER);
  }
  for (const type of ["pointermove", "pointerdown", "focusin", "keydown"]) stage.addEventListener(type, wake);

  function flash(name) {
    const mark = $(".lv-flash");
    mark.innerHTML = icon(name);
    mark.classList.remove("lv-go");
    void mark.offsetWidth;                // restart the animation
    mark.classList.add("lv-go");
  }
  function toggle() {
    if (!state.ended) flash(state.playing ? "pause" : "play");
    player.toggle();
  }

  /* ---------- Actions ---------- */
  function setCaptions(on) {
    captions = on;
    $('[data-do="captions"]').setAttribute("aria-pressed", String(on));
    draw(state);
  }
  const actions = {
    open: () => { setMode("popup"); player.play(); },
    begin: () => { player.seek(0); actions.open(); },
    toggle, close,
    popup: () => setMode("popup"),
    mini: () => setMode("mini"),
    full: toggleFull,
    prev: onPrev, next: onNext,
    voice: () => player.setVoice(!player.state.voice),
    captions: () => setCaptions(!captions),
    character: onCharacter,
    quiz: () => { setMode("page"); onQuiz(); },
    doubt: () => onDoubt(state.playing),
  };
  ui.addEventListener("click", (e) => {
    const button = e.target.closest("[data-do]");
    if (button) actions[button.dataset.do]();
    else if (e.target === ui) { if (mode === "page") actions.open(); else if (!state.ended) toggle(); }
  });
  ui.addEventListener("dblclick", (e) => { if (e.target === ui && mode === "popup") toggleFull(); });
  $(".lv-pick-speed").addEventListener("change", (e) => onSpeed(Number(e.target.value)));
  $(".lv-pick-language").addEventListener("change", (e) => onLanguage(e.target.value));

  const sentenceAt = (time) => Math.max(0, lesson.starts.findLastIndex((start) => start <= time + 0.05));
  seek.addEventListener("input", () => player.seek(sentenceAt(Number(seek.value))));
  const tip = $(".lv-tip");
  $(".lv-track").addEventListener("pointermove", (e) => {
    const box = seek.getBoundingClientRect();
    const part = Math.min(1, Math.max(0, (e.clientX - box.left) / box.width));
    const time = part * lesson.total;
    const section = lesson.sections.findLast((s) => s.start <= sentenceAt(time));
    tip.textContent = `${section ? `${section.title} · ` : ""}${clock(time)}`;
    tip.style.left = `${Math.min(92, Math.max(8, part * 100))}%`;
    tip.hidden = false;
  });
  $(".lv-track").addEventListener("pointerleave", () => { tip.hidden = true; });

  /* Keys of common video sites. Returns true when the key was used. */
  function key(e) {
    if (mode === "page" || e.ctrlKey || e.metaKey || e.altKey) return false;
    const onControl = e.target.closest("button, a, input, select, textarea");
    const name = e.key.toLowerCase();
    if (name === " " && onControl) return false;
    if (mode === "mini" && onControl && !stage.contains(onControl)) return false;
    if (name === "arrowleft" || name === "arrowright") {
      if (mode !== "popup" || e.target.closest("select")) return false;
      player.seek(state.index + (name === "arrowleft" ? -1 : 1));
    } else if (name === " " || name === "k") toggle();
    else if (mode === "popup" && name === "f") toggleFull();
    else if (mode === "popup" && name === "c") setCaptions(!captions);
    else if (name === "m") actions.voice();
    else if (mode === "popup" && name === "h") actions.doubt();
    else if (name === "i") setMode(mode === "mini" ? "popup" : "mini");
    else return false;
    e.preventDefault();
    wake();
    return true;
  }

  /* ---------- Player state to screen ---------- */
  function draw(next) {
    const stopped = state.playing && !next.playing;
    state = next;
    const sentence = lesson.sentences[state.index] || "";
    const time = Math.min(lesson.total, (lesson.starts[state.index] || 0) + state.char / CHARS_PER_SECOND);
    const now = state.ended ? lesson.total : time;
    if (document.activeElement !== seek || state.playing) seek.value = String(now);
    seek.style.setProperty("--lv-pos", `${lesson.total ? (now / lesson.total) * 100 : 0}%`);
    const section = lesson.sections.findLast((s) => s.start <= state.index);
    // Text that changes rarely is written only when needed.
    const signature = [mode, state.playing, state.loading, state.ended, state.voice, state.voiceAvailable, state.speed, section?.title, clock(now), captions, timer?.text].join("|");
    if (signature !== shown) {
      shown = signature;
      const spoken = state.voice && state.voiceAvailable;
      const label = state.playing ? "Pause" : state.ended ? "Replay" : "Play";
      const button = $(".lv-toggle");
      if (button.getAttribute("aria-label") !== label) {
        button.innerHTML = icon(label.toLowerCase());
        button.setAttribute("aria-label", label);
        button.title = `${label} (Space)`;
      }
      const voice = $('[data-do="voice"]');
      voice.innerHTML = icon(spoken ? "sound" : "mute");
      voice.disabled = !state.voiceAvailable;
      voice.setAttribute("aria-label", spoken ? "Turn the voice off" : "Turn the voice on");
      voice.title = state.voiceAvailable ? "Voice (m)" : "No voice is available";
      stage.classList.toggle("lv-waiting", state.loading);
      const percent = lesson.total ? Math.round((now / lesson.total) * 100) : 0;
      $(".lv-time").textContent = `${clock(now)} / ${clock(lesson.total)} · ${percent}%`;
      $(".lv-timer").textContent = timer ? `⏱ ${timer.text}` : `⏱ ${clock((lesson.total - now) / state.speed)} left`;
      $(".lv-timer").classList.toggle("lv-low", Boolean(timer?.low));
      const started = now > 0 && !state.ended;
      $(".lv-big").textContent = state.ended ? "Watch again" : started ? `Continue from ${clock(now)}` : "Begin lesson";
      $(".lv-again").hidden = !started;
      $(".lv-chapter").textContent = section ? section.title : "";
      $(".lv-pick-speed").value = String(state.speed);
      $(".lv-end").hidden = !(state.ended && mode === "popup");
      seek.setAttribute("aria-valuetext", `${clock(now)} of ${clock(lesson.total)}`);
      caption.hidden = !captions || mode === "page" || state.ended || !sentence;
    }
    if (!caption.hidden && caption.textContent !== sentence) caption.textContent = sentence;
    if (stopped || !state.playing) { clearTimeout(hideTimer); stage.classList.remove("lv-quiet"); }
    else if (!hideTimer || stage.dataset.playing !== "1") wake();
    stage.dataset.playing = state.playing ? "1" : "";
  }

  return {
    get mode() { return mode; },
    open: actions.open,
    setCaptions,
    showCharacter(kind) {
      const button = $(".lv-who");
      button.innerHTML = `<img src="img/face-${kind}.webp" alt="">`;
      button.title = { hologram: "Change to the male teacher", male: "Change to the female teacher", female: "Change to the photo teacher", photo: "Change to the 3D hologram teacher" }[kind];
      button.setAttribute("aria-label", button.title);
    },
    showTimer(next) { timer = next; draw(state); },
    showLanguage(code) { $(".lv-pick-language").value = code; },
    /* A short message over the video: "" hides it, seconds = 0 keeps it. */
    notice(text, seconds = 0) {
      const box = $(".lv-notice");
      clearTimeout(noticeTimer);
      box.textContent = text;
      box.hidden = !text;
      if (text && seconds) noticeTimer = setTimeout(() => { box.hidden = true; }, seconds * 1000);
    },
    setMode, key, draw,
    load({ title, sentences, sections, language, hasPrev, hasNext, hasQuiz }) {
      caption.lang = language;
      $(".lv-pick-language").value = language;
      lesson = { title, sentences, sections, ...timeline(sentences) };
      shown = "";
      $(".lv-top strong").textContent = title;
      seek.max = String(lesson.total);
      $(".lv-chapters").innerHTML = sections.slice(1).map((s) => `<i style="left:${(lesson.starts[s.start] / lesson.total) * 100}%"></i>`).join("");
      for (const b of ui.querySelectorAll('[data-do="next"]')) b.disabled = !hasNext;
      $('[data-do="prev"]').disabled = !hasPrev;
      $('[data-do="quiz"]').hidden = !hasQuiz;
    },
  };
}
