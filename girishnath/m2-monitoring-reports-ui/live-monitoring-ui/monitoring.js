/*
 * Live Classroom Monitoring (M2-G02): camera frame box and live counters.
 *
 * The page shows the classroom camera and draws detection boxes on top.
 * Detections come from a "source" object with start(onFrame) and stop().
 * Module 4 (YOLO) replaces DemoSource with the real feed; until then the demo
 * source is labelled on screen and in the reports. session.js saves the events.
 */
import { api } from "/ui/core/js/api.js";
import { requireRole } from "/ui/core/js/auth.js";
import { renderShell } from "/ui/core/js/layout.js";
import { chooseClass, endSession, startSession, watchClass } from "./session.js";

const user = requireRole("teacher", "admin");
if (user) renderShell({ user, active: "liveMonitoring", title: "Live Monitoring" });

const $ = (id) => document.getElementById(id);
const KINDS = ["hand_raise", "speaking", "phone"];
const COLORS = { hand_raise: "#6366f1", speaking: "#059669", phone: "#dc2626", student: "#06b6d4" };
const LABELS = { hand_raise: "Hand raise", speaking: "Speaking", phone: "Phone", student: "Student" };

/* Demo detections in the same shape the Module 4 feed will send. */
export class DemoSource {
  kind = "demo";                      // stored with the session; the camera feed uses "camera"

  constructor({ students = 12, intervalMs = 1000 } = {}) {
    this.students = students;
    this.intervalMs = intervalMs;
    this.timer = null;
    // Fixed seat grid: 4 columns x 3 rows, normalised 0..1 coordinates.
    this.seats = Array.from({ length: students }, (_, i) => ({
      x: 0.08 + (i % 4) * 0.23,
      y: 0.18 + Math.floor(i / 4) * 0.27,
    }));
  }

  start(onFrame) {
    const tick = () => {
      const detections = this.seats.map((seat, i) => {
        const r = Math.random();
        const label = r < 0.01 ? "hand_raise" : r < 0.02 ? "speaking" : r < 0.025 ? "phone" : "student";
        return { id: i, label, confidence: 0.75 + Math.random() * 0.24, box: [seat.x, seat.y, 0.16, 0.22] };
      });
      onFrame({ timestamp: Date.now(), studentsInView: detections.length, detections });
    };
    tick();
    this.timer = setInterval(tick, this.intervalMs);
  }

  stop() {
    clearInterval(this.timer);
    this.timer = null;
  }
}

const state = {
  live: false,
  startedAt: 0,
  totals: { hand_raise: 0, speaking: 0, phone: 0 },
  previous: new Map(),      // detection id -> label in the last frame
  stream: null,
  source: null,
  clock: null,
};

function formatClock(ms) {
  const s = Math.floor(ms / 1000);
  return [Math.floor(s / 3600), Math.floor((s % 3600) / 60), s % 60].map((n) => String(n).padStart(2, "0")).join(":");
}

function setLive(live) {
  state.live = live;
  const badge = $("session-state");
  badge.className = live ? "lx-badge lx-badge-danger lx-live" : "lx-badge lx-badge-muted";
  badge.innerHTML = `<span class="lx-dot"></span>${live ? "Live" : "Not live"}`;
  $("start-btn").hidden = live;
  $("stop-btn").hidden = !live;
}

function drawOverlay(frame) {
  const canvas = $("mon-overlay");
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, rect.width, rect.height);
  ctx.font = "bold 12px 'PT Serif', serif";
  for (const d of frame.detections) {
    const [x, y, w, h] = d.box;
    const color = COLORS[d.label] || COLORS.student;
    const px = x * rect.width, py = y * rect.height, pw = w * rect.width, ph = h * rect.height;
    ctx.lineWidth = d.label === "student" ? 1.5 : 3;
    ctx.strokeStyle = color;
    ctx.globalAlpha = d.label === "student" ? 0.55 : 1;
    ctx.strokeRect(px, py, pw, ph);
    if (d.label !== "student") {
      const text = `${LABELS[d.label]} ${(d.confidence * 100).toFixed(0)}%`;
      const tw = ctx.measureText(text).width + 10;
      ctx.fillStyle = color;
      ctx.fillRect(px, py - 18, tw, 18);
      ctx.fillStyle = "#fff";
      ctx.fillText(text, px + 5, py - 5);
    }
    ctx.globalAlpha = 1;
  }
}

function bump(kind) {
  const card = document.querySelector(`.mon-count[data-kind="${kind}"]`);
  card.classList.add("mon-bump");
  setTimeout(() => card.classList.remove("mon-bump"), 400);
}

