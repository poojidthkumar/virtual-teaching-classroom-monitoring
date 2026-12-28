/*
 * Speech to text in the browser, and the level of the microphone for the wave (M2-N07).
 * Chrome and Edge send the voice to their own speech service; LearnX gets only the text.
 * The speech module of the project is M5-N01; it can replace this file.
 */
const Recognition = globalThis.SpeechRecognition || globalThis.webkitSpeechRecognition;
const LOCALE = { en: "en-IN", ta: "ta-IN", te: "te-IN" };
const LONGEST_MS = 30000;
const REASONS = {
  "not-allowed": "The microphone is blocked. Allow it in the browser's address bar, or type your doubt.",
  "service-not-allowed": "This browser does not allow speech to text. Please type your doubt.",
  "audio-capture": "No microphone was found. Please type your doubt.",
  "no-speech": "Nothing was heard. Speak closer to the microphone, or type your doubt.",
  network: "The speech service of the browser cannot be reached. Please type your doubt.",
  "language-not-supported": "This browser cannot write this language. Please type your doubt.",
};
/* Phones give the microphone to one user only, so there the wave moves without measuring. */
const canMeasure = !/Android|iPhone|iPad/i.test(navigator.userAgent);

export const canListen = Boolean(Recognition);

/* silence: { before, after } in ms ends it when nobody speaks, or after the last word.
   Starts listening. onText(text) gets everything heard so far, onLevel(0..1) the loudness, onEnd(problem) comes once. */
export function listen(language, { silence, onText, onLevel, onEnd }) {
  const ear = new Recognition();
  let problem = "";
  let over = false;
  let heard = false;
  let stream = null;
  let context = null;
  let timer = 0;
  let quiet = 0;
  const endAfter = (ms) => { clearTimeout(quiet); quiet = setTimeout(() => ear.stop(), ms); };

  function finish() {
    if (over) return;
    over = true;
    clearInterval(timer);
    clearTimeout(limit);
    clearTimeout(quiet);
    for (const track of stream?.getTracks() ?? []) track.stop();
    context?.close().catch(() => {});
    onEnd(problem || (heard ? "" : REASONS["no-speech"]));
  }
  ear.lang = LOCALE[language];
  ear.interimResults = true;
  ear.continuous = true;
  ear.addEventListener("result", (e) => {
    const text = [...e.results].map((r) => r[0].transcript.trim()).join(" ").trim();
    heard ||= Boolean(text);
    onText(text);
    if (silence && text) endAfter(silence.after);
  });
  ear.addEventListener("error", (e) => { if (e.error !== "aborted") problem = REASONS[e.error] || "The voice could not be written. Please type your doubt."; });
  ear.addEventListener("end", finish);
  ear.start();
  if (silence) endAfter(silence.before);
  const limit = setTimeout(() => ear.stop(), LONGEST_MS);

  if (canMeasure && navigator.mediaDevices) {
    navigator.mediaDevices.getUserMedia({ audio: true }).then((s) => {
      stream = s;
      if (over) { for (const track of s.getTracks()) track.stop(); return; }
      context = new AudioContext();
      const analyser = context.createAnalyser();
      analyser.fftSize = 512;
      context.createMediaStreamSource(s).connect(analyser);
      const wave = new Float32Array(analyser.fftSize);
      timer = setInterval(() => {
        analyser.getFloatTimeDomainData(wave);
        onLevel(Math.min(1, Math.sqrt(wave.reduce((sum, v) => sum + v * v, 0) / wave.length) * 6));
      }, 70);
    }).catch(() => {});             // the recognition reports a blocked microphone itself
  } else {
    timer = setInterval(() => onLevel(0.25 + Math.random() * 0.5), 110);
  }
  return { stop() { ear.stop(); setTimeout(finish, 1500); }, cancel() { heard = true; problem = ""; ear.abort(); finish(); } };
}
