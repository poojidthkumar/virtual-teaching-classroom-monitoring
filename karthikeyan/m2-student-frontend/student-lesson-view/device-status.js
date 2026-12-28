/*
 * Mic and Cam status badges (M2-K07). A badge says "On" only while the browser
 * is really receiving that device. Nothing is recorded or sent anywhere from here.
 * auto(true) turns a device on with the video and auto(false) off after it.
 */
const NAMES = { audio: ["🎤", "Mic"], video: ["📷", "Cam"] };
const REASONS = {
  NotAllowedError: "is blocked. Allow it in the browser's address bar, then try again.",
  NotFoundError: "was not found on this computer.",
  NotReadableError: "is being used by another application.",
};
const OFF_AFTER_MS = 3000;          // a short pause, as when the language changes, does not switch the device

export function setupDeviceBadge(button, kind, { onError, onChange } = {}) {
  const [icon, name] = NAMES[kind];
  let stream = null;
  let starting = null;
  let wanted = false;               // by the video
  let refused = false;              // blocked, missing, or turned off by the student: not started again by itself
  let timer = 0;

  function show() {
    const on = Boolean(stream);
    button.innerHTML = `<span aria-hidden="true">${icon}</span> ${name} ${on ? "On" : "Off"}`;
    button.setAttribute("aria-pressed", String(on));
    button.classList.toggle("lx-badge-success", on);
    button.classList.toggle("lx-badge-muted", !on);
    onChange?.(stream);
  }
  function off() {
    if (!stream) return;
    for (const track of stream.getTracks()) track.stop();
    stream = null;
    show();
  }
  function on() {
    if (stream || starting) return starting;
    button.disabled = true;
    starting = (async () => {
      try {
        if (!navigator.mediaDevices) throw new DOMException("", "NotFoundError");
        stream = await navigator.mediaDevices.getUserMedia({ [kind]: true });
        stream.getTracks()[0].addEventListener("ended", off);     // unplugged
        refused = false;
        onError?.("");
      } catch (err) {
        refused = true;
        onError?.(`The ${kind === "audio" ? "microphone" : "camera"} ${REASONS[err.name] || "could not be started."}`);
      }
      starting = null;
      button.disabled = false;
      show();
    })();
    return starting;
  }
  button.addEventListener("click", () => {
    if (stream) { refused = true; off(); } else on();
  });
  window.addEventListener("pagehide", off);
  show();
  return {
    async auto(play) {
      if (play === wanted) return;
      wanted = play;
      clearTimeout(timer);
      if (!play) { timer = setTimeout(off, OFF_AFTER_MS); return; }
      if (!refused) await on();
      if (!wanted) off();             // the video stopped while the browser was asking
    },
  };
}

/* Small live view on the stage: the camera picture and the level of the microphone. */
export function createSelfView({ box, video, level, onLevel }) {
  let sound = null;
  let timer = 0;
  const show = () => { box.hidden = video.hidden && level.hidden; };
  return {
    camera(stream) {
      video.srcObject = stream;
      video.hidden = !stream;
      show();
    },
    microphone(stream) {
      clearInterval(timer);
      sound?.close().catch(() => {});
      sound = null;
      level.hidden = !stream;
      show();
      if (!stream || !window.AudioContext) return;
      sound = new AudioContext();
      const analyser = sound.createAnalyser();
      analyser.fftSize = 512;
      sound.createMediaStreamSource(stream).connect(analyser);
      const wave = new Float32Array(analyser.fftSize);
      timer = setInterval(() => {
        analyser.getFloatTimeDomainData(wave);
        level.value = Math.min(1, Math.sqrt(wave.reduce((sum, v) => sum + v * v, 0) / wave.length) * 5);
        onLevel?.(level.value);
      }, 120);
    },
  };
}
