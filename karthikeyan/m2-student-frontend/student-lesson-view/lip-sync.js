/*
 * Lip movement from the real sound of the teacher (M2-K05). The word times say which letters are
 * spoken now, and the loudness of the sound says how far the mouth opens, so it closes in every pause.
 *
 *   const lips = createLips(bytes, marks);          bytes: the MP3 as Uint8Array
 *   lips.at(audio.currentTime * 1000, text)         { char, level 0..1 }, or null while the sound is being read
 *   teacher.followVoice(() => lips.at(...));        asked for every picture
 */
const STEP_MS = 20;
const LEAD_MS = 50;                 // the mouth opens a little before the sound is heard
const LETTER_MS = 95;               // a longer time for a word is a pause after it

/* Loudness for every 20 ms, 1 = a loud part of this sentence. */
export function loudness(samples, rate) {
  const size = Math.round((rate * STEP_MS) / 1000);
  const levels = [];
  for (let from = 0; from < samples.length; from += size) {
    let sum = 0;
    const to = Math.min(samples.length, from + size);
    for (let i = from; i < to; i++) sum += samples[i] * samples[i];
    levels.push(Math.sqrt(sum / (to - from)));
  }
  const loud = [...levels].sort((a, b) => a - b)[Math.floor(levels.length * 0.92)] || 1;
  return levels.map((level) => Math.min(1, level / loud));
}

/* Place in the text at a time: inside a word it moves as fast as this word is spoken. */
export function placeAt(ms, marks, text, length) {
  const n = marks.findLastIndex(([start]) => start <= ms);
  if (n < 0) return 0;
  const [start, char] = marks[n];
  const [end, nextChar] = marks[n + 1] || [length, text.length];
  const letters = text.slice(char, nextChar).trimEnd().length || 1;
  const time = Math.max(1, Math.min(end - start, letters * LETTER_MS + 60));
  return char + Math.min(0.999, (ms - start) / time) * letters;
}

export function createLips(bytes, marks) {
  let levels = null;
  let length = 0;
  const Reader = globalThis.OfflineAudioContext;       // reads the sound also before the first click on the page
  if (Reader) {
    new Reader(1, 1, 24000).decodeAudioData(bytes.slice().buffer).then((sound) => {
      length = sound.duration * 1000;
      levels = loudness(sound.getChannelData(0), sound.sampleRate);
    }).catch(() => {});            // then the lips follow the words only
  }
  return {
    at(now, text) {
      if (!levels) return null;
      const ms = now + LEAD_MS;
      return { char: placeAt(ms, marks, text, length), level: levels[Math.min(levels.length - 1, Math.floor(ms / STEP_MS))] || 0 };
    },
  };
}