/* A new event is counted when a student's label changes to that kind. */
export function updateCounters(frame) {
  const now = { hand_raise: 0, speaking: 0, phone: 0 };
  for (const d of frame.detections) {
    if (!(d.label in now)) continue;
    now[d.label] += 1;
    if (state.previous.get(d.id) !== d.label) {
      state.totals[d.label] += 1;
      bump(d.label);
      document.dispatchEvent(new CustomEvent("lx:event", {   // for the event log (M2-G03)
        detail: { kind: d.label, studentId: d.id, confidence: d.confidence, timestamp: frame.timestamp },
      }));
    }
  }
  state.previous = new Map(frame.detections.map((d) => [d.id, d.label]));
  for (const k of KINDS) {
    $(`count-${k}`).textContent = state.totals[k];
    $(`now-${k}`).textContent = `now: ${now[k]}`;
  }
  $("count-students").textContent = frame.studentsInView;
  document.dispatchEvent(new CustomEvent("lx:frame", { detail: frame }));   // for the event log (M2-G03)
}

/* For the device list of the administrator (M2-P06). Monitoring works without it. */
function reportCamera(working, detail) {
  api.put("/api/devices/camera", { working, detail: detail.slice(0, 255) }).catch(() => {});
}

async function openCamera() {
  const note = $("cam-note");
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    note.textContent = "This browser cannot open a camera. Showing detections only.";
    return null;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 1280, height: 720 }, audio: false });
    const video = $("mon-video");
    video.srcObject = stream;
    video.hidden = false;
    $("mon-idle").hidden = true;
    note.textContent = "";
    reportCamera(true, stream.getVideoTracks()[0]?.label || "Working");
    return stream;
  } catch (err) {
    const reason = err && err.name === "NotAllowedError" ? "Camera permission was denied." : "No camera found.";
    note.textContent = `${reason} Showing detections only.`;
    reportCamera(false, reason);
    return null;
  }
}

async function start() {
  if (state.live) return;
  $("start-btn").disabled = true;
  const source = new DemoSource();
  if (!await startSession(source.kind)) {
    $("start-btn").disabled = false;
    return;
  }
  state.stream = await openCamera();
  if (!state.stream) {
    $("mon-idle").querySelector("b").textContent = "No camera image";
  }
  state.totals = { hand_raise: 0, speaking: 0, phone: 0 };
  state.previous = new Map();
  document.dispatchEvent(new CustomEvent("lx:session-start"));
  state.startedAt = Date.now();
  state.clock = setInterval(() => { $("session-timer").textContent = formatClock(Date.now() - state.startedAt); }, 500);
  state.source = source;
  $("mon-source").hidden = false;
  state.source.start((frame) => { drawOverlay(frame); updateCounters(frame); });
  setLive(true);
  $("start-btn").disabled = false;
}

function stop(event) {
  if (!state.live) return;
  state.source.stop();
  clearInterval(state.clock);
  if (state.stream) state.stream.getTracks().forEach((t) => t.stop());
  state.stream = null;
  $("mon-video").hidden = true;
  $("mon-idle").hidden = false;
  $("mon-idle").querySelector("b").textContent = "Camera is off";
  $("mon-source").hidden = true;
  const canvas = $("mon-overlay");
  canvas.getContext("2d").clearRect(0, 0, canvas.width, canvas.height);
  setLive(false);
  endSession({ closing: event?.type === "pagehide" });
}

/* The administrator has no own class: the page follows the class that is running now. */
function watch() {
  $("start-btn").hidden = true;
  $("class-choice").hidden = true;
  const idle = $("mon-idle");
  idle.querySelector("span").textContent = "The camera image stays in the classroom. Only the events are shown here.";
  watchClass({
    onClass(session) {
      state.totals = { hand_raise: 0, speaking: 0, phone: 0 };
      showTotals();
      if (session) document.dispatchEvent(new CustomEvent("lx:session-start"));
      idle.querySelector("b").textContent = session ? `${session.course_name}${session.lesson_title ? ` · ${session.lesson_title}` : ""}` : "No class is running";
      $("mon-source").hidden = session?.source !== "demo";
      setLive(Boolean(session));
      $("stop-btn").hidden = $("start-btn").hidden = true;
      clearInterval(state.clock);
      $("session-timer").textContent = "00:00:00";
      if (!session) return;
      state.clock = setInterval(() => { $("session-timer").textContent = formatClock(Math.max(0, Date.now() - new Date(session.started_at))); }, 500);
    },
    onEvent(detail) {
      state.totals[detail.kind] += 1;
      showTotals();
      document.dispatchEvent(new CustomEvent("lx:event", { detail }));
    },
    onStudents(students) { $("count-students").textContent = students ?? "–"; },
  });
}

function showTotals() {
  for (const k of KINDS) {
    $(`count-${k}`).textContent = state.totals[k];
    $(`now-${k}`).textContent = "this session";
  }
}

if (user?.role === "admin") watch();
else if (user) {
  const wanted = new URLSearchParams(location.search);
  chooseClass().then(() => {
    // "Start class" on the dashboard. The address is cleaned, so a reload does not start a second session.
    if (!wanted.get("start")) return;
    history.replaceState(null, "", `?course=${encodeURIComponent(wanted.get("course") || "")}`);
    if ($("course").value === wanted.get("course")) start();
  });
  $("start-btn").addEventListener("click", start);
  $("stop-btn").addEventListener("click", stop);
  window.addEventListener("pagehide", stop);
}
