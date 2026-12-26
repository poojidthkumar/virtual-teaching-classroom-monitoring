/*
 * Behaviour timeline (M2-G06): one row per event type, from the start of the session until now.
 * Events that are close together share one point; choosing a point lists them.
 */
const ROWS = { hand_raise: "Hand raise", speaking: "Speaking", phone: "Possible phone use" };
const STEPS = [5, 10, 30, 60, 120, 300, 600].map((s) => s * 1000);     // time covered by one point
const POINT_WIDTH = 28;                                               // px; decides how many points fit
const MAX_LISTED = 12;
const $ = (id) => document.getElementById(id);

let events = [];
let startedAt = 0;
let planned = 0;              // many events can arrive at once
let chosen = null;            // { kind, from, step }

const time = (ms, seconds = true) => new Date(ms).toLocaleTimeString([], { hour12: false, hour: "2-digit", minute: "2-digit", ...(seconds && { second: "2-digit" }) });

function render() {
  if (!startedAt) {
    $("timeline").innerHTML = '<div class="lx-placeholder">The events of the session appear here by time.</div>';
    return;
  }
  const last = Math.max(startedAt + 60000, events.at(-1)?.timestamp ?? 0);
  const fits = Math.max(8, ($("timeline").clientWidth - (innerWidth > 560 ? 160 : 0)) / POINT_WIDTH);
  const step = STEPS.find((s) => (last - startedAt) / s <= fits) ?? STEPS.at(-1);
  const length = Math.ceil((last - startedAt + 1) / step) * step;
  if (chosen && chosen.step !== step) chosen = null;
  const focus = document.activeElement?.dataset?.point;

  $("timeline").innerHTML = Object.entries(ROWS).map(([kind, label]) => {
    const points = new Map();
    for (const e of events) if (e.kind === kind) {
      const from = Math.floor(Math.max(0, e.timestamp - startedAt) / step) * step;
      points.set(from, (points.get(from) || 0) + 1);
    }
    return `<div class="mon-row" data-kind="${kind}"><b>${label}</b><div class="mon-line">${[...points].map(([from, count]) => {
      const on = chosen?.kind === kind && chosen.from === from;
      return `<button type="button" class="mon-point" data-point="${kind}:${from}" aria-pressed="${on}" style="left:${((from + step / 2) / length) * 100}%"
        aria-label="${label}, ${time(startedAt + from)}, ${count} event${count > 1 ? "s" : ""}">${count > 1 ? count : ""}</button>`;
    }).join("")}</div></div>`;
  }).join("") + `<div class="mon-axis lx-regular" aria-hidden="true">${[0, 0.5, 1].map((p) => `<span>${time(startedAt + length * p)}</span>`).join("")}</div>`;
  if (focus) document.querySelector(`[data-point="${focus}"]`)?.focus({ preventScroll: true });
  $("timeline").dataset.step = step;
  showChosen();
}

function showChosen() {
  $("evidence").hidden = !chosen;
  if (!chosen) return;
  const from = startedAt + chosen.from;
  const list = events.filter((e) => e.kind === chosen.kind && Math.max(startedAt, e.timestamp) >= from && e.timestamp < from + chosen.step);
  $("evidence").innerHTML = `<b>${ROWS[chosen.kind]} · ${time(from)} to ${time(from + chosen.step)}</b>
    <ul class="lx-regular">${list.slice(0, MAX_LISTED).map((e) => `<li>${time(e.timestamp)} · confidence ${Math.round(e.confidence * 100)}%</li>`).join("")}</ul>
    <small class="lx-regular lx-muted">${list.length > MAX_LISTED ? `${list.length - MAX_LISTED} more. ` : ""}A possible event. No picture is stored.</small>`;
}

document.addEventListener("lx:session-start", () => {
  events = [];
  chosen = null;
  startedAt = Date.now();
  render();
});
document.addEventListener("lx:event", ({ detail }) => {
  if (!(detail.kind in ROWS)) return;
  // the administrator may open the page in the middle of a class
  startedAt = Math.min(startedAt || detail.timestamp, detail.timestamp);
  events.push(detail);
  if (!planned) planned = requestAnimationFrame(() => { planned = 0; render(); });
});
$("timeline").addEventListener("click", (e) => {
  const point = e.target.closest("[data-point]");
  if (!point) return;
  const [kind, from] = point.dataset.point.split(":");
  const same = chosen?.kind === kind && chosen.from === Number(from);
  chosen = same ? null : { kind, from: Number(from), step: Number($("timeline").dataset.step) };
  render();
});
render();
