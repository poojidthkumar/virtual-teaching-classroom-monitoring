/* Home page: three languages, sections that appear while scrolling, and the speaking teacher.
 * A signed-in visitor goes straight to the own dashboard. */
import { getUser, homeFor } from "/ui/core/js/auth.js";
import { createHero } from "./hero.js";
import { createIntro, readLanguage, saveLanguage } from "./intro.js";

/* The English texts are in index.html. A Tamil and a Telugu reader should check the others. */
const TEXTS = {
  ta: {
    signin: "உள்நுழைக", dashboard: "என் dashboard", start: "ஆரம்பிக்கலாம்",
    title: "உங்க class-அ ஒரு hologram எடுக்கும்.",
    lead: "உங்க syllabus-ல இருக்குற ஒவ்வொரு topic-ஐயும் virtual teacher நகரும் படங்களோட சொல்லித் தருவாங்க. உங்க ஆசிரியர் approve பண்ண பாடம் மட்டும் தான் வரும்.",
    meet: "Teacher சொல்றத கேளுங்க", student: "நான் மாணவர்", teacher: "நான் ஆசிரியர்",
    asStudent: "மாணவராக உள்நுழைக", asTeacher: "ஆசிரியராக உள்நுழைக",
    steps: "Syllabus-ல இருந்து class வரைக்கும்",
    s1: "Syllabus upload", s1p: "PDF, Word இல்ல text. Unit, topic எல்லாம் LearnX பிரிச்சு குடுக்கும்.",
    s2: "AI பாடம் எழுதும்", s2p: "விளக்கம், தினசரி உதாரணம், activity, quiz எல்லாம் இருக்கும்.",
    s3: "ஆசிரியர் approve பண்ணுவாங்க", s3p: "ஆசிரியர் பாக்காம எந்த பாடமும் மாணவர்க்கு போகாது.",
    s4: "Class ஆரம்பம்", s4p: "Laptop, phone ரெண்டுலயும். 42-inch fan-க்கு hologram mode இருக்கு.",
  },
  te: {
    signin: "సైన్ ఇన్", dashboard: "నా dashboard", start: "మొదలుపెట్టండి",
    title: "మీ తరగతిని ఒక hologram బోధిస్తుంది.",
    lead: "మీ syllabus లోని ప్రతి అంశాన్ని virtual teacher కదిలే బొమ్మలతో వివరిస్తారు. ముందుగా మీ ఉపాధ్యాయులు ప్రతి పాఠాన్ని ఆమోదిస్తారు.",
    meet: "Teacher చెప్పేది వినండి", student: "నేను విద్యార్థిని", teacher: "నేను ఉపాధ్యాయుడిని",
    asStudent: "విద్యార్థిగా సైన్ ఇన్", asTeacher: "ఉపాధ్యాయుడిగా సైన్ ఇన్",
    steps: "Syllabus నుండి తరగతి వరకు",
    s1: "Syllabus upload", s1p: "PDF, Word లేదా text. LearnX యూనిట్లు, అంశాలు గుర్తిస్తుంది.",
    s2: "AI పాఠాలు రాస్తుంది", s2p: "వివరణ, రోజువారీ ఉదాహరణలు, activities, quiz.",
    s3: "ఉపాధ్యాయులు ఆమోదిస్తారు", s3p: "ఉపాధ్యాయులు చూడకుండా ఏ పాఠం విద్యార్థికి చేరదు.",
    s4: "తరగతి మొదలు", s4p: "Laptop లేదా phone లో. 42-inch fan కోసం hologram mode ఉంది.",
  },
};
TEXTS.en = { dashboard: "Open my dashboard", asStudent: "Sign in as a student", asTeacher: "Sign in as a teacher" };
for (const el of document.querySelectorAll("[data-t]")) TEXTS.en[el.dataset.t] = el.textContent;

const $ = (id) => document.getElementById(id);
const user = getUser();
const intro = createIntro({ stage: $("stage"), map: $("map"), caption: $("caption"), button: $("listen") });
const hero = createHero($("hero"));
let language = readLanguage();
let role = "student";

function show() {
  const words = TEXTS[language];
  document.documentElement.lang = language;
  for (const el of document.querySelectorAll("[data-t]")) el.textContent = words[el.dataset.t];
  for (const b of document.querySelectorAll("[data-lang]")) b.setAttribute("aria-pressed", String(b.dataset.lang === language));
  for (const b of document.querySelectorAll("[data-role]")) b.setAttribute("aria-pressed", String(b.dataset.role === role));
  $("role-link").textContent = role === "student" ? words.asStudent : words.asTeacher;
  $("role-link").href = `/ui/student/login-ui/?role=${role}`;
  if (user) {
    for (const link of [...document.querySelectorAll("[data-start]"), $("role-link")]) {
      link.href = homeFor(user.role);
      link.textContent = words.dashboard;
    }
  }
  hero.setLanguage(language);
  intro.show(role, language).catch((err) => { $("caption").textContent = err.message; });
}
for (const b of document.querySelectorAll("[data-lang]")) b.addEventListener("click", () => { language = b.dataset.lang; saveLanguage(language); show(); });
for (const b of document.querySelectorAll("[data-role]")) b.addEventListener("click", () => { role = b.dataset.role; show(); });
show();

/* Sections appear when they are scrolled into view. Without this script everything is visible. */
document.documentElement.classList.add("can-reveal");
const watch = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target } of entries) {
    if (!isIntersecting) continue;
    target.classList.add("is-in");
    watch.unobserve(target);
    if (target === $("stage")) intro.loadTeacher();
  }
}, { threshold: 0.18 });
for (const el of document.querySelectorAll("[data-reveal]")) watch.observe(el);

/* She starts to explain when most of her stage is on the screen, and stops when it is gone. */
new IntersectionObserver(([entry]) => { if (entry.isIntersecting) intro.enter(); else intro.leave(); }, { threshold: 0.5 }).observe($("stage"));
