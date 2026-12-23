/*
 * Turns lesson text into mouth shapes and gestures for the 3D teacher.
 * Plain functions without drawing code, so they are easy to test.
 * The shapes follow the spelling of each word; timing comes from the player.
 */

/* Mouth shape: open 0..1, wide 0..1, round 0..1, press 0..1 (lips together), bite 0..1 (f, v) */
const shape = (open, wide = 0, round = 0, press = 0, bite = 0) => ({ open, wide, round, press, bite });
export const REST_MOUTH = shape(0);
const LETTERS = {
  a: shape(0.85, 0.25), e: shape(0.45, 0.6), i: shape(0.38, 0.75), y: shape(0.3, 0.7), o: shape(0.65, 0, 0.75), u: shape(0.32, 0, 0.95),
  w: shape(0.16, 0, 1), q: shape(0.2, 0, 0.8), r: shape(0.24, 0, 0.45),
  m: shape(0, 0, 0, 1), b: shape(0, 0, 0, 1), p: shape(0, 0, 0, 1),
  f: shape(0.12, 0.2, 0, 0, 1), v: shape(0.12, 0.2, 0, 0, 1),
  l: shape(0.32, 0.3), n: shape(0.2, 0.3), t: shape(0.2, 0.35), d: shape(0.22, 0.35), s: shape(0.13, 0.55), z: shape(0.13, 0.55), x: shape(0.15, 0.5),
  c: shape(0.24, 0.35), g: shape(0.28, 0.25), j: shape(0.22, 0.1, 0.5), k: shape(0.28, 0.3), h: shape(0.35, 0.25),
};
const PAIRS = {
  oo: shape(0.3, 0, 1), ou: shape(0.55, 0, 0.8), ow: shape(0.5, 0, 0.85), ee: shape(0.3, 0.9), ea: shape(0.35, 0.8), ai: shape(0.55, 0.5), ay: shape(0.5, 0.6),
  sh: shape(0.18, 0, 0.7), ch: shape(0.2, 0, 0.65), th: shape(0.22, 0.3), ph: shape(0.12, 0.2, 0, 0, 1), wh: shape(0.16, 0, 1),
};

export function mouthAt(text, position) {
  const i = Math.floor(position);
  const two = text.slice(i, i + 2).toLowerCase();
  const before = text.slice(i - 1, i + 1).toLowerCase();
  if (PAIRS[two]) return PAIRS[two];
  if (i > 0 && PAIRS[before]) return PAIRS[before];
  const letter = text.charAt(i).toLowerCase();
  if (letter >= "0" && letter <= "9") return LETTERS.e;
  // A silent "e" at the end of a word does not open the mouth again.
  if (letter === "e" && i > 1 && !/[a-z]/i.test(text.charAt(i + 1)) && /[a-z]/i.test(text.charAt(i - 2))) return shape(0.12, 0.2);
  return LETTERS[letter] || REST_MOUTH;
}

const NUMBERS = { one: 1, first: 1, single: 1, two: 2, second: 2, both: 2, pair: 2, three: 3, third: 3, four: 4, fourth: 4 };
const CALM = ["explain", "emphasis", "together", "explain", "slide"];

/* Pick a gesture that fits the sentence, else the next calm one. Returns { name, count }. */
export function gestureFor(sentence, turn = 0) {
  const text = sentence.toLowerCase();
  if (/^example \d/.test(text)) return { name: "slide" };
  if (/^(hello|hi|welcome|good morning|today)\b/.test(text)) return { name: "greet" };
  if (/\?["')\]]*$/.test(text)) return { name: "question" };
  // "first" and "one" are too common inside a sentence to count on every time.
  const number = /^(first|second|third|one|two|three|four)\b/.exec(text) || /\b(two|three|four|both)\b/.exec(text);
  if (number) return { name: "count", count: NUMBERS[number[1]] };
  if (/\b(not|never|cannot|can't|don't|doesn't|without|avoid)\b/.test(text)) return { name: "no" };
  if (/\b(important|must|remember|always|key|main|only)\b/.test(text)) return { name: "emphasis" };
  return { name: CALM[turn % CALM.length] };
}
