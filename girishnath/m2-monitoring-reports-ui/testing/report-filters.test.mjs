/*
 * Report filters, totals and CSV with mock session data (M2-G09).
 * Run from the repository folder, no package is needed (Node.js 20 or newer):
 *   node --test girishnath/m2-monitoring-reports-ui/testing/report-filters.test.mjs
 */
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const here = new URL("./", import.meta.url);
const asModule = (text) => `data:text/javascript;base64,${Buffer.from(text).toString("base64")}`;
/* The screens import by web address, which Node.js does not know: the API helper is left out here. */
const dataSource = (await readFile(new URL("../reports-analytics-ui/data.js", here), "utf8")).replace(/^import .*$/m, "const api = null;");
const dataUrl = asModule(dataSource);
const exportSource = (await readFile(new URL("../reports-analytics-ui/export.js", here), "utf8")).replace('"./data.js"', JSON.stringify(dataUrl));
const { dayOf, doubtsByTopic, filterReports, totalsOf } = await import(dataUrl);
const { cell, doubtsCsv, fileName, sessionsCsv } = await import(asModule(exportSource));
const mock = JSON.parse(await readFile(new URL("mock-reports.json", here), "utf8"));
const ids = (list) => list.map((x) => x.id);

test("without a filter everything is shown, newest first", () => {
  const { sessions, chosen, doubts } = filterReports(mock);
  assert.equal(sessions.length, 15);
  assert.equal(chosen.length, 15);
  assert.equal(doubts.length, 9);
  for (const [list, key] of [[sessions, "started_at"], [doubts, "asked_at"]]) assert.deepEqual(list.map((x) => x[key]), list.map((x) => x[key]).sort().reverse());
});

test("course", () => {
  const { sessions, doubts } = filterReports(mock, { course: "Python Programming" });
  assert.equal(sessions.length, 5);
  assert.ok([...sessions, ...doubts].every((x) => x.course === "Python Programming"));
  assert.ok(doubts.some((d) => d.session_id === null), "a doubt outside a monitored class belongs to its course");
  assert.deepEqual(filterReports(mock, { course: "Unknown" }), { sessions: [], chosen: [], doubts: [] });
});

test("dates include the first and the last day", () => {
  const day = dayOf(mock.sessions[3].started_at);
  assert.deepEqual(ids(filterReports(mock, { from: day, to: day }).sessions), ["4"]);
  const from = filterReports(mock, { from: day }).sessions;
  const to = filterReports(mock, { to: day }).sessions;
  assert.equal(from.length + to.length, 16);                 // the day itself is in both
  assert.equal(filterReports(mock, { from: "2030-01-01" }).sessions.length, 0);
  assert.equal(filterReports(mock, { from: "2026-12-28", to: "2026-01-01" }).sessions.length, 0);
});

test("one session limits the totals and the doubts, not the list", () => {
  const { sessions, chosen, doubts } = filterReports(mock, { session: "1" });
  assert.equal(sessions.length, 15);
  assert.deepEqual(ids(chosen), ["1"]);
  assert.ok(doubts.length === 2 && doubts.every((d) => d.session_id === "1"));
  // A session of another course is not kept when the course changes
  assert.equal(filterReports(mock, { session: "1", course: "Python Programming" }).chosen.length, 5);
});

test("demo sessions can be left out; their doubts are real and stay", () => {
  const { sessions, doubts } = filterReports(mock, { demo: false });
  assert.equal(sessions.length, 13);
  assert.ok(sessions.every((s) => s.source === "camera"));
  assert.equal(doubts.length, 9);
});

test("course, dates and demo together", () => {
  const { sessions } = filterReports(mock, { course: "Python Programming", from: "2026-12-10", to: "2026-12-27", demo: false });
  assert.deepEqual(ids(sessions), ["2", "8"]);
});

test("totals and doubts by topic", () => {
  const totals = totalsOf(mock.sessions);
  for (const kind of ["hand_raise", "speaking", "mobile_phone"]) assert.equal(totals[kind], mock.sessions.reduce((sum, s) => sum + s.events[kind], 0));
  assert.deepEqual(totalsOf([]), { hand_raise: 0, speaking: 0, mobile_phone: 0 });
  const topics = doubtsByTopic(mock.doubts);
  assert.deepEqual(topics[0], ["Paging", 4]);
  assert.equal(topics.reduce((sum, [, n]) => sum + n, 0), 9);
});

test("CSV: one line for each record, safe for Excel", () => {
  const lines = sessionsCsv(mock.sessions, () => 2).split("\r\n");
  assert.equal(lines.length, 16);
  assert.ok(lines[1].includes("Running") && lines.some((l) => l.includes(",Demo,")));
  const doubts = doubtsCsv(mock.doubts);
  assert.ok(doubts.includes('"\'=SUM(A1), what is this?"') || doubts.includes("'=SUM(A1)"), "no formula runs");
  assert.ok(doubts.includes('""while True""') && doubts.includes("Page fault-னா என்ன?") && doubts.includes("Not answered"));
  assert.equal(cell(-5), "-5");
  assert.equal(cell(null), "");
  assert.equal(fileName({ course: "C / C++", from: "2026-12-01", to: "" }, "Report").startsWith("LearnX-Report-C-C-2026-12-01-to-"), true);
});
