# Student Lesson View (M2-K05 to M2-K08)

URL: `/ui/student/student-lesson-view/?course=1&lesson=5` (Student only). Without a lesson it
opens the first unfinished one; without a course it continues from the student dashboard.

| File | Task | Purpose |
|---|---|---|
| `teacher3d.js`, `vendor/` | M2-K05 | 3D virtual teacher (Three.js, bundled in the repository, works offline) |
| `speech.js` | M2-K05 | Mouth shapes from the words, and a gesture that fits each sentence |
| `img/teacher-poster.webp` | M2-K05 | Still picture shown first, and on computers without WebGL |
| `index.html`, `lesson.css`, `lesson.js` | M2-K05, M2-K06 | Page, lesson outline and live transcript |
| `device-status.js` | M2-K07 | Mic / Cam badges |
| `video-player.js` | M2-K05, M2-K08 | Pop-up video player: large player, mini player, full screen, time bar, captions |
| `visuals.js` | M2-K05 | 16 animated scenes shown beside the teacher in the video |
| `player.js` | M2-K08 | Playback state: play, pause, seek, speed, voice |

## How it works

- **Data:** `GET /api/student/courses/{id}/lessons` for the outline and
  `GET /api/student/lessons/{id}` for the content. Only approved lessons of enrolled courses are returned.
- **Playback:** the spoken script is split into sentences. The browser's speech voice reads them;
  without a voice, a timer moves the transcript at reading speed. Prev and Next change the lesson.
  Space plays and pauses. The end of the script marks the lesson as completed.
- **Video player:** Play opens the lesson as a pop-up video. Beside the teacher, an
  animated picture fits the sentence being explained. The time bar shows the sections, and a finish screen offers replay, the quiz
  and the next lesson. The mini player keeps playing while the student reads the page. It is drawn
  live, so there is no video file; times are for normal reading speed.
  Keys: Space or K play, Left / Right sentence, F full screen, C captions, M voice, I mini player, Esc close.
- **Animated pictures:** the scene (CPU, memory, server, loop, decision, function and others) is chosen from
  words in the approved English sentence. Without a match, a map of the main words is shown. They are
  general illustrations drawn in the browser, not recorded or AI-generated videos.
- **Tamil and Telugu:** `GET /api/student/lessons/{id}/translation?language=ta|te` translates the approved script
  sentence by sentence with the LLM and stores it in `lesson_translations`, so it is made once per lesson.
  The page marks it as an AI translation, because the teacher approved the English text only.
- **Hologram mode:** full screen, only the teacher on pure black. The 42-inch hologram fan shows
  black as empty air. Space plays or pauses, Esc exits.
- **Ask a Doubt:** pauses the lesson, shows the sentence where it stopped, and sends the
  `lx:ask-doubt` event (`lessonId`, `sentence`, `container`). The answer chat bubble (M2-G07) plugs in there.
- **Mic / Cam badges:** "On" only while the browser receives that device. Nothing is recorded or sent.

## Limits in this module

- The teacher is a cartoon character made from simple shapes. The final avatar model and rig are M3-G02.
  To change the look, edit `COLORS` and the Head section in `teacher3d.js`, then save a new `img/teacher-poster.webp`.
- Lip movement follows the spelling of each word, timed by the player. With a voice that reports each
  word it stays in step with the sound; otherwise it runs at average speaking speed. Lip sync from the
  real audio is M3-G04.
- The voice depends on the browser and computer. Tamil and Telugu need a browser that has those voices, such as
  Microsoft Edge with internet. Without one the lesson plays with captions and says so.
- Translations were tested with a fake LLM; a Tamil and a Telugu reader should check real ones. The final voice comes in Modules 3 and 5.
- AI answers to doubts come with M2-G07 and Module 5.
- Hologram mode was checked on a normal screen only; the real fan test is M3-N04.

## Checked (23-12-2026, headless Chrome)

- Continue, play, pause, Space, speed, sections, Ask a Doubt and resume, Mic / Cam, completion,
  quiz check, Prev / Next, Back button, hologram mode, unapproved lesson blocked, no-WebGL picture,
  reduced motion, 360 px width.
- Voice path with a test speech engine only, because the test computer has no speech voice.
- Lighthouse (slow 4G, 4x CPU slowdown): 100 for performance, accessibility and best practices on opening.
- While the pop-up video plays with no graphics card: 30 frames a second, 24% long tasks. With a 4x slower
  processor as well: 20 frames a second at a lower resolution, 45% long tasks, about 0.06 s input delay.
- Video player: 22 of 22 checks (open, hide controls, keys, captions, time bar, full screen, mini player,
  finish screen, next lesson, Ask a Doubt, phone width).
- Languages: 12 of 12 checks (voice choice, captions, remembered language, missing voice, failed translation).

Implemented by Poojidth Kumar S (guide approved).
