/* Reports & Analytics (M2-G04, M2-G05): filters, totals, session records, doubts log and charts. */
import { api } from "/ui/core/js/api.js";
import { requireRole } from "/ui/core/js/auth.js";
import { askConfirm } from "/ui/core/js/confirm.js";
import { escapeHtml, renderShell } from "/ui/core/js/layout.js";
import { eventsChart, topicsChart } from "./charts.js";
import { doubtsCsv, fileName, printReport, saveCsv, sessionsCsv } from "./export.js";
import { doubtsByTopic, EVENTS, filterReports, loadReports, totalsOf } from "./data.js";

const $ = (id) => document.getElementById(id);
const MAX_COLUMNS = 12;
const MAX_TOPICS = 6;
let data = { sessions: [], doubts: [] };
let view = { chosen: [], doubts: [] };          // what the filters show now: this is exported

const dateTime = (iso) => new Date(iso).toLocaleString([], { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
const minutes = (s) => (s.ended_at ? `${Math.max(1, Math.round((new Date(s.ended_at) - new Date(s.started_at)) / 60000))} min` : "Running");
const doubtCount = (s) => data.doubts.filter((d) => d.session_id === s.id).length;

function readFilter() {
  return { course: $("f-course").value, from: $("f-from").value, to: $("f-to").value, session: $("f-session").value, demo: $("f-demo").checked };
}

function show() {
  const filter = readFilter();
  const wrong = filter.from && filter.to && filter.from > filter.to;
  $("filter-error").textContent = wrong ? "The From date is after the To date." : "";
  const { sessions, chosen, doubts } = filterReports(data, filter);
  view = { chosen, doubts };
  $("export-sessions").disabled = !chosen.length;
  $("export-doubts").disabled = !doubts.length;
  $("export-pdf").disabled = !chosen.length && !doubts.length;

  $("demo-badge").hidden = !chosen.some((s) => s.source === "demo");

  // the list holds only sessions of the chosen course and dates
  const one = filter.session && chosen.length === 1 && chosen[0].id === filter.session ? chosen[0] : null;
  $("f-session").innerHTML = `<option value="">All sessions (${sessions.length})</option>${sessions.map((s) =>
    `<option value="${escapeHtml(s.id)}">${escapeHtml(`${dateTime(s.started_at)} · ${s.lesson}`)}</option>`).join("")}`;
  $("f-session").value = one ? one.id : "";

  const totals = totalsOf(chosen);
  $("t-sessions").textContent = chosen.length;
  $("t-hand_raise").textContent = totals.hand_raise;
  $("t-mobile_phone").textContent = totals.mobile_phone;
  $("t-doubts").textContent = doubts.length;
  showDetail(one, doubts);
  showCharts(sessions, one, doubts);

  $("sessions").innerHTML = sessions.map((s) => `
    <tr class="${s === one ? "is-chosen" : ""}"><td>${escapeHtml(dateTime(s.started_at))}</td><td>${escapeHtml(s.lesson)}${s.source === "demo" ? ' <span class="lx-badge lx-badge-warning">Demo</span>' : ""}<small>${escapeHtml(s.course)}</small></td>
      <td>${minutes(s)}</td><td>${s.students ?? "–"}</td>${Object.keys(EVENTS).map((kind) => `<td>${s.events[kind]}</td>`).join("")}<td>${doubtCount(s)}</td>
      <td><button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" data-open="${escapeHtml(s.id)}" aria-label="Open the session ${escapeHtml(s.lesson)}">Open</button></td></tr>`).join("")
    || `<tr><td colspan="9">${data.sessions.length ? "No sessions for these filters." : 'No sessions yet. <a href="/ui/monitoring/live-monitoring-ui/">Start one in Live Monitoring</a>.'}</td></tr>`;

  $("doubts").innerHTML = doubts.map((d) => `
    <details class="rp-doubt"><summary><time datetime="${escapeHtml(d.asked_at)}">${escapeHtml(dateTime(d.asked_at))}</time><b>${escapeHtml(d.question)}</b>
      <span class="lx-badge${d.answer ? "" : " lx-badge-warning"}">${d.answer ? escapeHtml(d.topic) : "Not answered"}</span></summary>
      <p><b>${d.answer ? "Answer of the virtual teacher" : escapeHtml(d.topic)}</b>${d.answer ? escapeHtml(d.answer) : "The AI could not answer. Please explain this in the next class."}</p></details>`).join("")
    || '<div class="lx-placeholder">No doubts here. They appear when students press Ask a Doubt in a lesson.</div>';
}

function showDetail(session, doubts) {
  $("detail").hidden = !session;
  if (!session) return;
  $("detail-remove").hidden = user.role === "admin" || !session.ended_at;
  $("detail-title").textContent = `${session.lesson} · ${session.course}`;
  const items = [["Started", dateTime(session.started_at)], ["Length", minutes(session)], ["Students in view", session.students ?? "–"],
    ...Object.entries(EVENTS).map(([kind, { label }]) => [label, session.events[kind]]), ["Doubts", doubts.length]];
  $("detail-list").innerHTML = items.map(([name, value]) => `<div><dt>${name}</dt><dd>${escapeHtml(String(value))}</dd></div>`).join("");
}

function showCharts(sessions, one, doubts) {
  let columns = sessions.slice(0, MAX_COLUMNS);
  if (one && !columns.includes(one)) columns = [...columns.slice(0, MAX_COLUMNS - 1), one];
  eventsChart($("chart-events"), columns.reverse(), { chosen: one?.id, onChoose: (id) => choose(id === $("f-session").value ? "" : id) });
  $("c1-note").textContent = sessions.length > MAX_COLUMNS ? `The last ${MAX_COLUMNS} of ${sessions.length} sessions. All are in the table below.` : "Choose a column to open the session.";
  const topics = doubtsByTopic(doubts);
  topicsChart($("chart-doubts"), topics.slice(0, MAX_TOPICS));
  $("c2-note").textContent = topics.length > MAX_TOPICS ? `The ${MAX_TOPICS} topics with the most doubts, of ${topics.length}.` : "";
}

function choose(id) {
  $("f-session").value = id;
  show();
}

/* Demo sessions are counted only while there is no real class. */
const demoDefault = () => data.sessions.every((s) => s.source === "demo");

async function removeSession() {
  const id = $("f-session").value;
  const session = data.sessions.find((s) => s.id === id);
  if (!session || !await askConfirm({ title: "Remove this session?", text: `${session.lesson}, ${dateTime(session.started_at)}. Its events are deleted too.`, word: "REMOVE", action: "Remove", danger: true })) return;
  try {
    await api.del(`/api/sessions/${id}`);
    data.sessions = data.sessions.filter((s) => s !== session);
    $("page-alert").hidden = true;
    choose("");
  } catch (err) {
    $("page-alert").textContent = `The session was not removed. ${err.message}`;
    $("page-alert").hidden = false;
  }
}

/* One line about the filters, for the head of the printed report. */
function heading() {
  const { course, from, to, session, demo } = readFilter();
  const one = session && view.chosen[0];
  const day = (text) => new Date(`${text}T00:00`).toLocaleDateString([], { dateStyle: "medium" });
  const period = from && to ? `${day(from)} to ${day(to)}` : from ? `from ${day(from)}` : to ? `until ${day(to)}` : "all dates";
  return [user.role === "admin" ? "" : `Teacher: ${user.name}`, course || "All courses", one ? `${one.lesson}, ${dateTime(one.started_at)}` : period, demo ? "" : "without demo sessions"].filter(Boolean).join(" · ");
}

const user = requireRole("teacher", "admin");
if (user) {
  renderShell({ user, active: "reports", title: "Reports & Analytics" });
  $("legend").innerHTML = Object.values(EVENTS).map(({ label, color }) => `<li><i style="background:${color}"></i>${label}</li>`).join("");
  $("filters").addEventListener("submit", (e) => e.preventDefault());
  $("filters").addEventListener("change", show);
  $("filters").addEventListener("reset", () => setTimeout(() => { $("f-demo").checked = demoDefault(); show(); }));
  $("export-sessions").addEventListener("click", () => saveCsv(fileName(readFilter(), "Sessions"), sessionsCsv(view.chosen, doubtCount)));
  $("export-doubts").addEventListener("click", () => saveCsv(fileName(readFilter(), "Doubts"), doubtsCsv(view.doubts)));
  $("export-pdf").addEventListener("click", () => printReport({ heading: heading(), name: fileName(readFilter(), "Report") }));
  $("detail-close").addEventListener("click", () => choose(""));
  $("detail-remove").addEventListener("click", removeSession);
  $("sessions").addEventListener("click", (e) => {
    const open = e.target.closest("[data-open]");
    if (!open) return;
    choose(open.dataset.open);
    $("detail").scrollIntoView({ behavior: "smooth", block: "center" });
  });
  loadReports().then((answer) => {
    data = answer;
    const courses = [...new Set([...data.sessions, ...data.doubts].map((s) => s.course))].sort();
    $("f-course").innerHTML = `<option value="">All courses</option>${courses.map((c) => `<option>${escapeHtml(c)}</option>`).join("")}`;
    $("f-demo").checked = demoDefault();
    // Live Monitoring links here with ?session=
    const wanted = data.sessions.find((s) => s.id === new URLSearchParams(location.search).get("session"));
    if (wanted?.source === "demo") $("f-demo").checked = true;
    show();
    if (wanted) choose(wanted.id);
  }).catch((err) => {
    $("page-alert").textContent = err.message;
    $("page-alert").hidden = false;
  }).finally(() => { $("loading").hidden = true; });
}
