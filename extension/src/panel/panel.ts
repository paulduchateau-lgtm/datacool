/**
 * Side panel: unlock, review before sending, write in the panel, read the last answer in clear.
 * Real values are only ever written with textContent, never as HTML.
 */
import type { FromPanel, PanelEvent, Pending, Status } from "../messages.js";
import { SITES } from "../messages.js";

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const ask = <T>(m: FromPanel) => chrome.runtime.sendMessage(m) as Promise<T>;
const TOKEN = /(\[\[(PER|ORG|PRJ|MAIL|TEL|REF|MNT|LOC|DATE)_[0-9A-F]{6}\]\]|\[supprimé\]|\[montant : [^\]]+\])/g;
const REASON: Record<string, string> = { typo: "faute de frappe", initials: "initiales", first_name: "prénom seul", surname: "nom seul", initial_surname: "initiale et nom", abbreviation: "abréviation", known_category: "déjà connu sous cette catégorie" };
const CAT_LABEL: Record<string, string> = { PER: "Pers.", ORG: "Org.", PRJ: "Projet", MAIL: "E-mail", TEL: "Tél.", REF: "Réf.", MNT: "Montant", LOC: "Lieu", DATE: "Date" };

let current: Pending | null = null;
let tabId: number | null = null;

// ?tab=<id> pins the panel to a tab (test bench, or a panel opened in its own tab).
const pinned = Number(new URLSearchParams(location.search).get("tab")) || null;

let shownFor = ""; // tab and URL whose answer the panel shows

function clearAnswer() {
  $("a-text").replaceChildren(Object.assign(document.createElement("span"), { className: "muted", textContent: "Aucune réponse lue pour l'instant." }));
  $("a-issues").textContent = "";
}

async function activeTab() {
  const t = pinned ? await chrome.tabs.get(pinned).catch(() => undefined) : (await chrome.tabs.query({ active: true, currentWindow: true }))[0];
  tabId = t?.id ?? null;
  // Another tab or another conversation: the answer shown belongs to the previous one.
  const where = `${tabId}:${t?.url ?? ""}`;
  if (where !== shownFor) {
    shownFor = where;
    clearAnswer();
  }
  const host = t?.url ? new URL(t.url).hostname : "";
  $("where").textContent = SITES[host] ?? (host || "");
}

function show(state: Status["state"]) {
  for (const id of ["setup", "locked", "ready"]) $(id).hidden = id !== state;
  $("foot").hidden = state !== "ready";
  if (state === "locked") $("unlock-pass").focus();
}

/** Text with tokens coloured by category; values set through textContent only. */
function renderTokens(target: HTMLElement, text: string) {
  target.replaceChildren();
  let last = 0;
  for (const m of text.matchAll(TOKEN)) {
    target.append(text.slice(last, m.index));
    const span = document.createElement("span");
    span.className = `tok c-${m[2] ?? (m[0].startsWith("[montant") ? "MNT" : "DEL")}`;
    span.textContent = m[0];
    target.append(span);
    last = m.index! + m[0].length;
  }
  target.append(text.slice(last));
}

function renderPending(p: Pending | null) {
  current = p;
  $("review").hidden = !p;
  if (!p) return;
  $("r-dest").textContent = `${SITES[p.site] ?? p.site}${p.origin === "panel" ? ", rédigé dans le panneau" : ""}`;
  const n = p.detections.filter((d) => d.replacement !== d.value).length;
  const kept = p.detections.length - n;
  const linked = p.detections.filter((d) => d.link).length;
  $("r-content").textContent = (n ? `${n} élément${n > 1 ? "s" : ""} remplacé${n > 1 ? "s" : ""}` : "Rien à remplacer") + (kept ? `, ${kept} conservé${kept > 1 ? "s" : ""}` : "") + (linked ? `, ${linked} rattaché${linked > 1 ? "s" : ""}` : "");
  $("r-warn").hidden = !p.warnings;
  const list = $("r-dets");
  list.replaceChildren(
    ...p.detections.map((d) => {
      const li = document.createElement("li");
      const cat = document.createElement("span");
      cat.className = `cat c-${d.category}`;
      cat.textContent = CAT_LABEL[d.category] ?? d.category;
      const val = document.createElement("span");
      val.className = "val";
      val.textContent = d.value;
      if (d.link) {
        // "JM → Jean-Michel Bernard · initiales · séparer": the link is shown and can be undone.
        const to = document.createElement("span");
        to.className = "linked";
        // Same value, category corrected: no arrow to itself.
        to.textContent = d.link.reason === "known_category" ? "" : ` → ${d.link.canonical}`;
        const why = document.createElement("span");
        why.className = "why";
        why.textContent = REASON[d.link.reason] ?? d.link.reason;
        const undo = document.createElement("button");
        undo.className = "link small";
        undo.textContent = "séparer";
        undo.title = "Ce n'est pas la même personne ou entité : lui donner son propre code";
        undo.onclick = () => void ask({ type: "panel:separate", id: p.id, value: d.value });
        val.append(to, document.createElement("br"), why, " · ", undo);
      }
      const rep = document.createElement("span");
      rep.className = `tok c-${d.replacement === "[supprimé]" ? "DEL" : d.category}`;
      rep.textContent = d.replacement === d.value ? "conservé" : d.replacement;
      li.append(cat, val, rep);
      return li;
    }),
  );
  renderTokens($("r-preview"), p.text);
  $<HTMLButtonElement>("r-send").disabled = false;
  $("r-send").focus();
}

