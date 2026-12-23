/*
 * Animated pictures for the lesson video. They fill the whole background behind the
 * teacher and fit the sentence being explained.
 *
 *   const visuals = createVisuals(canvas);
 *   visuals.show({ sentence, topic, kind });  visuals.follow(0.6);  visuals.setPlaying(true);
 *
 * A long sentence has several beats, each with its own picture, and the same picture
 * is never shown twice in a row. The scene is chosen from the English words of the approved lesson, so no
 * video files or internet are needed. Every scene is drawn on a 640 x 360 field, which is
 * placed beside the teacher on wide screens and below on phones.
 */
const W = 640;
const H = 360;
const C = { cyan: "#22d3ee", indigo: "#818cf8", green: "#34d399", amber: "#fbbf24", rose: "#fb7185", ink: "#f1f5ff", dim: "#8fa3d6", panel: "#17285f", dark: "#0b1538" };
const HUES = [C.cyan, C.amber, C.green, C.rose, C.indigo];

const STOP = new Set(("about after again also always and another any are because been before being both but can cannot could does done down each else every example "
  + "for from gets give given goes had has have help helps here how into its just keep keeps kind like long made make makes many more most much must needs not now off "
  + "often once one only other our out over own part same should show shows since some such than that the their them then there these they this those time times today "
  + "todays too two use used uses using very want was way well were what when where which while who why will with without would you your lesson called means mean different "
  + "basic idea thing things way ways user users very first second third simple important").split(" "));

