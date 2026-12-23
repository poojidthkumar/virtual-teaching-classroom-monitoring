/*
 * Mic and Cam status badges (M2-K07). A badge says "On" only while the browser
 * is really receiving that device. Nothing is recorded or sent anywhere.
 */
const NAMES = { audio: ["🎤", "Mic"], video: ["📷", "Cam"] };
const REASONS = {
  NotAllowedError: "is blocked. Allow it in the browser's address bar, then try again.",
  NotFoundError: "was not found on this computer.",
  NotReadableError: "is being used by another application.",
};

export function setupDeviceBadge(button, kind, { onError, preview } = {}) {
  const [icon, name] = NAMES[kind];
  let stream = null;

  function show() {
    const on = Boolean(stream);
    button.innerHTML = `<span aria-hidden="true">${icon}</span> ${name} ${on ? "On" : "Off"}`;
    button.setAttribute("aria-pressed", String(on));
    button.classList.toggle("lx-badge-success", on);
    button.classList.toggle("lx-badge-muted", !on);
    if (preview) {
      preview.srcObject = stream;
      preview.hidden = !on;
    }
  }
  function off() {
    if (stream) for (const track of stream.getTracks()) track.stop();
    stream = null;
    show();
  }
  button.addEventListener("click", async () => {
    if (stream) { off(); return; }
    button.disabled = true;
    try {
      if (!navigator.mediaDevices) throw new DOMException("", "NotFoundError");
      stream = await navigator.mediaDevices.getUserMedia({ [kind]: true });
      stream.getTracks()[0].addEventListener("ended", off);     // unplugged
      onError?.("");
    } catch (err) {
      onError?.(`The ${kind === "audio" ? "microphone" : "camera"} ${REASONS[err.name] || "could not be started."}`);
    }
    button.disabled = false;
    show();
  });
  window.addEventListener("pagehide", off);
  show();
}
