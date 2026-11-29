/**
 * Side panel: unlock, review before sending, write in the panel, read the last answer in clear.
 * Real values are only ever written with textContent, never as HTML.
 */
import { localize, messages, resolveLang, type Key, type Lang } from "../i18n.js";
import type { FromPanel, PanelEvent, Pending, SiteStatus, Status } from "../messages.js";
import { SITES } from "../messages.js";

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const ask = <T>(m: FromPanel) => chrome.runtime.sendMessage(m) as Promise<T>;
const TOKEN = /(\[\[(PER|ORG|PRJ|MAIL|TEL|REF|MNT|LOC|DATE)_[0-9A-F]{6}\]\]|\[supprimé\]|\[montant : [^\]]+\])/g;
let lang: Lang = resolveLang(undefined);
let t = messages(lang);
const label = (k: string) => {
  const v = t(k as Key);
  return typeof v === "string" ? v : k;
};

let current: Pending | null = null;
let tabId: number | null = null;

// ?tab=<id> pins the panel to a tab (test bench, or a panel opened in its own tab).
const pinned = Number(new URLSearchParams(location.search).get("tab")) || null;

let shownFor = ""; // tab and URL whose answer the panel shows
let selectionShown = false;
let siteUnknown = false; // page address not readable yet: checked again until the icon is clicked

function clearAnswer() {
  $("a-text").replaceChildren(Object.assign(document.createElement("span"), { className: "muted", textContent: t("read.none") }));
  $("a-issues").textContent = "";
}

async function activeTab() {
  const t = pinned ? await chrome.tabs.get(pinned).catch(() => undefined) : (await chrome.tabs.query({ active: true, currentWindow: true }))[0];
  tabId = t?.id ?? null;
  // Another tab or another conversation: the answer shown belongs to the previous one.
  const where = `${tabId}:${t?.url ?? ""}`;
  if (where !== shownFor) {
    shownFor = where;
    selectionShown = false;
    clearAnswer();
  }
  const host = t?.url ? new URL(t.url).hostname : "";
  $("where").textContent = SITES[host] ?? (host || "");
}

const openNerSettings = () => void chrome.tabs.create({ url: chrome.runtime.getURL("options.html#ner") });

