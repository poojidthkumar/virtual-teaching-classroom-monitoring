/*
 * The virtual teacher on the login page (M2-K01). She introduces LearnX.
 * The 3D code loads at the first mouse, touch or key action, so the page opens fast,
 * and only on wide screens, where the stage is visible.
 */
const LINES = [
  "Hello! Welcome to LearnX.",
  "I explain your lessons in English, Tamil and Telugu.",
  "The AI writes a lesson for every topic in the syllabus.",
  "Your teacher checks every lesson before you see it.",
];
const MS_PER_LETTER = 70;
const PAUSE_MS = 2200;
const FIRST_ACTIONS = ["pointermove", "pointerdown", "keydown"];
const stage = document.getElementById("login-stage");
const bubble = document.getElementById("login-bubble");

function introduce(teacher) {
  let index = 0;
  const speak = () => {
    const line = LINES[index % LINES.length];
    const duration = line.length * MS_PER_LETTER;
    index += 1;
    bubble.textContent = line;
    teacher.setState("speaking");
    teacher.say(line, 0);
    setTimeout(() => teacher.setState("idle"), duration);
    setTimeout(speak, duration + PAUSE_MS);
  };
  speak();
}

async function start() {
  for (const type of FIRST_ACTIONS) window.removeEventListener(type, start);
  if (stage.offsetWidth === 0) return;      // hidden on small screens
  try {
    const { createTeacher } = await import("/ui/student/student-lesson-view/teacher3d.js");
    const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const teacher = createTeacher(document.getElementById("login-teacher"), { character: "female", reducedMotion });
    stage.classList.add("is-live");
    if (!reducedMotion) introduce(teacher);
  } catch (err) {
    console.info("3D teacher not available, showing the picture instead:", err.message);
  }
}
for (const type of FIRST_ACTIONS) window.addEventListener(type, start, { passive: true });
