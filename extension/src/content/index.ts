/**
 * Page script. Two modes:
 * - known sites (Claude, ChatGPT, Gemini): it stops the send, asks the service worker for the
 *   protected version, puts it in the site's input box, checks it is there, then sends;
 * - any other site the user turned datacool on for: a "Protéger" button on the field being typed
 *   in replaces its text with the protected version (src/content/fields.ts); the user sends.
 *
 * Fails closed: if the text cannot be read, protected or replaced, nothing is sent.
 * This script never receives real values, except restored answers when the user turned on
 * "Afficher les vrais noms dans la page".
 */
import { messages, resolveLang, type Key } from "../i18n.js";
import { DEFAULT_SETTINGS, type FromPage, type InterceptResult, type Settings, type ToPage } from "../messages.js";
import { readComposer, replaceComposer, sameText } from "./composer.js";
import { editableOf, startFieldButton, type FieldButton } from "./fields.js";
import { notify } from "./notice.js";
import { startInPageRestore, stopInPageRestore } from "./restore-dom.js";
import { composerOf, isComposerTarget, isSendTarget, lastAnswerOf, sendButtonOf, siteFor } from "./sites.js";

const SITE = siteFor(location.hostname);
let settings: Settings = DEFAULT_SETTINGS;
let bypass = false; // our own re-dispatched send
let busy = false;
let waiting: string | null = null; // id of the review the panel is handling
let waitingField: HTMLElement | null = null; // field whose protected text the panel is reviewing
let fieldButton: FieldButton | null = null;

const ask = <T>(m: FromPage) => chrome.runtime.sendMessage(m) as Promise<T>;
const protectedHere = () => settings.sites[location.hostname] !== false;

let t = messages(resolveLang(undefined));
const block = (code: string) => {
  const v = t(`block.${code}` as Key);
  return typeof v === "string" ? v : t("block.error");
};

function triggerSend(composer: HTMLElement) {
  bypass = true;
  try {
    const btn = SITE && sendButtonOf(SITE);
    if (btn && !(btn as HTMLButtonElement).disabled && btn.getAttribute("aria-disabled") !== "true") btn.click();
    else composer.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true }));
  } finally {
    setTimeout(() => (bypass = false), 0);
  }
}

const TOKEN = /\[\[[A-Z]+_[0-9A-F]{6}\]\]/;
const noteKey = () => `datacool-note:${location.pathname}`;

/**
 * The AI has already been told about the codes in this conversation when codes show in the page
 * (earlier messages or answers), or when this conversation's address was marked after a note.
 */
function noteAlreadySent(): boolean {
  try {
    if (sessionStorage.getItem(noteKey())) return true;
  } catch {
    /* storage blocked: rely on the page */
  }
  return TOKEN.test(document.body.innerText);
}

/** Adds the one-time explanation for the AI to a protected message that contains codes. */
function withNote(text: string): string {
  if (!SITE || settings.llmNote === false || !TOKEN.test(text) || noteAlreadySent()) return text;
  return `${text}\n\n${t("llm.note")}`;
}

/** Replaces the input box with `text` (plus the note for the AI, if due), checks it, then sends. */
async function sendProtected(protectedText: string): Promise<boolean> {
  const text = withNote(protectedText);
  const composer = SITE && composerOf(SITE);
  if (!composer) {
    notify(t("page.unreadable"), "block");
    return false;
  }
  if (!(await replaceComposer(composer, text))) {
    notify(t("page.replaceFailed"), "block");
    return false;
  }
  // Leave the editor one frame to enable its send button.
  await new Promise((r) => setTimeout(r, 60));
  if (!sameText(readComposer(composer), text)) {
    notify(t("page.replaceFailed"), "block");
    return false;
  }
  triggerSend(composer);
  if (text !== protectedText) {
    try {
      sessionStorage.setItem(noteKey(), "1");
    } catch {
      /* the page will show the codes from now on */
    }
  }
  notify(t("page.sent"), "ok");
  return true;
}

async function onSendAttempt() {
  const composer = SITE && composerOf(SITE);
  if (!composer) return notify(t("page.unreadable"), "block");
  const text = readComposer(composer);
  if (!text.trim()) return;
  busy = true;
  // The first send loads the name detector (a few seconds): say so instead of looking frozen.
  const slow = setTimeout(() => notify(t("page.slow"), "info"), 700);
  try {
    const r = await ask<InterceptResult>({ type: "page:intercept", text, site: location.hostname });
    clearTimeout(slow);
    switch (r.action) {
      case "pass":
        triggerSend(composer);
        // Say it: a silent pass looks exactly like an extension that does not run.
        if (r.reason === "nothing") notify(t(r.nerOff ? "page.nothingNoNer" : "page.nothing"), r.nerOff ? "warn" : "info");
        return;
      case "send":
        await sendProtected(r.text);
        return;
      case "review":
        waiting = r.id;
        notify(t("page.review"), "info");
        return;
      case "block":
        notify(block(r.code), "block");
        return;
    }
  } catch {
    // After the extension is reloaded or updated, the script already in this tab is cut off from
    // it (chrome.runtime.id disappears): it can no longer protect anything, the page must reload.
    notify(chrome.runtime?.id ? t("block.error") : t("block.orphaned"), "block");
  } finally {
    clearTimeout(slow);
    busy = false;
  }
}

function intercept(e: Event) {
  e.preventDefault();
  e.stopImmediatePropagation();
  if (!busy) void onSendAttempt();
}

