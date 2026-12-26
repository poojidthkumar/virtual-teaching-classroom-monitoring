/*
 * Saves the monitored class (M2-G06): POST /api/sessions at the start, POST /api/events
 * every 5 seconds, PATCH /api/sessions/{id} as a sign of life and at the end.
 * Seat numbers stay on the screen; they are not sent (SRS CL-06).
 */
import { api } from "/ui/core/js/api.js";
import { escapeHtml } from "/ui/core/js/layout.js";

const $ = (id) => document.getElementById(id);
const SEND_MS = 5000;             // SRS NFR-02: visible within 15 seconds
const SIGN_OF_LIFE_MS = 30000;    // the server ends a session after 2 minutes of silence
const BATCH = 200;
/* name on this page -> name in shared/event-schema.json */
const EVENT_TYPE = { hand_raise: "hand_raise", speaking: "speaking", phone: "mobile_phone" };
const KIND = Object.fromEntries(Object.entries(EVENT_TYPE).map(([kind, type]) => [type, kind]));

let session = null;               // { id, waiting: [events], students, saved, lastSent }
let timer = null;

function note(text, wrong = false) {
  $("save-note").textContent = text;
  $("save-note").classList.toggle("is-wrong", wrong);
}

/* ---- Course and lesson ---- */

export async function chooseClass() {
  const course = $("course");
  const nothing = '<option value="">Only try · not saved</option>';
  course.innerHTML = nothing;
  course.addEventListener("change", loadLessons);
  try {
    const courses = await api.get("/api/teacher/courses");
    course.innerHTML = courses.map((c) => `<option value="${c.id}">${escapeHtml(c.course_name)}</option>`).join("") + nothing;
    const wanted = new URLSearchParams(location.search).get("course");
    if (courses.some((c) => String(c.id) === wanted)) course.value = wanted;
    if (!courses.length) note("Add a course first to save sessions for the reports.");
  } catch (err) {
    note(`Your courses could not be loaded. ${err.message}`, true);
  }
  await loadLessons();
}

async function loadLessons() {
  const id = $("course").value;
  const list = $("lesson");
  list.innerHTML = '<option value="">No lesson chosen</option>';
  list.disabled = !id;
  if (!id) return;
  try {
    const { units } = await api.get(`/api/teacher/courses/${id}/lessons`);
    if ($("course").value !== id) return;      // another course was chosen meanwhile
    list.innerHTML += units.map((u) => `<optgroup label="${escapeHtml(u.unit_name)}">${u.lessons.map((l) =>
      `<option value="${l.id}">${escapeHtml(l.lesson_title)}</option>`).join("")}</optgroup>`).join("");
  } catch { /* the lesson is optional */ }
}

/* ---- Saving ---- */

/* false = the server refused, so monitoring does not start */
export async function startSession(source) {
  const course = Number($("course").value);
  note("");
  if (course) {
    try {
      const { id } = await api.post("/api/sessions", { course_id: course, lesson_id: Number($("lesson").value) || null, source });
      session = { id, waiting: [], students: 0, saved: 0, lastSent: Date.now(), busy: false };
      timer = setInterval(send, SEND_MS);
      note("Saving this session for the reports.");
    } catch (err) {
      note(`Monitoring did not start. ${err.message}`, true);
      return false;
    }
  } else {
    note("This try is not saved.");
  }
  $("course").disabled = $("lesson").disabled = true;
  return true;
}

document.addEventListener("lx:event", ({ detail }) => {
  session?.waiting.push({
    session_id: session.id, event_type: EVENT_TYPE[detail.kind], event_time: new Date(detail.timestamp).toISOString(),
    confidence: Math.round(detail.confidence * 100) / 100,
  });
});
document.addEventListener("lx:frame", ({ detail }) => {
  if (session) session.students = Math.max(session.students, detail.studentsInView);
});

async function send() {
  const s = session;
  if (!s || s.busy) return;
  s.busy = true;
  try {
    while (s.waiting.length) {
      const batch = s.waiting.slice(0, BATCH);
      await api.post("/api/events", batch);
      s.waiting.splice(0, batch.length);
      s.saved += batch.length;
    }
    if (Date.now() - s.lastSent >= SIGN_OF_LIFE_MS || !s.studentsSent) {
      await api.patch(`/api/sessions/${s.id}`, { students: s.students });
      s.lastSent = Date.now();
      s.studentsSent = true;
    }
    if (session === s) note(`Saving this session for the reports · ${s.saved} events saved.`);
  } catch (err) {
    if (session !== s) return;
    if ([404, 409, 422].includes(err.status)) {
      stopSaving();
      note(`This session is no longer saved. ${err.message}. Stop and start again.`, true);
    } else {
      note(`${s.waiting.length} events are not saved yet. Trying again. ${err.message}`, true);
    }
  } finally {
    s.busy = false;
  }
}

function stopSaving() {
  clearInterval(timer);
  session = null;
}

export async function endSession({ closing = false } = {}) {
  $("course").disabled = false;
  $("lesson").disabled = !$("course").value;
  const s = session;
  if (!s) return;
  stopSaving();
  // A closing page cannot wait for answers; the browser finishes keepalive requests on its own.
  const opts = { keepalive: closing };
  const requests = [];
  if (!closing) while (s.busy) await new Promise((done) => setTimeout(done, 100));
  for (let i = 0; i < s.waiting.length; i += BATCH) requests.push(api.post("/api/events", s.waiting.slice(i, i + BATCH), opts));
  requests.push(api.patch(`/api/sessions/${s.id}`, { students: s.students, ended: true }, opts));
  const answers = await Promise.allSettled(requests);
  const failed = answers.find((a) => a.status === "rejected");
  if (failed) {
    note(`The end of the session could not be saved completely. ${failed.reason.message}`, true);
    return;
  }
  $("save-note").classList.remove("is-wrong");
  $("save-note").innerHTML = `Session saved with ${s.saved + s.waiting.length} events. <a href="/ui/monitoring/reports-analytics-ui/?session=${s.id}">Open the report</a>`;
}

/* ---- Administrator: follow the running class ---- */

export function watchClass({ onClass, onEvent, onStudents }) {
  let current;
  let after = 0;
  const look = async () => {
    try {
      const { session: running, events } = await api.get(`/api/events/live?after=${after}`);
      if (current !== (running?.id ?? null)) {
        current = running?.id ?? null;
        onClass(running);
      }
      for (const e of events) {
        after = e.id;
        onEvent({ kind: KIND[e.event_type], confidence: e.confidence, timestamp: Date.parse(e.event_time) });
      }
      onStudents(running?.students);
      note("");
    } catch (err) {
      note(`The live events could not be loaded. Trying again. ${err.message}`, true);
    }
    setTimeout(look, SEND_MS);
  };
  look();
}
