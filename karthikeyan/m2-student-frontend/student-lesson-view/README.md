# Student Lesson View (M2-K05 to M2-K08)

URL: `/ui/student/student-lesson-view/?course=1&lesson=5` (Student only). Without a lesson it
opens the first unfinished one; without a course it continues from the student dashboard.

| File | Task | Purpose |
|---|---|---|
| `teacher3d.js`, `vendor/` | M2-K05 | 3D virtual teacher (Three.js, bundled in the repository, works offline) |
| `photo-teacher.js` | M2-K05 | The photo teacher: a still photo shown as a 3D hologram |
| `speech.js` | M2-K05 | Mouth shapes from the words, and a gesture that fits each sentence |
| `img/` | M2-K05 | Still pictures of the teachers, shown first and on computers without WebGL |
| `voice.js` | M2-K08 | Fetches the teacher's voice before it is needed |
| `index.html`, `lesson.css`, `lesson.js` | M2-K05, M2-K06 | Page, lesson outline and live transcript |
| `device-status.js` | M2-K07 | Mic / Cam badges, automatic start with the video, live view |
| `quiz-room.js` | review 3 | Quiz in the full window with a timer |
| `video-player.js` | M2-K05, M2-K08 | Pop-up video player: large player, mini player, full screen, time bar, captions |
| `visuals.js` | M2-K05 | 25 animated scenes shown beside the teacher in the video |
| `player.js` | M2-K08 | Playback state: play, pause, seek, speed, voice |

## How it works

- **Data:** `GET /api/student/courses/{id}/lessons` for the outline and
  `GET /api/student/lessons/{id}` for the content. Only approved lessons of enrolled courses are returned.
- **Playback:** the lesson is taught like a class: greeting, topic, explanation, examples, a doubt check and
  a summary. The server makes the voice for each sentence (`GET .../speech/{index}`) and stores it. If that fails, the
  browser's own voice reads; without any voice, a timer moves the transcript at reading speed. Prev and Next change the lesson.
  Space plays and pauses. The end of the script marks the lesson as completed.
- **Video player:** Play opens the lesson as a pop-up video. Beside the teacher, an
  animated picture fits the sentence being explained. The time bar shows the sections, and a finish screen offers replay, the quiz
  and the next lesson. The mini player keeps playing while the student reads the page. It is drawn
  live, so there is no video file; times are for normal reading speed.
  Keys: Space or K play, Left / Right sentence, F full screen, C captions, M voice, I mini player, Esc close.
- **Background and words:** in the pop-up player the animated picture fills the background and the teacher stands in
  front of it on the left (on phones the picture is above). The sentence is shown on the background; each word lights up
  when it is spoken, and important words get a yellow marker. On a slow computer the picture lowers its own detail.
- **3D Hologram, Boy or Girl teacher:** the buttons on the page and in the player change the 3D character and the voice
  together, also while speaking. The hologram is shown first and uses the male voice; the student's choice is remembered.
  These three are drawn characters with the same lips and gestures.
- **Photo teacher:** a fourth choice shows a still photo as a 3D hologram that turns slowly. The face is never animated,
  so the voice and the words on the screen teach the lesson. If the photo cannot be loaded, the drawn hologram is shown.
- **Animated pictures:** the scene is chosen from words in the approved English sentence and changes inside a long
  sentence. The same scene never comes twice in a row. Without a match, a map of the main words is shown. They are
  general illustrations drawn in the browser, not recorded or AI-generated videos.
- **Tamil and Telugu:** `GET /api/student/lessons/{id}/translation?language=ta|te` gives the translated script, stored in
  `lesson_translations`, so it is made once per lesson. Approving a lesson puts both languages into a queue
  (`backend/app/services/translation_queue.py`). A lesson a student asks for goes to the front, and a restarted server
  prepares everything that is missing. Until a language is ready the lesson goes on in the present one and changes by itself.
- **Free AI limits:** when `LLM_MODEL` reaches its limit, the models of `LLM_FALLBACK_MODELS` are used. When all of them have
  reached it, lesson writing and translation wait and go on later; nothing is lost.
  The page marks it as an AI translation, because the teacher approved the English text only.
- **Hologram mode:** full screen, the teacher with orbit lights, the picture and the words on pure black. V hides the
  picture and the words, so only the teacher is left. The 42-inch hologram fan shows
  black as empty air. Space plays or pauses, Esc exits.
- **Ask a Doubt:** everything happens inside the video. The lesson pauses, the teacher listens, and the student speaks or
  types. The answer is taught like the lesson: words on the board, pictures, gestures, voice and lips. Then the teacher asks
  if it is clear: Replay answer, Explain it simpler, a next doubt, or Resume lesson from the same line. `lesson.js` sends
  `lx:ask-doubt` with functions for the board and the teacher; M2-N07 (screen) and M2-G07 (answer) fill the panel.
- **Speaking without raising a hand:** while the lesson plays with the microphone on, `class-listener.js` notices a voice by its
  loudness only (no words, no recording). The teacher stops, asks for the doubt, asks to raise the hand next time, and
  listens for 8 seconds. Without a doubt the lesson goes on by itself. After two times without a doubt only a note appears.
  A soft voice under a loud loudspeaker is not noticed: use headphones or a lower volume. Turning the mic badge off stops it.
  `H` or the ✋ button raises the hand. Hand and speech detection for a whole classroom is Module 4.