function startKnownSite(site: NonNullable<typeof SITE>) {
  // Capture phase on window: runs before the editors' own handlers.
  window.addEventListener(
    "keydown",
    (e) => {
      if (bypass || !protectedHere() || e.key !== "Enter" || e.shiftKey || e.isComposing || e.altKey) return;
      // Selectors out of date (the site changed its markup): Enter in any editable field, while
      // the site's input box cannot be found, is held back and reported instead of going out as is.
      if (!isComposerTarget(site, e.target) && !(editableOf(e.target) && !composerOf(site))) return;
      intercept(e);
    },
    true,
  );
  for (const type of ["click", "pointerdown", "mousedown"] as const) {
    window.addEventListener(
      type,
      (e) => {
        if (bypass || !protectedHere() || !isSendTarget(site, e.target)) return;
        if (type === "click") intercept(e);
        else {
          e.preventDefault();
          e.stopImmediatePropagation();
        }
      },
      true,
    );
  }
  window.addEventListener("submit", (e) => {
    if (!bypass && protectedHere() && e.target instanceof HTMLFormElement && composerOf(site) && e.target.contains(composerOf(site))) intercept(e);
  }, true);

  // Files: Lite protects text only. Pasted or dropped files are held back; a file picked through
  // the site's own button cannot be stopped, so the user is told.
  const holdFiles = (e: ClipboardEvent | DragEvent) => {
    if (!protectedHere()) return;
    const files = "clipboardData" in e ? e.clipboardData?.files : e.dataTransfer?.files;
    if (!files?.length) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    const name = files[0]!.name;
    notify(t("page.fileBlocked")(name), "block");
    void ask({ type: "page:blocked-file", site: location.hostname, name });
  };
  window.addEventListener("paste", holdFiles, true);
  window.addEventListener("drop", holdFiles, true);
  window.addEventListener(
    "change",
    (e) => {
      const el = e.target;
      if (protectedHere() && el instanceof HTMLInputElement && el.type === "file" && el.files?.length) notify(t("page.fileAttached")(el.files[0]!.name), "warn");
    },
    true,
  );
}

// ---- Any site: protect the field explicitly, the user sends ----

/** Asks for the protected version of a field's text; replaces it at once or after review. */
async function protectField(field: HTMLElement) {
  if (busy || !protectedHere()) return;
  const text = readComposer(field);
  if (!text.trim()) return notify(t("field.empty"), "info");
  busy = true;
  const slow = setTimeout(() => notify(t("page.slow"), "info"), 700);
  try {
    const r = await ask<InterceptResult>({ type: "page:intercept", text, site: location.hostname, field: true });
    clearTimeout(slow);
    switch (r.action) {
      case "pass":
        notify(t("field.nothing"), "info");
        return;
      case "send":
        await replaceField(field, r.text);
        return;
      case "review":
        waiting = r.id;
        waitingField = field;
        notify(t("page.review"), "info");
        return;
      case "block":
        notify(block(r.code), "block");
        return;
    }
  } catch {
    notify(chrome.runtime?.id ? t("block.error") : t("block.orphaned"), "block");
  } finally {
    clearTimeout(slow);
    busy = false;
  }
}

async function replaceField(field: HTMLElement, text: string): Promise<boolean> {
  if (!field.isConnected) {
    notify(t("page.unreadable"), "block");
    return false;
  }
  if (!(await replaceComposer(field, text)) || !sameText(readComposer(field), text)) {
    notify(t("page.replaceFailed"), "block");
    return false;
  }
  notify(t("field.done"), "ok");
  return true;
}

function applyFieldButton() {
  const on = !SITE && protectedHere();
  if (on && !fieldButton) fieldButton = startFieldButton((f) => void protectField(f), t("field.button"), t("field.buttonTitle"));
  else if (!on && fieldButton) {
    fieldButton.destroy();
    fieldButton = null;
  } else fieldButton?.setLabel(t("field.button"), t("field.buttonTitle"));
}

// ---- Common to every site ----

function main() {
  if (SITE) startKnownSite(SITE);

  chrome.runtime.onMessage.addListener((m: ToPage, _sender, reply) => {
    if (m.type === "page:send") {
      if (waiting && m.id !== waiting) return reply({ error: "stale" });
      waiting = null;
      const field = waitingField;
      waitingField = null;
      const done = field ? replaceField(field, m.text) : sendProtected(m.text);
      void done.then((ok) => reply(ok ? { ok: true } : { error: "send_failed" }));
      return true;
    }
    if (m.type === "page:cancel") {
      if (m.id === waiting) waiting = waitingField = null;
      notify(t("page.cancelled"), "info");
      reply({ ok: true });
    } else if (m.type === "page:last-answer") reply({ text: SITE ? lastAnswerOf(SITE) : "" });
    else if (m.type === "page:selection") reply({ text: String(getSelection() ?? "").trim() });
    else if (m.type === "page:protect-active") {
      // Keyboard shortcut: the focused field, else the last one the button followed.
      const f = editableOf(document.activeElement) ?? fieldButton?.current() ?? (SITE ? composerOf(SITE) : null);
      if (f) void protectField(f);
      else notify(t("field.noField"), "info");
      reply({ ok: true });
    } else if (m.type === "page:settings") {
      settings = m.settings;
      t = messages(resolveLang(settings.lang));
      applyRestore();
      applyFieldButton();
      reply({ ok: true });
    }
    return false;
  });

  const applyRestore = () => (settings.restoreInPage && protectedHere() ? startInPageRestore((tokens) => ask({ type: "page:resolve", tokens })) : stopInPageRestore());

  void ask<{ settings: Settings }>({ type: "page:status" })
    .then((r) => {
      settings = r.settings;
      t = messages(resolveLang(settings.lang));
      applyRestore();
      applyFieldButton();
    })
    .catch(() => {});
}

// The script can be injected again into a tab that already has it (site turned on from the panel).
const flag = globalThis as unknown as { __datacoolPage?: boolean };
if (!flag.__datacoolPage) {
  flag.__datacoolPage = true;
  main();
}
