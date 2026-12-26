/*
 * Charts of the Reports screen (M2-G05), drawn as SVG without a library.
 *   eventsChart(box, sessions, { chosen, onChoose })   stacked columns, oldest session first
 *   topicsChart(box, [[topic, count], ...])            bars, most doubts first
 * Both redraw when the width of their box changes. Every mark has a tooltip for mouse and keyboard.
 */
import { escapeHtml } from "/ui/core/js/layout.js";
import { EVENTS } from "./data.js";

const BAR = 24;          // greatest thickness
const GAP = 2;           // white gap between stacked parts
const RADIUS = 4;
const HEIGHT = 270;

/* Bar with two rounded corners at its data end: "top" or "right". */
function barPath(x, y, w, h, end) {
  const r = Math.min(RADIUS, w / 2, h);
  if (end === "top") return `M${x} ${y + h}V${y + r}Q${x} ${y} ${x + r} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + r}V${y + h}Z`;
  if (end === "right") return `M${x} ${y}H${x + w - r}Q${x + w} ${y} ${x + w} ${y + r}V${y + h - r}Q${x + w} ${y + h} ${x + w - r} ${y + h}H${x}Z`;
  return `M${x} ${y}H${x + w}V${y + h}H${x}Z`;
}

/* Step of the axis: 1, 2, 5, 10, 20 ... with at most four steps. */
export function axisStep(max) {
  let step = 1;
  for (let i = 0; max / step > 4; i++) step *= [2, 2.5, 2][i % 3];
  return step;
}

function redrawOnResize(box, draw) {
  box.chartObserver?.disconnect();
  let width = 0;
  box.chartObserver = new ResizeObserver(() => {
    const next = Math.floor(box.clientWidth);
    if (!next || next === width) return;
    width = next;
    draw(width);
  });
  box.chartObserver.observe(box);
}

function setupTips(box, textOf) {
  const tip = document.createElement("div");
  tip.className = "rp-tip";
  tip.hidden = true;
  box.append(tip);
  const show = (mark) => {
    tip.innerHTML = textOf(Number(mark.dataset.i));
    tip.hidden = false;
    const at = mark.getBoundingClientRect();
    const frame = box.getBoundingClientRect();
    const left = at.left - frame.left + at.width / 2 - tip.offsetWidth / 2;
    tip.style.left = `${Math.max(0, Math.min(frame.width - tip.offsetWidth, left))}px`;
    tip.style.top = `${at.top - frame.top - tip.offsetHeight - 6}px`;
  };
  const hide = () => { tip.hidden = true; };
  for (const mark of box.querySelectorAll(".rp-mark")) {
    mark.addEventListener("pointerenter", () => show(mark));
    mark.addEventListener("pointerleave", hide);
    mark.addEventListener("focus", () => show(mark));
    mark.addEventListener("blur", hide);
    mark.addEventListener("keydown", (e) => { if (e.key === "Escape") hide(); });
  }
}

function showEmpty(box, text) {
  box.chartObserver?.disconnect();
  box.innerHTML = `<div class="lx-placeholder">${escapeHtml(text)}</div>`;
}

const day = (iso) => new Date(iso).toLocaleDateString([], { day: "numeric", month: "short" });

