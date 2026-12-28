# ai-answer-bubble

**Owner:** Girishnath E  
**Module:** M2 - Teacher & Student Dashboards  
**Tasks:** M2-G07

AI Answer chat bubble with Replay and Resume

| File | What it does |
|---|---|
| `bubble.js` | `createAnswerChat()`: question, thinking dots, answer, **Replay answer** / **Stop voice**, **Resume lesson** |
| `bubble.css` | Look of the chat |
| `backend/app/services/doubts.py` | Prompt from the approved lesson, checks of the answer, language |
| `backend/app/api/doubts.py` | `POST /api/doubt/ask`, `GET /api/doubt/{id}/speech/{n}` |

- The teacher speaks the answer sentence by sentence, with moving lips; the spoken sentence is marked. Without the
  server voice the browser voice reads it. If the lesson voice is off, the answer is only shown until Replay is pressed.
- The doubt is stored before the AI is asked. If the AI cannot answer, the teacher still sees it as "Not answered"
  in Reports & Analytics. Reports show no student names.
- Limit: 30 doubts per student in one hour.
- Follow-up questions (M5-K04), the speed target (M5-K06) and doubts from a raised hand belong to Module 5.

Tests: `backend/tests/test_doubts.py`, and headless Chrome with a test AI and a test voice. Answers of the real AI still
have to be checked by a teacher.

## Checklist
- [x] M2-G07 (Under Review)

Commit format: `M2-G07: short message`
