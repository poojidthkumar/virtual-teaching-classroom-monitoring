/*
 * Notices that somebody speaks while the teacher explains (M2-K07).
 * Only the loudness of the microphone is used here: no words, no recording, nothing is sent.
 *
 *   const watch = createSpeechWatch({ onSpeech });
 *   watch.feed(level, now);      level 0..1, about 8 times a second while the lesson plays
 *   watch.rest(now, ms);         for this time nothing is reported
 *
 * The usual level is learned first, with the voice of the teacher in it, so the loudspeaker
 * and a fan are not taken for a student.
 */
const LEARN_MS = 3000;
const WINDOW = 14;            // about 1.7 seconds
const NEEDED = 9;             // loud ones of them: a cough or a door is shorter
const LOWEST = 0.15;

export function createSpeechWatch({ onSpeech }) {
  let usual = 0;
  let since = 0;              // when the current stretch of listening began
  let last = -Infinity;
  let quietUntil = 0;
  let loud = [];
  return {
    feed(level, now) {
      if (now - last > 1000) { since = now; loud = []; usual = level; }
      last = now;
      const learning = now - since < LEARN_MS;
      const isLoud = !learning && level > Math.max(LOWEST, usual * 1.8);
      usual += (level - usual) * (learning ? 0.15 : level > usual ? 0.02 : 0.004);
      loud.push(isLoud);
      if (loud.length > WINDOW) loud.shift();
      if (now < quietUntil || loud.filter(Boolean).length < NEEDED) return;
      loud = [];
      onSpeech();
    },
    rest(now, ms) { quietUntil = now + ms; loud = []; },
  };
}
