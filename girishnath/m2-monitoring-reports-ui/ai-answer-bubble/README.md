# ai-answer-bubble

**Owner:** Girishnath E  
**Module:** M2 - Teacher & Student Dashboards  
**Tasks:** M2-G07

AI Answer chat bubble with Replay and Resume

| File | What it does |
|---|---|
| `bubble.js` | `createAnswerChat()`: bubbles, thinking dots, and the answer sentence by sentence: Pause, Ask more, **Replay answer**, **Explain it simpler** |
| `bubble.css` | Look of the bubbles and buttons |
| `backend/app/services/doubts.py` | Prompt from the approved lesson, checks of the answer, language |
| `backend/app/api/doubts.py` | `POST /api/doubt/ask`, `GET /api/doubt/{id}/speech/{n}` |

- The AI answers in steps, each with its meaning in English. The lesson page uses the meaning to choose the picture and the
  gesture, so a Tamil or Telugu answer is taught on the board like the lesson.
- Voice of the server, then of the browser. Without a voice, or with the lesson voice off, the words go on in reading speed.
- Speech to text can write English words in Tamil letters. The AI gives the doubt back with English words in English letters
  for the screen; the text of the student is stored unchanged.
- "Explain it simpler" and the next doubt send the last question and answer (`previous_id`), so "why?" makes sense.
- The doubt is stored before the AI is asked. If the AI cannot answer, the teacher still sees it as "Not answered"
  in Reports & Analytics. Reports show no student names.
- No limit on the number of doubts (only 10 in one minute, against a stuck key). The free AI plan has its own limit for a
  minute and a day: a short one is waited for (up to 40 seconds), after that the student is asked to try again later.
- The AI does not always keep the asked JSON format. A cut or plain text answer is used too, and it is asked up to three times.
- A longer history of doubts (M5-K04), the speed target (M5-K06) and doubts from a raised hand belong to Module 5.

Tests: `backend/tests/test_doubts.py`, and headless Chrome with a test AI and a test voice. Answers of the real AI still
have to be checked by a teacher.

## Checklist
- [x] M2-G07 (Under Review)

Commit format: `M2-G07: short message`
