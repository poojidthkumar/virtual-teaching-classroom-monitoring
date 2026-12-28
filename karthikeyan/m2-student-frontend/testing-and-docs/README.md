# testing-and-docs

**Owner:** Karthikeyan G  
**Module:** M2 - Teacher & Student Dashboards  
**Tasks:** M2-K09, M2-K10

Student flow test, frontend setup + navigation guide

**Setup and all screens (M2-K10): [frontend-guide.md](frontend-guide.md)**

## M2-K09: Login -> Select Course -> Open Approved Lesson

Automatic: `backend/tests/test_student_flow.py`. By clicking in headless Chrome, 28-12-2026, with test accounts:

| Step | Expected | Result |
|---|---|---|
| Lesson link without login | Login page first; after the login the asked lesson opens | Pass |
| Wrong password | "Invalid email or password" | Pass |
| Login as student | My Dashboard with courses and progress | Pass |
| Enrol and open a course | The next lesson that is not finished opens | Pass |
| List of lessons | Only approved lessons; draft and rejected ones are missing | Pass |
| Address of a lesson without approval | Not available, also for voice, translation, completion and doubts | Pass |
| Play, stop, come back | Goes on at the same line | Pass |
| Leave the course | Its lessons are closed again | Pass |
| Teacher page as a student | Back to the student dashboard | Pass |

Pictures: `../evidence/M2-K09-step1.png` to `step3.png`.

## Checklist
- [x] M2-K09 (Under Review)
- [x] M2-K10 (Under Review)

Commit format: `M2-K09: short message`