export function eventsChart(box, sessions, { chosen = "", onChoose = () => {} } = {}) {
  if (!sessions.length) return showEmpty(box, "No sessions in this period.");
  const kinds = Object.keys(EVENTS);
  const totals = sessions.map((s) => kinds.reduce((sum, kind) => sum + s.events[kind], 0));
  const step = axisStep(Math.max(1, ...totals));
  const top = Math.ceil(Math.max(1, ...totals) / step) * step;
  const pad = { left: 30, right: 4, top: 22, bottom: 28 };
  const plot = HEIGHT - pad.top - pad.bottom;
  const y = (value) => pad.top + plot * (1 - value / top);
  const highest = totals.indexOf(Math.max(...totals));

  redrawOnResize(box, (width) => {
    const band = (width - pad.left - pad.right) / sessions.length;
    const bar = Math.min(BAR, band * 0.62);
    const every = Math.ceil(52 / band);                     // dates that do not touch each other
    const ticks = Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step);
    box.innerHTML = `<svg viewBox="0 0 ${width} ${HEIGHT}" height="${HEIGHT}" role="group" aria-label="Events per session">
      ${ticks.map((t) => `<line x1="${pad.left}" x2="${width - pad.right}" y1="${y(t)}" y2="${y(t)}"/><text class="rp-tick" x="${pad.left - 8}" y="${y(t) + 4}" text-anchor="end">${t}</text>`).join("")}
      ${sessions.map((s, i) => {
        const left = pad.left + band * i;
        const x = left + (band - bar) / 2;
        const shown = kinds.filter((kind) => s.events[kind] > 0);
        let sum = 0;
        const parts = shown.map((kind, k) => {
          const bottom = y(sum) - (k ? GAP : 0);
          sum += s.events[kind];
          return `<path class="rp-bar" fill="${EVENTS[kind].color}" d="${barPath(x, y(sum), bar, Math.max(1, bottom - y(sum)), k === shown.length - 1 ? "top" : "")}"/>`;
        }).join("");
        const label = `${day(s.started_at)}, ${s.lesson}: ${kinds.map((kind) => `${EVENTS[kind].label} ${s.events[kind]}`).join(", ")}`;
        const named = chosen ? s.id === chosen : i === highest;
        return `<g class="rp-mark${chosen && s.id !== chosen ? " is-dim" : ""}" data-i="${i}" data-session="${escapeHtml(s.id)}" tabindex="0" role="button" aria-pressed="${s.id === chosen}" aria-label="${escapeHtml(label)}">
          <rect class="rp-hit" x="${left}" y="${pad.top - 18}" width="${band}" height="${plot + 18}" rx="6"/>${parts}
          ${named ? `<text class="rp-value" x="${left + band / 2}" y="${y(totals[i]) - 7}" text-anchor="middle">${totals[i]}</text>` : ""}
          ${(sessions.length - 1 - i) % every === 0 ? `<text class="rp-tick" x="${left + band / 2}" y="${HEIGHT - 8}" text-anchor="middle">${escapeHtml(day(s.started_at))}</text>` : ""}</g>`;
      }).join("")}</svg>`;
    setupTips(box, (i) => `<b>${escapeHtml(sessions[i].lesson)}</b><span>${escapeHtml(sessions[i].course)}, ${escapeHtml(day(sessions[i].started_at))}</span>${kinds.map((kind) => `<span>${EVENTS[kind].label}: <strong>${sessions[i].events[kind]}</strong></span>`).join("")}`);
    for (const mark of box.querySelectorAll(".rp-mark")) {
      const choose = () => onChoose(mark.dataset.session);
      mark.addEventListener("click", choose);
      mark.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); box.dataset.focus = mark.dataset.session; choose(); } });
      if (mark.dataset.session === box.dataset.focus) { delete box.dataset.focus; mark.focus(); }      // the chart was redrawn: keep the place of a keyboard user
    }
  });
}

export function topicsChart(box, topics) {
  if (!topics.length) return showEmpty(box, "No doubts in this period.");
  const ROW = 46;
  const most = topics[0][1];
  redrawOnResize(box, (width) => {
    const height = topics.length * ROW;
    const full = width - 34;                                // room for the number
    box.innerHTML = `<svg viewBox="0 0 ${width} ${height}" height="${height}" role="group" aria-label="Doubts by topic">
      ${topics.map(([topic, count], i) => {
        const w = Math.max(6, (full * count) / most);
        return `<g class="rp-mark" data-i="${i}" tabindex="0" role="img" aria-label="${escapeHtml(topic)}: ${count}">
          <rect class="rp-hit" x="0" y="${i * ROW}" width="${width}" height="${ROW - 2}" rx="6"/>
          <text x="2" y="${i * ROW + 16}">${escapeHtml(topic)}</text>
          <path class="rp-bar" fill="#6366f1" d="${barPath(2, i * ROW + 23, w, 14, "right")}"/>
          <text class="rp-value" x="${w + 10}" y="${i * ROW + 35}">${count}</text></g>`;
      }).join("")}</svg>`;
    const all = topics.reduce((sum, [, count]) => sum + count, 0);
    setupTips(box, (i) => `<b>${escapeHtml(topics[i][0])}</b><span>${topics[i][1]} of ${all} doubts</span>`);
  });
}
