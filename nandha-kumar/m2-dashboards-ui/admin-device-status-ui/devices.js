/* Services and classroom devices. API: /api/admin/system-status, /api/devices (M2-P06). */
import { api } from "/ui/core/js/api.js";
import { escapeHtml } from "/ui/core/js/layout.js";

const $ = (id) => document.getElementById(id);
const BADGE = { ok: ["lx-badge-success", "Working"], problem: ["lx-badge-danger", "Problem"], off: ["lx-badge-muted", "Not set up"], unknown: ["lx-badge-warning", "Not checked"] };
const QUESTION = { speaker: "Did you hear the tone?", hologram_fan: "Switch the fan on. Does it show the picture?" };
let guard;

const item = (d, extra = "") => `<li><b>${escapeHtml(d.name)}</b><span class="lx-badge ${BADGE[d.status][0]}">${BADGE[d.status][1]}</span>
  <p>${escapeHtml(d.message)}${d.checked_at ? ` · ${new Date(d.checked_at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}` : ""}</p>${extra}</li>`;

function show({ services, devices }) {
  $("d-services").innerHTML = services.map((d) => item(d)).join("");
  $("d-devices").innerHTML = devices.map((d) => item(d, `<div class="lx-row" data-device="${d.kind}"><button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" data-test aria-label="Check ${escapeHtml(d.name)}">Check now</button></div>`)).join("");
}
const load = async () => show(await api.get("/api/admin/system-status"));

async function report(kind, working, detail) {
  await api.put(`/api/devices/${kind}`, { working, detail: detail.slice(0, 255) });
  await load();
}

/* The browser can test a camera and a microphone. The speaker and the fan are judged by the person in the room. */
async function test(kind, row) {
  if (kind === "camera" || kind === "microphone") {
    try {
      if (!navigator.mediaDevices) throw new DOMException("", "NotFoundError");
      const stream = await navigator.mediaDevices.getUserMedia(kind === "camera" ? { video: true } : { audio: true });
      const name = stream.getTracks()[0].label;
      for (const track of stream.getTracks()) track.stop();
      await report(kind, true, name || "Working");
    } catch (err) {
      if (!(err instanceof DOMException)) throw err;
      await report(kind, false, { NotAllowedError: "Blocked in the browser", NotReadableError: "Used by another application" }[err.name] || "Not found on this computer");
    }
    return;
  }
  if (kind === "speaker") {
    const sound = new AudioContext();
    const tone = sound.createOscillator();
    const volume = sound.createGain();
    volume.gain.value = 0.2;
    tone.frequency.value = 660;
    tone.connect(volume).connect(sound.destination);
    tone.start();
    tone.stop(sound.currentTime + 1);
    tone.addEventListener("ended", () => sound.close());
  }
  row.innerHTML = `<span>${QUESTION[kind]}</span><button class="lx-btn lx-btn-success lx-btn-sm" type="button" data-answer="1">Yes</button><button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" data-answer="">No</button>`;
  row.querySelector("button").focus();
}

export function setupDevices(run) {
  guard = run;
  $("d-check").addEventListener("click", async () => {
    $("d-check").disabled = true;
    $("d-check").textContent = "Checking...";
    await guard(async () => show(await api.post("/api/admin/system-status/check")));
    $("d-check").disabled = false;
    $("d-check").textContent = "Full check";
  });
  $("d-devices").addEventListener("click", (e) => {
    const row = e.target.closest("[data-device]");
    const answer = e.target.closest("[data-answer]");
    if (answer) guard(() => report(row.dataset.device, Boolean(answer.dataset.answer), answer.dataset.answer ? "Working, checked by the administrator" : "Not working, checked by the administrator"));
    else if (e.target.closest("[data-test]")) guard(() => test(row.dataset.device, row));
  });
  return load;
}
