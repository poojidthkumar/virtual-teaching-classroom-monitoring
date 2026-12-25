/* Cover of a course: the teacher's own picture, or one of the templates in learnx.css. */
import { escapeHtml } from "./layout.js";

export const TEMPLATES = {
  indigo: "Indigo", ocean: "Ocean", forest: "Forest", sunset: "Sunset", berry: "Berry", circuit: "Circuit", notebook: "Notebook", maths: "Maths",
};
export function coverHtml({ theme, cover }) {
  return `<div class="lx-cover" data-theme="${escapeHtml(theme)}">${cover ? `<img src="${escapeHtml(cover)}" alt="">` : ""}</div>`;
}