export function keywords(sentence, limit = 5) {
  const out = [];
  for (const word of sentence.replace(/^Example \d+\./i, "").match(/[A-Za-z][A-Za-z0-9+#-]{2,}/g) || []) {
    const low = word.toLowerCase();
    if (!STOP.has(low) && !out.some((w) => w.toLowerCase() === low)) out.push(word);
  }
  // Longer words usually carry the meaning; keep them in reading order.
  const keep = new Set([...out].sort((a, b) => b.length - a.length).slice(0, limit));
  return out.filter((w) => keep.has(w));
}

/* Words that call for each scene. The scene with the most matches wins. */
const RULES = {
  switching: /\b(switch\w*|together|at the same time|multitask\w*|both programs|between|parallel|concurren\w*|context)\b/g,
  cpu: /\b(processors?|cpu|process(es)?|schedul\w*|threads?|running|runs?|execut\w*|operating systems?|kernel|tasks?)\b/g,
  memory: /\b(memory|ram|pages?|paging|segment\w*|cache|allocat\w*|blocks?|heap|address(es)?)\b/g,
  server: /\b(servers?|clients?|networks?|internet|web\w*|customers?|bank\w*|requests?|send\w*|receiv\w*|packets?|connect\w*|online|browsers?)\b/g,
  loop: /\b(loops?|repeat\w*|iterat\w*|again and again|every time|each time|cycles?|while)\b/g,
  decision: /\b(if|conditions?|decid\w*|decisions?|whether|choos\w*|compar\w*|true|false|checks?|else)\b/g,
  variable: /\b(variables?|values?|assign\w*|data types?|integers?|strings?|numbers?|names?|constants?|floats?)\b/g,
  list: /\b(lists?|arrays?|items?|elements?|queues?|stacks?|orders?|sequences?|tuples?|index\w*|sort\w*|dictionar\w*)\b/g,
  machine: /\b(functions?|methods?|inputs?|outputs?|returns?|calculat\w*|operators?|convert\w*|parameters?|arguments?|formula|adds?|result)\b/g,
  files: /\b(files?|folders?|director\w*|documents?|disks?|sav\w+|storage|stor\w+|reads?|writes?|written)\b/g,
  shield: /\b(errors?|exceptions?|protect\w*|secur\w*|safe\w*|permission\w*|locks?|deadlock\w*|passwords?|prevent\w*|fail\w*|crash\w*)\b/g,
  speed: /\b(fast\w*|quick\w*|speeds?|efficien\w*|performance|slow\w*|seconds?|minutes?|fair\w*|saves? time|delay)\b/g,
  database: /\b(databases?|tables?|records?|quer\w+|sql|rows?|columns?)\b/g,
  code: /\b(code|coding|python|syntax|print\w*|statements?|keywords?|comments?|scripts?|compil\w*|interpret\w*|indent\w*|import\w*)\b/g,
  devices: /\b(computers?|laptops?|hardware|keyboards?|mouse|printers?|devices?|screens?|monitors?|drivers?|phones?|mobiles?)\b/g,
  cloud: /\b(cloud|upload\w*|download\w*|backup\w*|remote|sync\w*)\b/g,
  chart: /\b(marks|percent\w*|average|total|graphs?|charts?|increas\w*|grow\w*|data|statistics|count\w*)\b/g,
  tree: /\b(class(es)?|objects?|types?|kinds?|categor\w*|inherit\w*|structure|parts?|divided|groups?|levels?|modules?)\b/g,
};

const SPARE = ["ideas", "spotlight", "people", "steps"];       // for sentences without a special word

export function sceneFor(sentence, recent = []) {
  const text = sentence.toLowerCase();
  if (/^today/.test(text)) return "title";
  if (/^(welcome|hello)\b/.test(text)) return "welcome";
  const scores = Object.entries(RULES).map(([name, rule], i) => {
    const found = (text.match(rule) || []).length;
    // A scene that was just shown must fit clearly better to come again.
    return [name, found ? found * 10 - i * 0.1 - (recent.at(-1) === name ? 1000 : 0) - (recent.at(-2) === name ? 6 : 0) : 0];
  }).sort((a, b) => b[1] - a[1]);
  if (scores[0][1] > 0) return scores[0][0];
  if (/\?\W*$/.test(text) && recent.at(-1) !== "question") return "question";
  return SPARE.find((name) => !recent.slice(-3).includes(name)) || SPARE[0];
}

/* Parts of a sentence that get their own picture: cut at commas and joining words. */
export function beatsOf(sentence) {
  const parts = sentence.split(/(?<=[,;:])\s+|\s+(?=(?:and|but|so|because|while|then|which|when)\s)/);
  const beats = [];
  let start = 0;
  for (const part of parts) {
    const last = beats[beats.length - 1];
    if (last && (last.text.length < 34 || part.length < 22)) last.text += ` ${part}`;
    else beats.push({ text: part, start: start / sentence.length });
    start += part.length + 1;
  }
  return beats.slice(0, 4);
}

/* ---------- Drawing helpers ---------- */
const clamp = (v) => Math.min(1, Math.max(0, v));
const ease = (v) => 1 - (1 - clamp(v)) ** 3;
const pop = (t, at, length = 0.45) => { const v = clamp((t - at) / length); return v === 0 ? 0 : 1 + 1.9 * (v - 1) ** 3 + 0.9 * (v - 1) ** 2; };
const mix = (a, b, v) => a + (b - a) * v;

function tools(g) {
  const font = (size) => { g.font = `700 ${size}px "PT Serif", "Nirmala UI", serif`; };
  const d = {
    at(x, y, scale, draw, angle = 0) { if (scale <= 0) return; g.save(); g.translate(x, y); g.rotate(angle); g.scale(scale, scale); draw(); g.restore(); },
    box(x, y, w, h, fill, { r = 12, line, width = 2.5 } = {}) { g.beginPath(); g.roundRect(x, y, w, h, r); if (fill) { g.fillStyle = fill; g.fill(); } if (line) { g.strokeStyle = line; g.lineWidth = width; g.stroke(); } },
    dot(x, y, r, fill, line) { g.beginPath(); g.arc(x, y, Math.max(0, r), 0, 7); if (fill) { g.fillStyle = fill; g.fill(); } if (line) { g.strokeStyle = line; g.lineWidth = 3; g.stroke(); } },
    path(points, color, width = 3, dash) { g.beginPath(); points.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.strokeStyle = color; g.lineWidth = width; g.lineCap = g.lineJoin = "round"; g.setLineDash(dash || []); g.stroke(); g.setLineDash([]); },
    arrow(x1, y1, x2, y2, color, width = 3) {
      const a = Math.atan2(y2 - y1, x2 - x1);
      d.path([[x1, y1], [x2, y2]], color, width);
      d.path([[x2 - 12 * Math.cos(a - 0.5), y2 - 12 * Math.sin(a - 0.5)], [x2, y2], [x2 - 12 * Math.cos(a + 0.5), y2 - 12 * Math.sin(a + 0.5)]], color, width);
    },
    /* Text that always fits its width */
    text(value, x, y, size = 18, color = C.ink, max = 200, align = "center") {
      font(size);
      const wide = g.measureText(value).width;
      if (wide > max) font(Math.max(10, (size * max) / wide));
      g.fillStyle = color; g.textAlign = align; g.textBaseline = "middle"; g.fillText(value, x, y);
    },
    gear(x, y, r, angle, color, teeth = 10) {
      g.save(); g.translate(x, y); g.rotate(angle); g.fillStyle = color; g.beginPath();
      for (let i = 0; i < teeth * 4; i++) { const a = (i / (teeth * 4)) * Math.PI * 2; const k = i % 4 < 2 ? r : r * 0.8; g.lineTo(Math.cos(a) * k, Math.sin(a) * k); }
      g.closePath(); g.fill(); g.restore(); d.dot(x, y, r * 0.36, C.dark);
    },
    person(x, y, scale, color) { d.at(x, y, scale, () => { d.dot(0, -20, 13, "#e0a77c"); g.beginPath(); g.arc(0, 22, 22, Math.PI, 0); g.closePath(); g.fillStyle = color; g.fill(); }); },
    chip(x, y, size, t) {
      g.save();
      const half = size / 2;
      for (let i = -2; i <= 2; i++) for (const [ax, ay, bx, by] of [[i * size * 0.17, -half - 14, 0, 14], [i * size * 0.17, half, 0, 14], [-half - 14, i * size * 0.17, 14, 0], [half, i * size * 0.17, 14, 0]]) d.path([[x + ax, y + ay], [x + ax + bx, y + ay + by]], C.dim, 5);
      d.box(x - half, y - half, size, size, "#22377f", { line: C.cyan, width: 3 });
      g.globalAlpha *= 0.35 + 0.25 * Math.sin(t * 5); d.box(x - half * 0.62, y - half * 0.62, size * 0.62, size * 0.62, C.cyan, { r: 8 });
      g.restore();
    },
  };
  return d;
}

/* Small pictures of everyday apps, chosen by the word they stand for */
function appIcon(d, g, name, x, y, size, t, active) {
  const word = name.toLowerCase();
  d.at(x, y, size / 100, () => {
    d.box(-50, -50, 100, 100, active ? "#2a47a8" : "#1b2c66", { r: 18, line: active ? C.cyan : "#3b4f94", width: 4 });
    if (/music|song|audio|play/.test(word)) for (let i = 0; i < 5; i++) { const h = active ? 18 + 34 * Math.abs(Math.sin(t * 5 + i * 1.3)) : 16; d.box(-34 + i * 15, 28 - h, 9, h, HUES[i % 5], { r: 3 }); }
    else if (/video|movie|film|camera/.test(word)) { d.dot(0, 0, 30, C.rose); g.beginPath(); g.moveTo(-9, -15); g.lineTo(17, 0); g.lineTo(-9, 15); g.fillStyle = C.ink; g.fill(); }
    else if (/game|sport/.test(word)) { d.box(-34, -16, 68, 36, C.indigo, { r: 18 }); d.path([[-18, -5], [-18, 9]], C.ink, 5); d.path([[-25, 2], [-11, 2]], C.ink, 5); d.dot(14, -2, 5, C.amber); d.dot(24, 7, 5, C.rose); }
    else if (/browser|web|chrome|internet/.test(word)) { d.dot(0, 0, 32, null, C.cyan); d.path([[-32, 0], [32, 0]], C.cyan); g.beginPath(); g.ellipse(0, 0, 14 + 4 * Math.sin(t), 32, 0, 0, 7); g.stroke(); }
    else { d.box(-26, -34, 52, 68, C.ink, { r: 6 }); const lines = active ? (t * 2.2) % 5 : 3; for (let i = 0; i < 4; i++) d.path([[-17, -20 + i * 13], [-17 + 34 * clamp(lines - i), -20 + i * 13]], "#6478b8", 4); }
  });
}

const APPS = ["music", "document", "game", "browser", "video"];
const appsIn = (words) => [...words.filter((w) => /music|song|video|movie|game|document|browser|web|mail|phone/i.test(w)), ...APPS].slice(0, 5);

/* ---------- Scenes: (tools, context, seconds, { words, topic }) ---------- */
const SCENES = {
  title(d, g, t, { topic }) {
    for (let i = 0; i < 3; i++) { const a = t * (0.5 + i * 0.14) + i * 2.1; g.globalAlpha = 0.5; g.beginPath(); g.ellipse(320, 170, 150 + i * 42, 56 + i * 22, i * 0.5, 0, 7); g.strokeStyle = HUES[i]; g.lineWidth = 2; g.stroke(); g.globalAlpha = 1; const c = Math.cos(i * 0.5), s = Math.sin(i * 0.5), px = Math.cos(a) * (150 + i * 42), py = Math.sin(a) * (56 + i * 22); d.dot(320 + px * c - py * s, 170 + px * s + py * c, 9, HUES[i]); }
    d.at(320, 170, pop(t, 0.1, 0.7), () => { d.box(-170, -42, 340, 84, "rgba(23,40,95,0.95)", { r: 42, line: C.cyan, width: 3 }); d.text(topic, 0, 2, 28, C.ink, 300); });
  },
  cpu(d, g, t, { words }) {
    const apps = appsIn(words);
    d.chip(330, 170, 124, t); d.text("CPU", 330, 170, 30);
    const turn = Math.floor(t / 1.5), step = (t / 1.5) % 1;
    for (let i = 0; i < 4; i++) { const n = (turn + i) % apps.length; if (i) appIcon(d, g, apps[n], 200 - (i - step) * 62, 170, 50, t, false); }
    const active = apps[turn % apps.length];
    if (step < 0.35) appIcon(d, g, active, mix(200, 330, ease(step / 0.35)), 170, 54, t, true);
    else if (step < 0.7) appIcon(d, g, active, 330, 170, 74, t, true);
    else appIcon(d, g, active, mix(330, 470, ease((step - 0.7) / 0.3)), 170, 54, t, true);
    d.box(490, 116, 124, 108, "#12214f", { line: C.green }); d.path([[522, 170], [544, 192], [584, 146]], C.green, 9);
    d.text(words.find((w) => /program|process|thread|task|schedul/i.test(w)) || words[0] || "program", 330, 296, 24, C.cyan, 380);
  },
  switching(d, g, t, { words }) {
    const [a, b] = appsIn(words); const first = Math.floor(t / 1.1) % 2 === 0;
    appIcon(d, g, a, 140, 130, 128, t, first); appIcon(d, g, b, 500, 130, 128, t, !first);
    d.text(a, 140, 220, 22, first ? C.ink : C.dim, 190); d.text(b, 500, 220, 22, first ? C.dim : C.ink, 190);
    d.chip(320, 280, 66, t); d.text("CPU", 320, 280, 18);
    const v = (t / 1.1) % 1; d.arrow(320, 226, first ? 214 : 426, 158, C.amber, 5); d.dot(mix(320, first ? 214 : 426, v), mix(226, 158, v), 8, C.ink);
  },
  memory(d, g, t, { words }) {
    const names = words.length ? words : ["program"]; d.text("MEMORY", 320, 40, 20, C.dim);
    for (let i = 0; i < 24; i++) { const x = 104 + (i % 8) * 56, y = 74 + Math.floor(i / 8) * 62; d.box(x, y, 48, 52, "#13234f", { r: 8, line: "#334a94", width: 2 }); const p = pop(t, 0.3 + ((i * 7) % 24) * 0.13); if ((i * 7) % 24 < 17) d.at(x + 24, y + 26, p, () => d.box(-21, -23, 42, 46, HUES[Math.floor(((i * 7) % 24) / 5) % 5], { r: 7 })); }
    names.slice(0, 3).forEach((w, i) => { d.box(116 + i * 146, 290, 18, 18, HUES[i], { r: 4 }); d.text(w, 142 + i * 146, 300, 17, C.ink, 108, "left"); });
  },
  server(d, g, t, { words }) {
    d.box(268, 92, 104, 156, "#1c2f70", { line: C.cyan, width: 3 }); for (let i = 0; i < 4; i++) { d.box(280, 106 + i * 34, 80, 24, "#0f1c47", { r: 5 }); d.dot(292, 118 + i * 34, 4, Math.sin(t * 6 + i * 2) > 0 ? C.green : "#2b5d4d"); d.path([[306, 118 + i * 34], [350, 118 + i * 34]], "#3f579f", 4); }
    const spots = [[84, 74], [70, 176], [88, 284], [556, 74], [570, 176], [552, 284]];
    spots.forEach(([x, y], i) => { const s = pop(t, i * 0.14); d.person(x, y, 1.05 * s, HUES[i % 5]); const edge = x < 320 ? 262 : 378, from = x < 320 ? x + 32 : x - 32; g.globalAlpha = s ? 0.5 : 0; d.path([[from, y], [edge, 170]], C.dim, 2, [5, 7]); g.globalAlpha = s ? 1 : 0; const v = (t * 0.55 + i * 0.29) % 1, back = v > 0.5, k = back ? 2 - v * 2 : v * 2; d.at(mix(from, edge, k), mix(y, 170, k), 1, () => d.box(-9, -6, 18, 12, back ? C.green : C.amber, { r: 3 })); g.globalAlpha = 1; });
    d.text(words.find((w) => /server|bank|web|network|internet/i.test(w)) || "server", 320, 276, 24, C.ink, 220);
  },
  loop(d, g, t, { words }) {
    const a = t * 2 - Math.PI / 2; g.beginPath(); g.arc(320, 170, 108, 0, 7); g.strokeStyle = "#2a3f8a"; g.lineWidth = 18; g.stroke(); g.beginPath(); g.arc(320, 170, 108, a - 1.5, a); g.strokeStyle = C.cyan; g.lineCap = "round"; g.stroke(); d.dot(320 + Math.cos(a) * 108, 170 + Math.sin(a) * 108, 15, C.amber);
    const n = Math.floor((t * 2) / (Math.PI * 2)) + 1; d.at(320, 164, 0.8 + 0.2 * pop((t * 2) % (Math.PI * 2), 0, 0.5), () => d.text(String(((n - 1) % 9) + 1), 0, 0, 78)); d.text("times", 320, 216, 18, C.dim);
    (words.length ? words : ["repeat"]).slice(0, 4).forEach((w, i) => { const on = (n + i) % 4 === 0; d.text(w, i % 2 ? 540 : 100, i < 2 ? 100 : 246, 21, on ? C.ink : C.dim, 150); });
  },
  decision(d, g, t, { words }) {
    const round = Math.floor(t / 2.4), v = (t / 2.4) % 1, yes = round % 2 === 0; d.path([[320, 34], [320, 82]], C.dim, 4); d.path([[238, 146], [140, 146], [140, 236]], yes ? C.green : "#33478c", 5); d.path([[402, 146], [500, 146], [500, 236]], yes ? "#33478c" : C.rose, 5);
    d.at(320, 146, 1, () => { g.beginPath(); g.moveTo(0, -66); g.lineTo(84, 0); g.lineTo(0, 66); g.lineTo(-84, 0); g.closePath(); g.fillStyle = "#24388a"; g.fill(); g.strokeStyle = C.amber; g.lineWidth = 4; g.stroke(); d.text("?", 0, 2, 54, C.amber); });
    d.box(74, 238, 132, 60, "#123d38", { line: C.green }); d.text("Yes", 140, 268, 26, C.green); d.box(434, 238, 132, 60, "#43203c", { line: C.rose }); d.text("No", 500, 268, 26, C.rose);
    const side = yes ? -1 : 1; let x = 320, y = mix(24, 80, clamp(v / 0.3)); if (v > 0.45) { const k = clamp((v - 0.45) / 0.25); x = 320 + side * mix(82, 180, k); y = 146; } if (v > 0.7) y = mix(146, 232, clamp((v - 0.7) / 0.25)); if (v < 0.3 || v > 0.45) d.dot(x, y, 12, C.ink);
    if (words[0]) d.text(words.slice(0, 2).join(" · "), 320, 330, 20, C.dim, 420);
  },
  variable(d, g, t, { words }) {
    const samples = [["25", C.cyan], ['"Ravi"', C.green], ["98.6", C.amber], ["True", C.rose]]; const n = Math.floor(t / 1.7) % 4, v = (t / 1.7) % 1;
    d.box(214, 160, 212, 124, "#1c2f70", { line: C.indigo, width: 4 }); d.path([[214, 160], [184, 126]], C.indigo, 5); d.path([[426, 160], [456, 126]], C.indigo, 5);
    d.at(320, mix(20, 216, ease(v / 0.45)), 1 - ease((v - 0.86) / 0.14), () => { d.box(-62, -27, 124, 54, samples[n][1], { r: 14 }); d.text(samples[n][0], 0, 1, 28, C.dark, 110); });
    d.box(244, 262, 152, 40, C.ink, { r: 8 }); d.text(words[0] || "variable", 320, 282, 20, C.dark, 136);
  },
  list(d, g, t, { words }) {
    const items = [...words, "item", "item", "item"].slice(0, 5), on = Math.floor(t / 0.9) % 5;
    items.forEach((w, i) => { const x = 72 + i * 124, s = pop(t, i * 0.16); d.at(x, 160 - (i === on ? 8 : 0), s, () => { d.box(-54, -44, 108, 88, i === on ? "#2a47a8" : "#182a63", { line: i === on ? C.cyan : "#3b4f94", width: 3.5 }); d.text(w, 0, 0, 20, C.ink, 94); }); d.text(String(i), x, 232, 20, i === on ? C.cyan : C.dim); });
    d.at(72 + on * 124, 82 + 6 * Math.sin(t * 6), 1, () => d.arrow(0, -28, 0, 14, C.amber, 6));
  },
  machine(d, g, t, { words }) {
    const v = (t / 2.2) % 1; d.box(222, 92, 196, 156, "#1c2f70", { line: C.cyan, width: 4 }); d.gear(290, 164, 44, t * 1.6, C.indigo); d.gear(358, 184, 32, -t * 2.2 + 0.3, C.amber, 8); d.path([[30, 200], [222, 200]], "#334a94", 10); d.path([[418, 200], [612, 200]], "#334a94", 10);
    if (v < 0.45) { const x = mix(30, 236, v / 0.45); d.dot(x, 176, 18, C.cyan); d.text("x", x, 175, 22, C.dark); } if (v > 0.6) { const x = mix(404, 600, (v - 0.6) / 0.4); d.box(x - 20, 156, 40, 40, C.green, { r: 9 }); d.text("y", x, 175, 22, C.dark); }
    d.text("input", 116, 240, 20, C.dim); d.text("output", 524, 240, 20, C.dim); d.text(words[0] || "function", 320, 284, 24, C.ink, 300);
  },
  files(d, g, t, { words }) {
    d.box(400, 124, 170, 126, C.amber, { r: 12 }); d.box(400, 106, 74, 34, C.amber, { r: 9 });
    for (let i = 0; i < 3; i++) { const v = (t * 0.42 + i / 3) % 1; const x = mix(110, 486, ease(v)), y = 176 - Math.sin(v * Math.PI) * 96; g.globalAlpha = v > 0.88 ? (1 - v) / 0.12 : 1; d.at(x, y, 1, () => { d.box(-25, -33, 50, 66, C.ink, { r: 6 }); for (let k = 0; k < 4; k++) d.path([[-15, -18 + k * 12], [15, -18 + k * 12]], HUES[i], 4); }, (v - 0.5) * 0.7); g.globalAlpha = 1; }
    d.box(396, 156, 178, 98, "#f59e0b", { r: 12 }); d.box(48, 120, 124, 88, "#1c2f70", { line: C.cyan, width: 4 }); d.box(98, 208, 24, 18, C.dim, { r: 2 }); d.box(74, 226, 72, 8, C.dim, { r: 4 }); d.text(words[0] || "file", 485, 208, 22, C.dark, 160);
  },
  shield(d, g, t, { words }) {
    const hit = (t * 0.9) % 1; g.beginPath(); g.moveTo(320, 56); g.bezierCurveTo(360, 82, 396, 84, 412, 84); g.bezierCurveTo(414, 190, 376, 246, 320, 276); g.bezierCurveTo(264, 246, 226, 190, 228, 84); g.bezierCurveTo(244, 84, 280, 82, 320, 56); g.closePath(); g.fillStyle = "#1f3a8a"; g.fill(); g.strokeStyle = hit > 0.5 && hit < 0.7 ? C.ink : C.green; g.lineWidth = 6; g.stroke(); d.path([[280, 164], [310, 196], [366, 128]], C.green, 13);
    for (let i = 0; i < 2; i++) { const s = i ? 1 : -1, v = (t * 0.9 + i * 0.5) % 1, far = v < 0.5 ? mix(290, 118, v * 2) : mix(118, 220, (v - 0.5) * 2); g.globalAlpha = v < 0.5 ? 1 : 2 - v * 2; d.at(320 + s * far, 150 + i * 30 + (v > 0.5 ? (v - 0.5) * 120 : 0), 1, () => { d.dot(0, 0, 21, C.rose); d.path([[-8, -8], [8, 8]], C.ink, 5); d.path([[8, -8], [-8, 8]], C.ink, 5); }); g.globalAlpha = 1; }
    d.text(words[0] || "safe", 320, 318, 24, C.ink, 320);
  },
  speed(d, g, t, { words }) {
    const v = ease(t / 1.6) * 0.86 + 0.03 * Math.sin(t * 9); for (let i = 0; i < 24; i++) { const a = Math.PI * (0.85 + (i / 23) * 1.3); d.path([[320 + Math.cos(a) * 118, 196 + Math.sin(a) * 118], [320 + Math.cos(a) * 144, 196 + Math.sin(a) * 144]], i / 23 <= v ? (i < 9 ? C.green : i < 17 ? C.cyan : C.amber) : "#2a3f8a", 8); }
    const a = Math.PI * (0.85 + v * 1.3); d.path([[320, 196], [320 + Math.cos(a) * 98, 196 + Math.sin(a) * 98]], C.ink, 7); d.dot(320, 196, 14, C.rose); d.text(words.find((w) => /fast|speed|quick|fair|effic|second/i.test(w)) || words[0] || "speed", 320, 278, 28, C.cyan, 320); for (let i = 0; i < 4; i++) { const x = 640 - ((t * 320 + i * 170) % 700); d.path([[x, 48 + i * 86], [x + 60, 48 + i * 86]], "rgba(143,163,214,0.35)", 4); }
  },
  database(d, g, t, { words }) {
    for (let i = 2; i >= 0; i--) { const y = 96 + i * 54; g.fillStyle = ["#3b56b8", "#2c4499", "#22367c"][i]; g.beginPath(); g.ellipse(160, y + 40, 84, 24, 0, 0, Math.PI); g.lineTo(76, y); g.ellipse(160, y, 84, 24, 0, Math.PI, Math.PI * 2); g.lineTo(244, y + 40); g.fill(); g.beginPath(); g.ellipse(160, y, 84, 24, 0, 0, 7); g.fillStyle = i === Math.floor(t * 1.4) % 3 ? C.cyan : "#5a78dd"; g.fill(); }
    for (let r = 0; r < 5; r++) for (let c = 0; c < 3; c++) d.at(368 + c * 88, 92 + r * 44, pop(t, 0.25 + r * 0.2 + c * 0.06), () => { d.box(-41, -18, 82, 36, r ? (r === (Math.floor(t * 1.4) % 4) + 1 ? "#2a5a8f" : "#182a63") : C.indigo, { r: 6 }); if (r) d.path([[-24, 0], [10 + ((r * 7 + c * 5) % 3) * 8, 0]], C.dim, 5); else d.text(["id", "name", words[0] || "value"][c], 0, 1, 17, C.dark, 74); });
    d.arrow(258, 170, 312, 170, C.amber, 5);
  },
  tree(d, g, t, { words, topic }) {
    const kids = (words.length > 1 ? words : [...words, "part", "part", "part"]).slice(0, 4), gap = 560 / kids.length;
    kids.forEach((w, i) => { const x = 40 + gap * (i + 0.5), k = ease((t - 0.3 - i * 0.22) / 0.4); d.path([[320, 116], [320, mix(116, 162, clamp(k * 3))], [mix(320, x, clamp(k * 3 - 1)), 162]], C.dim, 3); if (k > 0.66) d.path([[x, 162], [x, 200]], C.dim, 3); d.at(x, 234 + 4 * Math.sin(t * 2 + i), pop(t, 0.6 + i * 0.22), () => { d.box(-gap / 2 + 8, -34, gap - 16, 68, "#182a63", { line: HUES[i], width: 4 }); d.text(w, 0, 1, 22, C.ink, gap - 30); }); });
    d.at(320, 82, pop(t, 0), () => { d.box(-130, -34, 260, 68, C.indigo, { r: 34 }); d.text(topic, 0, 1, 24, C.dark, 230); });
  },
  welcome(d, g, t, { topic }) {
    for (let i = 0; i < 7; i++) { const x = 68 + i * 84, y = 236 + 9 * Math.abs(Math.sin(t * 3 + i)); d.person(x, y, 1.15 * pop(t, i * 0.09), HUES[i % 5]); }
    d.box(150, 44, 340, 122, "#123d38", { r: 10, line: "#c98a4b", width: 8 }); d.at(320, 92, pop(t, 0.25), () => d.text("Welcome!", 0, 0, 40)); d.text(topic, 320, 138, 19, "#a7f3d0", 300);
  },
  question(d, g, t, { words }) {
    for (let i = 0; i < 3; i++) { const v = (t * 0.45 + i / 3) % 1; g.globalAlpha = 1 - v; d.dot(320, 160, 60 + v * 130, null, HUES[i]); g.globalAlpha = 1; }
    d.at(320, 160, pop(t, 0) * (1 + 0.04 * Math.sin(t * 4)), () => { d.dot(0, 0, 66, C.amber); d.text("?", 0, 4, 92, C.dark); }, 0.08 * Math.sin(t * 2.4));
    words.slice(0, 2).forEach((w, i) => d.at(i ? 540 : 100, 160, pop(t, 0.35 + i * 0.25), () => { d.box(-76, -26, 152, 52, "#182a63", { r: 26, line: HUES[i] }); d.text(w, 0, 1, 21, C.ink, 132); }));
  },
  spotlight(d, g, t, { words, topic }) {
    const list = words.length ? words : [topic], n = Math.floor(t / 1.1) % list.length, v = t % 1.1;
    g.save(); g.globalAlpha *= 0.22; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(320 + s * 300, 0); g.lineTo(320 - s * 40 + 90 * Math.sin(t), 330); g.lineTo(320 + s * 90 + 90 * Math.sin(t), 330); g.closePath(); g.fillStyle = HUES[n % 5]; g.fill(); } g.restore();
    d.at(320, 164, pop(v, 0, 0.35), () => d.text(list[n], 0, 0, 58, C.ink, 540)); d.path([[320 - 150 * ease(v / 0.5), 214], [320 + 150 * ease(v / 0.5), 214]], HUES[n % 5], 7);
    list.forEach((_, i) => d.dot(320 + (i - (list.length - 1) / 2) * 26, 290, 6, i === n ? C.cyan : "#33478c"));
  },
  people(d, g, t, { words }) {
    d.box(196, 40, 248, 116, "#1c2f70", { r: 10, line: C.cyan, width: 4 }); d.text(words[Math.floor(t / 1.6) % Math.max(1, words.length)] || "lesson", 320, 98, 34, C.ink, 214);
    d.person(150, 128, 1.7, C.indigo); d.path([[176, 118], [mix(196, 226, 0.5 + 0.5 * Math.sin(t * 2)), 92]], C.amber, 4);
    for (let i = 0; i < 8; i++) { const up = Math.sin(t * 1.4 + i * 2.1) > 0.75; const x = 86 + i * 67, y = 276 + (i % 2) * 22; d.person(x, y, 1.05, HUES[i % 5]); if (up) d.path([[x + 18, y - 4], [x + 25, y - 42]], "#e0a77c", 7); }
  },
  steps(d, g, t, { words, topic }) {
    const list = [...words, topic].slice(0, 4), w = 520 / list.length;
    list.forEach((name, i) => { const x = 60 + i * w, y = 262 - i * 52, k = ease((t - i * 0.4) / 0.45); d.box(x, 320 - (320 - y) * k, w - 10, (320 - y) * k, "#22377f", { r: 8, line: HUES[i], width: 3 }); if (k > 0.8) d.text(name, x + w / 2 - 5, y + 26, 20, C.ink, w - 26); });
    const p = (t * 0.7) % list.length, i = Math.floor(p), f = p - i; d.person(60 + (i + 0.5) * w + (f > 0.7 && i < list.length - 1 ? ((f - 0.7) / 0.3) * w : 0), 228 - i * 52 - (f > 0.7 && i < list.length - 1 ? ((f - 0.7) / 0.3) * 52 + 26 * Math.sin(((f - 0.7) / 0.3) * Math.PI) : 0), 1.05, C.amber);
  },
  code(d, g, t, { words }) {
    d.box(96, 42, 448, 276, "#0a1130", { r: 14, line: "#3b4f94", width: 3 }); [C.rose, C.amber, C.green].forEach((c, i) => d.dot(122 + i * 22, 64, 6.5, c));
    const lines = [["name = ", '"Ravi"'], [`${(words[0] || "value").toLowerCase().replace(/\W/g, "_")} = `, "10"], ["for i in ", "range(3):"], ["    print", "(name)"]];
    let left = Math.floor(t * 17) % 92;
    lines.forEach(([a, b], i) => { const shown = Math.min(left, a.length + b.length); left -= shown; g.font = '700 23px "Cascadia Code", Consolas, monospace'; g.textAlign = "left"; g.textBaseline = "middle"; g.fillStyle = C.ink; g.fillText(a.slice(0, shown), 152, 112 + i * 40); const wide = g.measureText(a).width; g.fillStyle = [C.green, C.amber, C.cyan, C.rose][i]; if (shown > a.length) g.fillText(b.slice(0, shown - a.length), 152 + wide, 112 + i * 40); g.fillStyle = "#41528f"; g.fillText(String(i + 1), 118, 112 + i * 40); if (shown > 0 && shown < a.length + b.length && t % 0.6 < 0.4) d.box(154 + g.measureText((a + b).slice(0, shown)).width, 100 + i * 40, 3, 24, C.cyan, { r: 1 }); });
    if (left > 4) { d.path([[118, 268], [522, 268]], "#26356f", 2); d.text("Ravi  Ravi  Ravi", 210, 292, 20, C.green, 300); }
  },
  devices(d, g, t, { words }) {
    d.box(196, 56, 248, 156, "#0f1c47", { line: C.cyan, width: 5 }); d.box(296, 212, 48, 22, C.dim, { r: 2 }); d.box(256, 232, 128, 9, C.dim, { r: 4 }); for (let i = 0; i < 6; i++) { const h = 20 + 66 * Math.abs(Math.sin(t * 1.6 + i)); d.box(220 + i * 35, 194 - h, 24, h, HUES[i % 5], { r: 4 }); }
    d.box(206, 262, 178, 46, "#22377f", { r: 8, line: "#3b4f94" }); for (let i = 0; i < 16; i++) d.box(216 + (i % 8) * 20.5, 269 + Math.floor(i / 8) * 18, 15, 12, Math.floor(t * 7) % 16 === (i * 7) % 16 ? C.amber : "#5a78dd", { r: 3 }); d.at(424 + 7 * Math.sin(t * 2), 286, 1, () => { d.box(-14, -22, 28, 44, C.ink, { r: 14 }); d.path([[0, -14], [0, -6]], C.dim, 3); });
    d.box(486, 104, 104, 60, "#22377f", { line: C.green }); const paper = (t * 30) % 52; d.box(504, 158, 68, paper, C.ink, { r: 2 }); d.box(66, 84, 66, 118, "#0f1c47", { r: 12, line: C.amber, width: 4 }); d.dot(99, 143, 15 + 4 * Math.sin(t * 5), C.rose); d.text(words[0] || "computer", 99, 236, 18, C.ink, 150);
  },
  cloud(d, g, t, { words }) {
    g.fillStyle = "#5a78dd"; for (const [x, y, r] of [[250, 120, 48], [312, 92, 62], [382, 116, 52], [320, 134, 52]]) d.dot(x, y + 4 * Math.sin(t * 1.4), r, "#5a78dd"); d.box(228, 120 + 4 * Math.sin(t * 1.4), 184, 48, "#5a78dd", { r: 24 }); d.text(words[0] || "cloud", 316, 122 + 4 * Math.sin(t * 1.4), 26, C.ink, 180);
    [130, 320, 510].forEach((x, i) => { d.box(x - 42, 262, 84, 54, "#0f1c47", { line: HUES[i], width: 3.5 }); for (let k = 0; k < 3; k++) { const v = (t * 0.6 + k / 3 + i * 0.13) % 1, up = i !== 1, y = up ? mix(256, 178, v) : mix(178, 256, v); g.globalAlpha = Math.sin(v * Math.PI); d.at(mix(x, 320, up ? v * 0.8 : 0.8 - v * 0.8), y, 1, () => d.box(-8, -6, 16, 12, HUES[i], { r: 3 })); g.globalAlpha = 1; } });
  },
  chart(d, g, t, { words }) {
    d.path([[110, 48], [110, 280], [552, 280]], C.dim, 4); const heights = [70, 110, 92, 150, 186], points = [];
    heights.forEach((h, i) => { const k = ease((t - i * 0.18) / 0.6), x = 138 + i * 82, live = h * k * (1 + 0.05 * Math.sin(t * 2 + i)); d.box(x, 278 - live, 54, live, HUES[i], { r: 7 }); points.push([x + 27, 262 - live]); });
    const seen = Math.min(5, 1 + Math.floor(t / 0.5)); if (seen > 1) d.path(points.slice(0, seen), C.ink, 4); points.slice(0, seen).forEach(([x, y]) => d.dot(x, y, 6, C.ink)); d.text(words.slice(0, 2).join(" · ") || "data", 330, 314, 21, C.ink, 400);
  },
  ideas(d, g, t, { words, topic }) {
    const list = (words.length ? words : [topic]).slice(0, 5);
    list.forEach((w, i) => { const a = (i / list.length) * Math.PI * 2 - Math.PI / 2 + Math.sin(t * 0.4) * 0.12, x = 320 + Math.cos(a) * 214, y = 178 + Math.sin(a) * 116, k = ease((t - 0.3 - i * 0.3) / 0.4); d.path([[320, 178], [mix(320, x, k), mix(178, y, k)]], HUES[i], 3); const v = (t * 0.6 + i * 0.2) % 1; if (k === 1) d.dot(mix(320, x, v), mix(178, y, v), 5, C.ink); d.at(x, y, pop(t, 0.6 + i * 0.3), () => { d.box(-72, -24, 144, 48, "#182a63", { r: 24, line: HUES[i], width: 3.5 }); d.text(w, 0, 1, 20, C.ink, 124); }); });
    d.at(320, 178, pop(t, 0) * (1 + 0.03 * Math.sin(t * 3)), () => { d.dot(0, 0, 52, C.amber); d.text(topic, 0, 0, 20, C.dark, 88); });
  },
};
export const SCENE_NAMES = Object.keys(SCENES);

export function createVisuals(canvas, { reducedMotion = false } = {}) {
  const g = canvas.getContext("2d");
  const d = tools(g);
  let scene = null;
  let old = null;
  let playing = false;
  let shown = false;
  let last = 0;
  let frame = 0;
  const recent = [];
  let beats = [];
  let beat = 0;
  let clear = false;            // black background, for the hologram
  const back = document.createElement("canvas");     // the still part of the background, drawn once per scene
  let backKey = "";
  let detail = 1;               // lower on a slow computer: fewer pixels and fewer pictures a second
  let late = 0;

  function start(text, topic, kind) {
    const fixed = { greet: "welcome", topic: "title", listen: "people", link: "spotlight", check: "question", close: "steps" }[kind];
    const name = fixed || sceneFor(text, recent);
    const words = fixed ? { link: ["Example", topic], close: ["Activities", "Questions"], check: ["Doubt?", "Ask!"] }[kind] || [topic] : keywords(text);
    recent.push(name);
    if (recent.length > 4) recent.shift();
    old = scene;
    scene = { name, topic, words, time: reducedMotion ? 2.5 : 0 };
    if (shown) draw();
    run();
  }

  function paint(item, alpha, shift) {
    g.save();
    g.globalAlpha = alpha;
    g.translate(shift, 0);
    SCENES[item.name](d, g, item.time, item);
    g.restore();
  }
  /* Place of the scene on the canvas: right of the teacher, or above on a phone. */
  function layout(w, h) {
    if (w / h < 1.2) return { k: w / W, x: 0, y: h * 0.1 };
    const k = Math.min((w * 0.62) / W, (h * 0.62) / H);
    return { k, x: w * 0.985 - k * W, y: h * 0.075 };
  }
  /* Coloured light and a floor grid. Each scene has its own colour. */
  function drawBack(w, h) {
    const hue = HUES[SCENE_NAMES.indexOf(scene?.name) % HUES.length] || C.cyan;
    const key = `${w}|${h}|${hue}`;
    if (key === backKey) return;
    backKey = key;
    [back.width, back.height] = [w, h];
    const b = back.getContext("2d");
    const glow = (x, y, r, color, alpha) => {
      const light = b.createRadialGradient(x, y, 0, x, y, r);
      light.addColorStop(0, color);
      light.addColorStop(1, "transparent");
      b.globalAlpha = alpha;
      b.fillStyle = light;
      b.fillRect(0, 0, w, h);
    };
    b.fillStyle = "#0a1236";
    b.fillRect(0, 0, w, h);
    glow(w * 0.68, h * 0.36, w * 0.55, "#2746b8", 0.75);
    glow(w * 0.95, h * 0.05, w * 0.42, hue, 0.3);
    glow(w * 0.12, h * 0.95, w * 0.4, "#0e7490", 0.55);
    const floor = h * 0.74;
    b.strokeStyle = "#7dd3fc";
    b.lineWidth = Math.max(1, w / 1200);
    for (let n = -14; n <= 14; n++) { b.globalAlpha = 0.13; b.beginPath(); b.moveTo(w / 2 + n * w * 0.045, floor); b.lineTo(w / 2 + n * w * 0.2, h); b.stroke(); }
    for (let n = 0; n < 7; n++) { b.globalAlpha = 0.05 + n * 0.025; const y = floor + (h - floor) * (n / 6) ** 1.8; b.beginPath(); b.moveTo(0, y); b.lineTo(w, y); b.stroke(); }
    b.globalAlpha = 1;
  }
  function draw() {
    const [cw, ch] = [canvas.clientWidth || W, canvas.clientHeight || H];
    // Sharp enough for a full screen, without drawing more than about a million pixels.
    const ratio = detail * Math.min(window.devicePixelRatio || 1, 1.5, Math.sqrt(1.1e6 / (cw * ch)));
    const [w, h] = [Math.round(cw * ratio), Math.round(ch * ratio)];
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    g.setTransform(1, 0, 0, 1, 0, 0);
    if (clear) { g.fillStyle = "#000"; g.fillRect(0, 0, w, h); }
    else { drawBack(w, h); g.drawImage(back, 0, 0); }
    if (!scene) return;
    const place = layout(w, h);
    g.setTransform(place.k, 0, 0, place.k, place.x, place.y);
    // The new scene slides in while the old one leaves, as a cut in a video.
    const enter = reducedMotion ? 1 : ease(scene.time / 0.45);
    if (old && enter < 1) paint(old, 1 - enter, -60 * enter);
    paint(scene, enter, 60 * (1 - enter));
  }
  new ResizeObserver(() => { if (shown) draw(); }).observe(canvas);
  function tick(now) {
    frame = 0;
    if (now - last >= 30 / detail ** 1.5) {
      late = now - last > 30 / detail ** 1.5 + 32 ? late + 1 : Math.max(0, late - 0.5);
      if (late > 8 && detail > 0.5) { detail = Math.max(0.5, detail * 0.8); late = 0; }
      const seconds = Math.min(0.1, (now - last) / 1000);
      last = now;
      scene.time += seconds;
      draw();
    }
    run();
  }
  function run() {
    if (!frame && playing && shown && scene && !reducedMotion) { frame = requestAnimationFrame(tick); }
  }

  return {
    get scene() { return scene?.name; },
    /* sentence and topic are the English originals, whatever language is spoken. */
    show({ sentence, topic, kind }) {
      beats = beatsOf(sentence).map((b) => ({ ...b, topic, kind }));
      beat = 0;
      if (beats.length) start(beats[0].text, topic, kind);
    },
    /* How much of the sentence is spoken (0 to 1): moves on to the next picture. */
    follow(part) {
      const next = beats.findLastIndex((b) => b.start <= part);
      if (next > beat) { beat = next; start(beats[beat].text, beats[beat].topic, beats[beat].kind); }
    },
    setClear(on) { clear = on; if (shown) draw(); },
    setPlaying(on) { if (on !== playing) { playing = on; last = performance.now(); run(); } },
    setShown(on) { shown = on; last = performance.now(); if (on) draw(); run(); },
    /* Jump to a moment of the scene: used by tests and still pictures. */
    drawAt(time) { if (scene) { scene.time = time; old = null; draw(); } },
    reset() { recent.length = 0; beats = []; scene = old = null; },
  };
}
