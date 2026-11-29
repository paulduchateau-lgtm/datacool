/**
 * Page script on Claude, ChatGPT and Gemini. It stops the send, asks the service worker for the
 * protected version, puts it in the site's input box, checks it is there, then sends.
 *
 * Fails closed: if the text cannot be read, protected or replaced, nothing is sent.
 * This script never receives real values, except restored answers when the user turned on
 * "Afficher les vrais noms dans la page".
 */
import { DEFAULT_SETTINGS, type FromPage, type InterceptResult, type Settings, type ToPage } from "../messages.js";
import { readComposer, replaceComposer, sameText } from "./composer.js";
import { notify } from "./notice.js";
import { startInPageRestore, stopInPageRestore } from "./restore-dom.js";
import { composerOf, isComposerTarget, isSendTarget, lastAnswerOf, sendButtonOf, siteFor } from "./sites.js";

const site = siteFor(location.hostname);
let settings: Settings = DEFAULT_SETTINGS;
let bypass = false; // our own re-dispatched send
let busy = false;
let waiting: string | null = null; // id of the review the panel is handling

const ask = <T>(m: FromPage) => chrome.runtime.sendMessage(m) as Promise<T>;
const protectedHere = () => settings.sites[location.hostname] !== false;

const BLOCK_TEXT: Record<string, string> = {
  setup: "Datacool n'est pas encore configuré. Ouvrez le panneau (icône Datacool) pour choisir une phrase secrète. Rien n'a été envoyé.",
  locked: "Datacool est verrouillé. Ouvrez le panneau pour le déverrouiller. Rien n'a été envoyé.",
  no_panel: "Ouvrez le panneau Datacool (icône de l'extension) pour relire l'envoi, ou désactivez la relecture dans ses réglages. Rien n'a été envoyé.",
  transmission_blocked: "Une donnée protégée serait restée visible. Rien n'a été envoyé.",
  ner_missing: "La détection des noms est activée mais son modèle n'est pas installé (Dictionnaire et réglages). Rien n'a été envoyé.",
  ner_unavailable: "La détection des noms ne tourne pas sur cet appareil ou a échoué. Rien n'a été envoyé.",
  error: "Datacool n'a pas pu préparer le message. Rien n'a été envoyé.",
  orphaned: "datacool a été mis à jour : rechargez cette page (⌘R) pour qu'il protège à nouveau vos messages. Rien n'a été envoyé.",
  unreadable: "Datacool ne trouve pas la zone de saisie de ce site. Rien n'a été envoyé.",
  replace_failed: "Datacool n'a pas pu remplacer le texte dans la zone de saisie. Rien n'a été envoyé.",
};

function triggerSend(composer: HTMLElement) {
  bypass = true;
  try {
    const btn = site && sendButtonOf(site);
    if (btn && !(btn as HTMLButtonElement).disabled && btn.getAttribute("aria-disabled") !== "true") btn.click();
    else composer.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true }));
  } finally {
    setTimeout(() => (bypass = false), 0);
  }
}

/** Replaces the input box with `text`, checks it, then sends. */
async function sendProtected(text: string): Promise<boolean> {
  const composer = site && composerOf(site);
  if (!composer) {
    notify(BLOCK_TEXT.unreadable!, "block");
    return false;
  }
  if (!(await replaceComposer(composer, text))) {
    notify(BLOCK_TEXT.replace_failed!, "block");
    return false;
  }
  // Leave the editor one frame to enable its send button.
  await new Promise((r) => setTimeout(r, 60));
  if (!sameText(readComposer(composer), text)) {
    notify(BLOCK_TEXT.replace_failed!, "block");
    return false;
  }
  triggerSend(composer);
  notify("Envoyé en version protégée.", "ok");
  return true;
}

async function onSendAttempt() {
  const composer = site && composerOf(site);
  if (!composer) return notify(BLOCK_TEXT.unreadable!, "block");
  const text = readComposer(composer);
  if (!text.trim()) return;
  busy = true;
  // The first send loads the name detector (a few seconds): say so instead of looking frozen.
  const slow = setTimeout(() => notify("Datacool analyse le message (premier envoi : chargement de la détection des noms)…", "info"), 700);
  try {
    const r = await ask<InterceptResult>({ type: "page:intercept", text, site: location.hostname });
    clearTimeout(slow);
    switch (r.action) {
      case "pass":
        triggerSend(composer);
        // Say it: a silent pass looks exactly like an extension that does not run.
        if (r.reason === "nothing") notify("Rien à remplacer (aucun nom du dictionnaire, aucun identifiant) : envoyé tel quel.", "info");
        return;
      case "send":
        await sendProtected(r.text);
        return;
      case "review":
        waiting = r.id;
        notify("Relecture en cours dans le panneau Datacool.", "info");
        return;
      case "block":
        notify(BLOCK_TEXT[r.code] ?? BLOCK_TEXT.error!, "block");
        return;
    }
  } catch {
    // After the extension is reloaded or updated, the script already in this tab is cut off from
    // it (chrome.runtime.id disappears): it can no longer protect anything, the page must reload.
    notify(chrome.runtime?.id ? BLOCK_TEXT.error! : BLOCK_TEXT.orphaned!, "block");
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

if (site) {
  // Capture phase on window: runs before the editors' own handlers.
  window.addEventListener(
    "keydown",
    (e) => {
      if (bypass || !protectedHere() || e.key !== "Enter" || e.shiftKey || e.isComposing || e.altKey) return;
      if (!isComposerTarget(site, e.target)) return;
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
    notify(`Fichier « ${name} » non joint : Datacool Lite ne protège que le texte.`, "block");
    void ask({ type: "page:blocked-file", site: location.hostname, name });
  };
  window.addEventListener("paste", holdFiles, true);
  window.addEventListener("drop", holdFiles, true);
  window.addEventListener(
    "change",
    (e) => {
      const t = e.target;
      if (protectedHere() && t instanceof HTMLInputElement && t.type === "file" && t.files?.length) notify(`« ${t.files[0]!.name} » a été joint sans Datacool : le site le reçoit tel quel.`, "warn");
    },
    true,
  );

  chrome.runtime.onMessage.addListener((m: ToPage, _sender, reply) => {
    if (m.type === "page:send") {
      if (waiting && m.id !== waiting) return reply({ error: "stale" });
      waiting = null;
      void sendProtected(m.text).then((ok) => reply(ok ? { ok: true } : { error: "send_failed" }));
      return true;
    }
    if (m.type === "page:cancel") {
      if (m.id === waiting) waiting = null;
      notify("Envoi annulé.", "info");
      reply({ ok: true });
    } else if (m.type === "page:last-answer") reply({ text: lastAnswerOf(site) });
    else if (m.type === "page:settings") {
      settings = m.settings;
      applyRestore();
      reply({ ok: true });
    }
    return false;
  });

  const applyRestore = () => (settings.restoreInPage && protectedHere() ? startInPageRestore(site, (tokens) => ask({ type: "page:resolve", tokens })) : stopInPageRestore());

  void ask<{ settings: Settings }>({ type: "page:status" })
    .then((r) => {
      settings = r.settings;
      applyRestore();
    })
    .catch(() => {});
}