- **Mic / Cam badges:** "On" only while the browser receives that device. Nothing is recorded or sent.

## No sound?

1. In `backend/`, run `python -m app.services.speech`. It tries all six voices and prints `OK`, or `FAIL` with the cause.
2. "Not installed": run `pip install -r requirements.txt` and restart the server.
3. All `OK` but the page is silent: press Ctrl+F5, then check that the Chrome tab and the Windows volume mixer are not muted.

The page shows a note when the voice service does not answer and the browser's own voice, or only captions, are used.

## Spoken Tamil

The fixed phrases and the translation prompt use spoken Tamil (pechu thamizh). When an answer has book endings such as
"-கிறது" or "உள்ளது", the AI is asked once more. Raising `PROMPT_VERSIONS["ta"]` in `backend/app/services/translation.py`
makes every stored Tamil lesson new the next time it is opened. The result still comes from an AI, so a Tamil reader should check it.

## Start, timer and quiz (review corrections, 24-12-2026)

- The topics stand on the left and the video on the right. "Swap" changes the sides, "Topics" hides the list; both choices are kept in the browser.
- The start screen shows the LearnX mark with "Begin lesson", or "Continue from 0:42" and "Begin again". The place is stored on
  the server (`lesson_positions`). The doubt panel has the same choice: Resume lesson or Begin again.
- The video shows the time left. With a lesson timer (5 to 30 minutes, or an own time) it counts down while the teacher speaks.
- Without a timer the quiz is offered after the lesson. With a timer the next lesson follows in the same video, without a stop.
  When the time is over (or after the last lesson) the sentence is finished and one quiz about all these lessons opens, at most 20 questions. In hologram mode the class stays on the fan.

## Recap, references and photo teacher (review corrections, 25-12-2026)

- "1 min recap" speaks the most important approved sentences of the lesson again, up to about one minute, in the chosen
  language (`backend/app/services/recap.py`). It uses no AI and does not mark the lesson as completed. It covers one lesson, not a whole unit.
- References of the teacher are shown as links. Only official websites are accepted (`backend/app/services/official_sites.py`).
- The photo teacher speaks, shows the pictures and lights the words like the others. The photo of a real person is not animated; the words on the screen follow the voice. "Boy" is the cartoon teacher with moving lips and arms.

## Every word is spoken

- The Tamil and Telugu voices skip an English word that is joined to an Indian ending: "Python-ல" was heard as "ல". `speakable()`
  in `backend/app/services/speech.py` puts a space between them for the voice only; the screen keeps the normal spelling.
- Code symbols are spoken as words (`#` hash, `*args` star args, `>=` greater than or equal to). Older scripts had lost
  symbols; they come back when only symbols differ from the lesson.
- A failed or slow line is asked for again. In a language without a browser voice the player waits for it (up to 25 seconds)
  instead of passing over it in silence.

## Limits in this module

- The teacher is a cartoon character made from simple shapes. The final avatar model and rig are M3-G02.
  To change the look, edit `COLORS` and the Head section in `teacher3d.js`, then save new pictures in `img/`.
- With the server voice the lips follow the real sound (`lip-sync.js`): the word times choose the letters, and the loudness
  says how far the mouth opens. With the browser voice, or without a voice, they follow the spelling at average speed.
  Lip sync for the hologram avatar video is M3-G04.
- The server voice uses `edge-tts`, an unofficial client of the Microsoft Edge voice service. It needs internet on the
  server and can stop working if Microsoft changes the service; the browser voice is the fallback. The final voice engine is M5-N02.
- Voice and translation were tested with test doubles, not with the real services. A Tamil and a Telugu reader should
  check the fixed classroom phrases (`backend/app/services/teaching.py`) and real translations.
- Follow-up questions to an answer come with Module 5.
- Hologram mode was checked on a normal screen only; the real fan test is M3-N04.

## Checked (23-12-2026, headless Chrome with a test voice)

- Lesson page, pop-up player, keyboard, 360 px width, no voice, no WebGL, unapproved lesson blocked: all checks passed.
- Languages and teachers: English to Tamil, Tamil to Telugu and Boy to Girl show the new text or teacher in under
  0.05 s when the sentence is already loaded; the voice was heard after about 0.34 s on the slow test computer.
- Lighthouse on opening: performance 98, accessibility 100, best practices 100.

Implemented by Poojidth Kumar S (guide approved).

## Review 3 (26-12-2026)

- The light cone, the rings and the dust around the teacher are removed, also in hologram mode and in the pictures.
- **Camera and microphone** start with the video and stop three seconds after it. The browser asks the student the first time.
  The live view shows the camera and the level of the microphone. Nothing is recorded or sent (SRS NFR-04, DR-04). A device
  the student switches off stays off. They do not start in hologram mode.
- **Quiz:** after the video "Take the quiz" opens the full window: 60 seconds per question, copying and printing off, answers
  shown only at the end. Leaving the window covers the questions and is counted; the third time hands the quiz in.
- Limits: a web page cannot lock a computer. It cannot stop a screenshot, a second phone or the browser's developer tools,
  and iPhones have no full screen for pages (the quiz still fills the window). The result is not stored.
