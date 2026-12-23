/* Home page: a signed-in visitor goes straight to the own dashboard. */
import { getUser, homeFor } from "/ui/core/js/auth.js";

const user = getUser();
if (user) {
  for (const link of document.querySelectorAll("[data-start]")) {
    link.href = homeFor(user.role);
    link.textContent = link.dataset.start;
  }
}
