/*
 * The speaking teacher on the login page (M2-K01, review corrections). She explains
 * LearnX for the chosen role: teacher or student. The 3D code loads at the first mouse,
 * touch or key action, so the page opens fast, and only on wide screens.
 */
import { createIntro, readLanguage, saveLanguage } from "../home-ui/intro.js";

const $ = (id) => document.getElementById(id);
const FIRST_ACTIONS = ["pointermove", "pointerdown", "keydown"];
const intro = createIntro({ stage: $("login-stage"), map: $("login-map"), caption: $("login-caption"), button: $("login-listen") });
const select = $("login-language");
select.value = readLanguage();

let shown = "";
function show() {
  const role = document.querySelector('.lx-tab[aria-selected="true"]').dataset.role === "student" ? "student" : "teacher";
  if (shown === role + select.value) return;
  shown = role + select.value;
  intro.show(role, select.value).catch((err) => { shown = ""; console.info("Introduction not available:", err.message); });
}
select.addEventListener("change", () => { saveLanguage(select.value); show(); });
if ($("login-stage").offsetWidth) {              // hidden on small screens
  for (const tab of document.querySelectorAll(".lx-tab[data-role]")) new MutationObserver(show).observe(tab, { attributeFilter: ["aria-selected"] });
  show();
  const start = () => {
    for (const type of FIRST_ACTIONS) window.removeEventListener(type, start);
    intro.loadTeacher();
  };
  for (const type of FIRST_ACTIONS) window.addEventListener(type, start, { passive: true });
}
