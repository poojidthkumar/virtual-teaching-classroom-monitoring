# doubt-solving-ui

**Owner:** Nandha Kumar CM  
**Module:** M2 - Teacher & Student Dashboards  
**Tasks:** M2-N07

Doubt Solving screen (mic wave + STT text box). It opens inside the lesson video, beside the teacher.
While the teacher explains the answer only the buttons stay, so the board is free.

| File | What it does |
|---|---|
| `doubt.js` | The screen: Speak button, wave, text box, Ask; sends the doubt and gives the answer to the chat of M2-G07 |
| `listen.js` | Speech to text of the browser (English, Tamil, Telugu) and the level of the microphone for the wave |
| `doubt.css` | Look of the screen |

- The words appear in the text box, so the student can correct them before asking. Enter asks, Shift+Enter is a new line.
- Speech to text works in Chrome and Edge, needs internet, and the voice goes to the speech service of the browser
  company. LearnX stores only the text. In other browsers the Speak button is hidden and typing works.
- **Good words:** a rude message is not answered and not stored. The teacher asks for good words, the second time as a
  reminder, and the third time questions stop for two minutes while the lesson goes on. The words are in
  `backend/app/services/rude_words.txt` (English, Tamil, Telugu); in longer messages the AI decides, because a student
  can also report what somebody else said. The count is kept only while the page is open. Speech is checked only when the
  microphone is listening for a doubt, not all the time. A Tamil and a Telugu reader should check the list and the instructions in `manners.py`.
- On phones the wave moves without measuring, because only one program can use the microphone there.
- M5-N01 can replace `listen.js` with the speech module of the project.

Checked in headless Chrome with a test double for speech. The real speech service still has to be tried on a laptop with a microphone.

## Checklist
- [x] M2-N07 (Under Review)

Commit format: `M2-N07: short message`
