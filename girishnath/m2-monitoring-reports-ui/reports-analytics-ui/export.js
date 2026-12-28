/*
 * Export of the Reports screen (M2-G08): what the filters show now, as CSV or PDF.
 *   sessionsCsv(sessions, doubtCount), doubtsCsv(doubts)      text of the file
 *   saveCsv(name, text);                                       download, opens in Excel with Tamil and Telugu letters
 *   printReport({ heading, name });                            print view of the page; "Save as PDF" in the print window
 *
 * The browser makes the PDF, because it draws Tamil and Telugu letters correctly without extra fonts.
 */
import { dayOf, EVENTS } from "./data.js";

const time = (iso) => { const d = new Date(iso); return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; };

/* A text that starts like a formula would run in Excel, so it gets an apostrophe. */
export function cell(value) {
  let text = String(value ?? "").replace(/\s+/g, " ").trim();
  if (typeof value !== "number" && /^[=+\-@]/.test(text)) text = `'${text}`;
  return /[",;]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}
const csv = (rows) => rows.map((row) => row.map(cell).join(",")).join("\r\n");

export function sessionsCsv(sessions, doubtCount) {
  return csv([["Date", "Start", "End", "Minutes", "Course", "Lesson", "Detections", "Students in view", ...Object.values(EVENTS).map((e) => e.label), "Doubts"],
    ...sessions.map((s) => [dayOf(s.started_at), time(s.started_at), s.ended_at ? time(s.ended_at) : "Running",
      s.ended_at ? Math.max(1, Math.round((new Date(s.ended_at) - new Date(s.started_at)) / 60000)) : "", s.course, s.lesson,
      s.source === "demo" ? "Demo" : "Camera", s.students, ...Object.keys(EVENTS).map((kind) => s.events[kind]), doubtCount(s)])]);
}
export function doubtsCsv(doubts) {
  return csv([["Date", "Time", "Course", "Topic", "Doubt", "Answer of the virtual teacher"],
    ...doubts.map((d) => [dayOf(d.asked_at), time(d.asked_at), d.course, d.topic, d.question, d.answer || "Not answered"])]);
}

export function saveCsv(name, text) {
  const url = URL.createObjectURL(new Blob(["\ufeff", text], { type: "text/csv;charset=utf-8" }));      // the mark tells Excel that it is UTF-8
  const link = document.createElement("a");
  link.href = url;
  link.download = `${name}.csv`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* LearnX-Operating-Systems-2026-12-01-to-2026-12-28 */
export function fileName({ course, from, to }, what) {
  const period = from || to ? `${from || "start"}-to-${to || dayOf(new Date())}` : dayOf(new Date());
  return ["LearnX", what, course, period].filter(Boolean).join("-").replace(/[^\p{L}\p{M}\p{N}.-]+/gu, "-");
}

export function printReport({ heading, name }) {
  const box = document.getElementById("print-head");
  box.querySelector("[data-print='what']").textContent = heading;
  box.querySelector("[data-print='when']").textContent = `Printed on ${new Date().toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}`;
  const closed = [...document.querySelectorAll("#doubts details:not([open])")];
  for (const d of closed) d.open = true;                  // every answer is on paper
  const title = document.title;
  document.title = name;                                  // the browser suggests it as the file name
  addEventListener("afterprint", () => {
    document.title = title;
    for (const d of closed) d.open = false;
  }, { once: true });
  window.print();
}