/** Without the name model, only dictionary names are caught: say so, in plain sight. */
function renderNudge(s: Status) {
  const off = s.state !== "ready" || (s.ner.installed && s.ner.enabled);
  $("ner-nudge").hidden = off;
  if (off) return;
  $("nudge-title").textContent = s.ner.installed ? t("nudge.titleOff") : t("nudge.title");
  $("nudge-go").textContent = s.ner.installed ? t("nudge.goOff") : t("nudge.go");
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
  $("r-dest").textContent = `${SITES[p.site] ?? p.site}${p.origin === "panel" ? t("review.destPanel") : p.origin === "field" ? t("review.destField") : ""}`;
  const n = p.detections.filter((d) => d.replacement !== d.value).length;
  const kept = p.detections.length - n;
  const linked = p.detections.filter((d) => d.link).length;
  $("r-content").textContent = (n ? t("review.replaced")(n) : t("review.nothing")) + (kept ? t("review.kept")(kept) : "") + (linked ? t("review.linked")(linked) : "");
  $("r-warn").hidden = !p.warnings;
  const list = $("r-dets");
  list.replaceChildren(
    ...p.detections.map((d) => {
      const li = document.createElement("li");
      const cat = document.createElement("span");
      cat.className = `cat c-${d.category}`;
      cat.textContent = label(`cat.${d.category}`);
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
        why.textContent = label(`reason.${d.link.reason}`);
        const undo = document.createElement("button");
        undo.className = "link small";
        undo.textContent = t("review.separate");
        undo.title = t("review.separateTitle");
        undo.onclick = () => void ask({ type: "panel:separate", id: p.id, value: d.value });
        val.append(to, document.createElement("br"), why, " · ", undo);
      }
      const rep = document.createElement("span");
      rep.className = `tok c-${d.replacement === "[supprimé]" ? "DEL" : d.category}`;
      rep.textContent = d.replacement === d.value ? t("review.keptToken") : d.replacement;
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

/** Bar under the header: turn datacool on or off for the current site (any site but the built-in ones). */
async function renderSite() {
  if (tabId === null || $("ready").hidden) return void ($("site").hidden = true);
  const st = await ask<SiteStatus>({ type: "panel:site-status", tabId });
  const box = $("site");
  box.hidden = st.kind === "builtin";
  if (st.kind === "builtin") return;
  const btn = $<HTMLButtonElement>("site-toggle");
  $("site-hint").hidden = st.kind !== "off";
  btn.hidden = st.kind === "unsupported" || st.kind === "unknown";
  box.className = `callout ${st.kind === "on" ? "ok" : ""}`;
  $("site-text").textContent =
    st.kind === "unknown" ? t("site.unknown") : st.kind === "unsupported" ? t("site.unsupported") : st.kind === "on" ? `${st.host} · ${t("site.on")}` : `${st.host} · ${t("site.off")}`;
  siteUnknown = st.kind === "unknown";
  btn.textContent = st.kind === "on" ? t("site.disable") : t("site.enable");
  btn.onclick = async () => {
    if (st.kind === "on") {
      await ask({ type: "panel:disable-site", host: st.host });
    } else {
      // Asked here, on the click: Chrome only grants a site's access in answer to a user gesture.
      const granted = await chrome.permissions.request({ origins: [`https://${st.host}/*`, `http://${st.host}/*`] }).catch(() => false);
      if (!granted) return notice(t("site.denied"), "warn");
      await ask({ type: "panel:enable-site", tabId: tabId!, host: st.host });
    }
    await renderSite();
  };
}

async function refresh() {
  await activeTab();
  const s = await ask<Status>({ type: "panel:status" });
  const next = resolveLang(s.settings.lang);
  if (next !== lang || !document.documentElement.dataset.localized) {
    lang = next;
    t = messages(lang);
    localize(document, lang);
    document.documentElement.dataset.localized = "1";
  }
  show(s.state);
  renderNudge(s);
  if (s.state === "ready") renderPending(await ask<Pending | null>({ type: "panel:pending" }));
  await renderSite();
}

let answerTimer: ReturnType<typeof setInterval> | undefined;
async function readAnswer() {
  if (tabId === null || $("ready").hidden) return;
  const r = await ask<{ text?: string; unknown?: number; altered?: number; error?: string }>({ type: "panel:last-answer", tabId });
  if (!r?.text) return selectionShown ? undefined : clearAnswer(); // no answer in this conversation (yet)
  const box = $("a-text");
  if (box.textContent !== r.text) box.textContent = r.text;
  const issues = [r.unknown ? t("read.unknown")(r.unknown) : "", r.altered ? t("read.altered")(r.altered) : ""].filter(Boolean);
  $("a-issues").textContent = issues.join(" · ");
}

// Events from the service worker.
const port = chrome.runtime.connect({ name: "panel" });
port.onMessage.addListener((e: PanelEvent) => {
  if (e.type === "event:pending") renderPending(e.pending);
  else if (e.type === "event:state") void refresh();
  else if (e.type === "event:notice") notice(t("notice.fileBlocked")(e.text), "block");
});

$("setup-go").onclick = async () => {
  const a = $<HTMLInputElement>("setup-pass").value;
  const b = $<HTMLInputElement>("setup-pass2").value;
  $("setup-error").textContent = "";
  if (a.length < 12) return void ($("setup-error").textContent = t("setup.errShort"));
  if (a !== b) return void ($("setup-error").textContent = t("setup.errDiff"));
  $("setup-go").textContent = t("setup.going");
  const r = await ask<{ ok?: boolean; error?: string }>({ type: "panel:setup", passphrase: a });
  $("setup-go").textContent = t("setup.go");
  if (!r.ok) $("setup-error").textContent = t("setup.errFail");
  else openNerSettings();
};

const unlock = async () => {
  $("unlock-error").textContent = "";
  $("unlock-go").textContent = t("unlock.going");
  const r = await ask<{ ok?: boolean; error?: string }>({ type: "panel:unlock", passphrase: $<HTMLInputElement>("unlock-pass").value });
  $("unlock-go").textContent = t("unlock.go");
  $<HTMLInputElement>("unlock-pass").value = "";
  if (!r.ok) $("unlock-error").textContent = r.error === "wrong_passphrase" ? t("unlock.wrong") : t("unlock.fail");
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
    notice(r.error === "tab_unreachable" ? t("notice.tabUnreachable") : t("notice.sendFailed"), "block");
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
  if (r.error) $("c-error").textContent = r.error === "transmission_blocked" ? t("compose.errBlocked") : t("compose.errFail");
};

$("a-refresh").onclick = () => void readAnswer();
$("a-selection").onclick = async () => {
  if (tabId === null) return;
  const r = await ask<{ text?: string; noSelection?: boolean; unknown?: number; altered?: number }>({ type: "panel:selection", tabId });
  if (!r?.text) return void ($("a-issues").textContent = t("read.noSelection"));
  selectionShown = true; // kept on screen until the tab or the page changes
  $("a-text").textContent = r.text;
  $("a-issues").textContent = [r.unknown ? t("read.unknown")(r.unknown) : "", r.altered ? t("read.altered")(r.altered) : ""].filter(Boolean).join(" · ");
};
$("nudge-go").onclick = openNerSettings;
$("open-options").onclick = () => void chrome.runtime.openOptionsPage();
$("lock").onclick = () => void ask({ type: "panel:lock" });

chrome.tabs.onActivated.addListener(() => void activeTab().then(renderSite));
chrome.tabs.onUpdated.addListener((_id, info) => info.url && void activeTab().then(renderSite));
document.addEventListener("visibilitychange", () => {
  clearInterval(answerTimer);
  if (!document.hidden) answerTimer = setInterval(() => void readAnswer(), 2000);
});
answerTimer = setInterval(() => void readAnswer(), 2000);
// Once the user clicks the datacool icon on the page, Chrome tells its address: show the button.
setInterval(() => {
  if (siteUnknown && !document.hidden) void activeTab().then(renderSite);
}, 1500);
void refresh();

// Language changed in the settings: apply it at once.
chrome.storage.onChanged.addListener((changes) => {
  if (changes.settings) void refresh();
});