function notice(text: string, tone: "warn" | "block" | "ok") {
  const div = document.createElement("div");
  div.className = `callout ${tone}`;
  div.textContent = text;
  $("notices").prepend(div);
  setTimeout(() => div.remove(), 15000);
}

async function refresh() {
  await activeTab();
  const s = await ask<Status>({ type: "panel:status" });
  show(s.state);
  if (s.state === "ready") renderPending(await ask<Pending | null>({ type: "panel:pending" }));
}

let answerTimer: ReturnType<typeof setInterval> | undefined;
async function readAnswer() {
  if (tabId === null || $("ready").hidden) return;
  const r = await ask<{ text?: string; unknown?: number; altered?: number; error?: string }>({ type: "panel:last-answer", tabId });
  if (!r?.text) return clearAnswer(); // no answer in this conversation (yet)
  const box = $("a-text");
  if (box.textContent !== r.text) box.textContent = r.text;
  const issues = [r.unknown ? `${r.unknown} code${r.unknown > 1 ? "s" : ""} inconnu${r.unknown > 1 ? "s" : ""} (créé${r.unknown > 1 ? "s" : ""} ailleurs ou inventé${r.unknown > 1 ? "s" : ""} par le modèle)` : "", r.altered ? `${r.altered} code${r.altered > 1 ? "s" : ""} déformé${r.altered > 1 ? "s" : ""} par le modèle` : ""].filter(Boolean);
  $("a-issues").textContent = issues.join(" · ");
}

// Events from the service worker.
const port = chrome.runtime.connect({ name: "panel" });
port.onMessage.addListener((e: PanelEvent) => {
  if (e.type === "event:pending") renderPending(e.pending);
  else if (e.type === "event:state") void refresh();
  else if (e.type === "event:notice") notice(e.text, "block");
});

$("setup-go").onclick = async () => {
  const a = $<HTMLInputElement>("setup-pass").value;
  const b = $<HTMLInputElement>("setup-pass2").value;
  $("setup-error").textContent = "";
  if (a.length < 12) return void ($("setup-error").textContent = "Au moins 12 caractères.");
  if (a !== b) return void ($("setup-error").textContent = "Les deux saisies diffèrent.");
  $("setup-go").textContent = "Création…";
  const r = await ask<{ ok?: boolean; error?: string }>({ type: "panel:setup", passphrase: a });
  $("setup-go").textContent = "Créer le coffre";
  if (!r.ok) $("setup-error").textContent = "Impossible de créer le coffre.";
  else void chrome.runtime.openOptionsPage();
};

const unlock = async () => {
  $("unlock-error").textContent = "";
  $("unlock-go").textContent = "Vérification…";
  const r = await ask<{ ok?: boolean; error?: string }>({ type: "panel:unlock", passphrase: $<HTMLInputElement>("unlock-pass").value });
  $("unlock-go").textContent = "Déverrouiller";
  $<HTMLInputElement>("unlock-pass").value = "";
  if (!r.ok) $("unlock-error").textContent = r.error === "wrong_passphrase" ? "Phrase secrète incorrecte." : "Déverrouillage impossible.";
};
$("unlock-go").onclick = unlock;
// A listener, not an on* property: an on* handler that returns false cancels the key, and
// "e.key === 'Enter' && …" returns false for every other key (nothing could be typed).
$("unlock-pass").addEventListener("keydown", (e) => {
  if (e.key === "Enter") void unlock();
});

$("r-send").onclick = async () => {
  if (!current) return;
  $<HTMLButtonElement>("r-send").disabled = true;
  const r = await ask<{ ok?: boolean; error?: string }>({ type: "panel:approve", id: current.id });
  if (r.ok) {
    if (current?.origin === "panel") $<HTMLTextAreaElement>("c-text").value = "";
    renderPending(null);
  } else {
    notice(r.error === "tab_unreachable" ? "L'onglet du site ne répond pas : rechargez-le. Rien n'a été envoyé." : "L'envoi n'a pas abouti. Rien n'a été envoyé.", "block");
    renderPending(null);
  }
};
$("r-cancel").onclick = async () => {
  if (current) await ask({ type: "panel:reject", id: current.id });
  renderPending(null);
};

$("c-go").onclick = async () => {
  $("c-error").textContent = "";
  const text = $<HTMLTextAreaElement>("c-text").value;
  if (!text.trim() || tabId === null) return;
  const r = await ask<Pending & { error?: string }>({ type: "panel:prepare", text, tabId });
  if (r.error) $("c-error").textContent = r.error === "transmission_blocked" ? "Une donnée protégée serait restée visible : rien n'est préparé." : "Préparation impossible.";
};

$("a-refresh").onclick = () => void readAnswer();
$("open-options").onclick = () => void chrome.runtime.openOptionsPage();
$("lock").onclick = () => void ask({ type: "panel:lock" });

chrome.tabs.onActivated.addListener(() => void activeTab());
chrome.tabs.onUpdated.addListener((_id, info) => info.url && void activeTab());
document.addEventListener("visibilitychange", () => {
  clearInterval(answerTimer);
  if (!document.hidden) answerTimer = setInterval(() => void readAnswer(), 2000);
});
answerTimer = setInterval(() => void readAnswer(), 2000);
void refresh();
