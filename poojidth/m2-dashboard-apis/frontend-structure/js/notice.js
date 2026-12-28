/*
 * Messages and waiting signs that are the same on every screen (M2-P07).
 *
 *   showBanner({ id, kind, text, action: { label, run }, seconds });    hideBanner(id);
 *   const done = waiting();  done();        thin line at the top while a request takes longer
 *   serverLost();                           called by api.js; asks the server until it is back
 *
 * api.js uses this file, so a screen gets it without any code. Expected problems (a wrong
 * field, an AI limit) are still shown by the screen itself, next to the place they belong to.
 */
const SHOW_WAITING_MS = 350;
const ASK_AGAIN_MS = 4000;

/* Above everything, also above an open dialog and the full-screen video, where the browser can do it. */
function raise(box) {
  if (!box.showPopover) return;
  const parent = document.fullscreenElement || document.querySelector("dialog[open]") || document.body;
  if (box.parentElement !== parent) parent.append(box);
  if (box.matches(":popover-open")) box.hidePopover();
  box.showPopover();
}

/* ---------- Banner: one at a time, the newest message wins ---------- */
let banner = null;
let shown = "";
let timer = 0;

export function showBanner({ id, kind = "error", text, action = null, seconds = 0 }) {
  if (!banner) {
    banner = document.createElement("div");
    banner.popover = "manual";
    banner.innerHTML = '<span></span><button class="lx-btn lx-btn-secondary lx-btn-sm" type="button" data-banner="action"></button><button class="lx-banner-close" type="button" data-banner="close" aria-label="Close the message">✕</button>';
    banner.addEventListener("click", (e) => {
      const button = e.target.closest("[data-banner]");
      e.stopPropagation();                   // a click here is not a click on the video below
      if (button?.dataset.banner === "close") hideBanner();
      if (button?.dataset.banner === "action") banner.run?.();
    });
    document.body.append(banner);
  }
  clearTimeout(timer);
  shown = id;
  banner.className = `lx-alert lx-alert-${kind} lx-banner`;
  banner.setAttribute("role", kind === "error" ? "alert" : "status");
  banner.hidden = false;
  banner.querySelector("span").textContent = text;
  const button = banner.querySelector('[data-banner="action"]');
  button.hidden = !action;
  button.textContent = action?.label || "";
  banner.run = action?.run;
  raise(banner);
  if (seconds) timer = setTimeout(() => hideBanner(id), seconds * 1000);
}
export function hideBanner(id = shown) {
  if (!banner || id !== shown || !shown) return;
  shown = "";
  if (banner.hidePopover && banner.matches(":popover-open")) banner.hidePopover();
  banner.hidden = true;
}

/* ---------- Waiting line: only for a request that is not answered at once ---------- */
let open = 0;
let line = null;
let lineTimer = 0;

export function waiting() {
  open += 1;
  if (open === 1) {
    lineTimer = setTimeout(() => {
      if (!line) {
        line = document.createElement("div");
        line.className = "lx-waiting";
        line.setAttribute("role", "progressbar");
        line.setAttribute("aria-label", "Loading");
        document.body.append(line);
      }
      line.hidden = false;
    }, SHOW_WAITING_MS);
  }
  let finished = false;
  return () => {
    if (finished) return;
    finished = true;
    open -= 1;
    if (open) return;
    clearTimeout(lineTimer);
    if (line) line.hidden = true;
  };
}

/* ---------- The server cannot be reached ---------- */
let asking = 0;

export function serverLost() {
  if (asking) return;
  showBanner({ id: "server", text: "Cannot reach the LearnX server. Trying again..." });
  asking = setInterval(async () => {
    try {
      const answer = await fetch("/health", { cache: "no-store" });
      if (!answer.ok) return;
    } catch { return; }
    clearInterval(asking);
    asking = 0;
    showBanner({ id: "server", kind: "success", text: "LearnX is connected again.", action: { label: "Load the page again", run: () => location.reload() }, seconds: 12 });
  }, ASK_AGAIN_MS);
}

/* A fault of the server itself. The number finds it in the server log. */
export function serverFault(requestId) {
  showBanner({ id: "fault", text: `Something went wrong on the server. Please try again.${requestId ? ` Error number: ${requestId}` : ""}` });
}

/* ---------- Faults of the page ----------
 * A script that did not load, or an error nobody handled: the page may be incomplete, so say it. */
const reload = { label: "Load the page again", run: () => location.reload() };
window.addEventListener("error", (e) => {
  if (e.target instanceof HTMLScriptElement) showBanner({ id: "page", text: "A part of this page could not be loaded.", action: reload });
  else if (e.error) showBanner({ id: "page", text: "Something went wrong on this page.", action: reload });
}, true);
window.addEventListener("unhandledrejection", ({ reason }) => {
  // 0, 401 and 500 were told already; an aborted request is no fault
  if (reason?.name === "ApiError" && ![0, 401, 500].includes(reason.status)) showBanner({ id: "page", text: reason.message, seconds: 10 });
});
