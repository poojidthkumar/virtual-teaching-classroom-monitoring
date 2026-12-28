/*
 * Data of the Reports screen, from GET /api/reports (M2-G06).
 *
 *   session: { id, course, lesson, source, started_at, ended_at, students, events: { hand_raise, speaking, mobile_phone } }
 *            source is "camera", or "demo" for invented detections; ended_at is null while the class is running
 *   doubt:   { id, session_id, course, topic, question, answer, asked_at }      answer is null when the AI could not answer,
 *            session_id is null when no class was monitored at that time
 */
import { api } from "/ui/core/js/api.js";

export const EVENTS = {
  hand_raise: { label: "Hand raise", color: "#6366f1" },
  speaking: { label: "Speaking", color: "#059669" },
  mobile_phone: { label: "Possible phone use", color: "#dc2626" },
};

export async function loadReports() {
  return api.get("/api/reports");
}

/* Local calendar day as YYYY-MM-DD, the format of <input type="date">. */
export function dayOf(iso) {
  const d = new Date(iso);
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, "0"), String(d.getDate()).padStart(2, "0")].join("-");
}

/* sessions: match course and dates, without demo sessions if demo is false. chosen and doubts: also limited to one session, when it is given.
   Doubts are real also in a demo session, so they do not depend on it. */
export function filterReports({ sessions, doubts }, { course = "", from = "", to = "", session = "", demo = true } = {}) {
  const inRange = sessions
    .filter((s) => (demo || s.source !== "demo") && (!course || s.course === course) && (!from || dayOf(s.started_at) >= from) && (!to || dayOf(s.started_at) <= to))
    .sort((a, b) => (a.started_at < b.started_at ? 1 : -1));
  const one = inRange.find((s) => s.id === session);
  const chosen = one ? [one] : inRange;
  const wanted = (d) => (one ? d.session_id === one.id : (!course || d.course === course) && (!from || dayOf(d.asked_at) >= from) && (!to || dayOf(d.asked_at) <= to));
  return { sessions: inRange, chosen, doubts: doubts.filter(wanted).sort((a, b) => (a.asked_at < b.asked_at ? 1 : -1)) };
}

export function totalsOf(sessions) {
  const totals = Object.fromEntries(Object.keys(EVENTS).map((kind) => [kind, 0]));
  for (const s of sessions) for (const kind of Object.keys(totals)) totals[kind] += s.events[kind] || 0;
  return totals;
}

/* [[topic, count], ...], most doubts first */
export function doubtsByTopic(doubts) {
  const count = new Map();
  for (const d of doubts) count.set(d.topic, (count.get(d.topic) || 0) + 1);
  return [...count].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}
