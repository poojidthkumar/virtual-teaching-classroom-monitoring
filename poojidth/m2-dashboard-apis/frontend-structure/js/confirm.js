/*
 * Security question before an action that is hard to undo (publish, regenerate, remove).
 *   if (await askConfirm({ title, text, word: "PUBLISH", action: "Publish" })) { ... }
 * The action button works only after the word is typed. Esc and Cancel answer "no".
 */
export function askConfirm({ title, text, word, action, danger = false }) {
  const box = document.createElement("dialog");
  box.className = "lx-confirm";
  box.setAttribute("aria-labelledby", "lx-confirm-title");
  box.innerHTML = `
    <form method="dialog">
      <h2 id="lx-confirm-title"></h2>
      <p class="lx-regular"></p>
      <label class="lx-label" for="lx-confirm-word">Security question: type <b></b> to continue</label>
      <input class="lx-input" id="lx-confirm-word" autocomplete="off" autocapitalize="characters" spellcheck="false">
      <div class="lx-row">
        <button class="lx-btn lx-btn-secondary" type="button">Cancel</button>
        <button class="lx-btn ${danger ? "lx-btn-danger" : "lx-btn-primary"}" type="submit" disabled></button>
      </div>
    </form>`;
  box.querySelector("h2").textContent = title;
  box.querySelector("p").textContent = text;
  box.querySelector("label b").textContent = word;
  const input = box.querySelector("input");
  const [cancel, submit] = box.querySelectorAll("button");
  submit.textContent = action;
  const matches = () => input.value.trim().toUpperCase() === word;
  input.addEventListener("input", () => { submit.disabled = !matches(); });
  document.body.append(box);
  box.showModal();
  input.focus();
  return new Promise((answer) => {
    cancel.addEventListener("click", () => box.close("no"));
    box.querySelector("form").addEventListener("submit", (e) => { e.preventDefault(); if (matches()) box.close("yes"); });
    box.addEventListener("close", () => { const yes = box.returnValue === "yes"; box.remove(); answer(yes); });
  });
}
