/*
 * Live Event Log sidebar (M2-G03): hand raise, speaking and phone events,
 * newest first, with type filters. Listens to "lx:event" from monitoring.js;
 * for the administrator they come from GET /api/events/live.
 */
const MAX_ITEMS = 100;
const LABEL = { hand_raise: "✋ Hand raise", speaking: "🗣️ Speaking", phone: "📱 Phone use" };
const $ = (id) => document.getElementById(id);

const events = [];
const visible = new Set(Object.keys(LABEL));

function timeOf(ms) {
  return new Date(ms).toLocaleTimeString([], { hour12: false });
}

function render() {
  const shown = events.filter((e) => visible.has(e.kind));
  $("log-empty").hidden = events.length > 0;
  $("log-list").innerHTML = shown.slice(0, MAX_ITEMS).map((e) => `
    <li data-kind="${e.kind}">
      <time datetime="${new Date(e.timestamp).toISOString()}">${timeOf(e.timestamp)}</time>
      <span>${LABEL[e.kind]}${e.studentId === undefined ? "" : ` · Seat ${e.studentId + 1}`}</span>
      <span class="mon-conf">${Math.round(e.confidence * 100)}%</span>
    </li>`).join("");
  const counts = Object.keys(LABEL).map((k) => events.filter((e) => e.kind === k).length);
  $("log-foot").textContent = events.length
    ? `${events.length} events this session · ${counts[0]} hand raises · ${counts[1]} speaking · ${counts[2]} phone`
    : "";
}

document.addEventListener("lx:event", (e) => {
  if (!(e.detail.kind in LABEL)) return;
  events.unshift(e.detail);
  if (events.length > 1000) events.length = 1000;
  render();
});

document.addEventListener("lx:session-start", () => { events.length = 0; render(); });

for (const button of document.querySelectorAll(".mon-filter")) {
  button.addEventListener("click", () => {
    const kind = button.dataset.kind;
    const on = button.getAttribute("aria-pressed") !== "true";
    button.setAttribute("aria-pressed", String(on));
    if (on) visible.add(kind); else visible.delete(kind);
    render();
  });
}

$("log-clear").addEventListener("click", () => { events.length = 0; render(); });
render();
