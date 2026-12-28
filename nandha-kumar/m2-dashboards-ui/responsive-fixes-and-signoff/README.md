# responsive-fixes-and-signoff

**Owner:** Nandha Kumar CM  
**Module:** M2 - Teacher & Student Dashboards  
**Tasks:** M2-N09, M2-N10

Mobile/tablet CSS fixes, M2 walkthrough

## M2-N09: phone and tablet

Checked 28-12-2026 in headless Chrome (not on real phones): 17 screens at 320, 360, 600, 768, 1024 and 1366 px, the lesson
video at 14 sizes, and the whole flow (new user, new course, AI lessons, publish, lesson, doubt, quiz, reports) at 360 px.
Measured: nothing wider than the screen, no cut titles or buttons, controls at least 32 px high, text at least 11.5 px.

| Found | Fixed in |
|---|---|
| Phone held sideways: the doubt card and the player buttons were cut, the words were behind the buttons | `student-lesson-view/lesson.css` |
| Tablet: words of the video behind the buttons | `student-lesson-view/lesson.css` |
| Review filter and event filters too small for a finger | `review.css`, `monitoring.css` |
| Long lesson title cut at 320 px | `student-dashboard` styles |
| Home page a little wider than the screen | `home-ui/home.css` |

Wide tables (accounts, database, logbook) scroll sideways inside their card.

## M2-N10: walkthrough with the Project Guide (to be filled in on the day)

| # | Show | OK / change |
|---|---|---|
| 1 | Admin: make a teacher and a student account, Devices & AI | |
| 2 | Teacher: new course, upload the syllabus, choose topics | |
| 3 | AI writes the lessons; review, change and publish one | |
| 4 | Student: enrol, open the lesson, video in Tamil, boy and girl teacher | |
| 5 | Ask a Doubt by voice; Explain it simpler; speaking without raising a hand | |
| 6 | Timer: next lesson, then the quiz | |
| 7 | Live Monitoring (demo detections until Module 4), then Reports with PDF | |
| 8 | The same on a phone | |

Before it: test the real AI, voice and microphone on the laptop, and click once on the page so the browser allows sound.

Guide: ____________________  Date: ____________  Signature: ____________________

## Checklist
- [x] M2-N09 (Under Review)
- [ ] M2-N10

Commit format: `M2-N09: short message`
