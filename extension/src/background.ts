/**
 * Service worker: holds the engine, the vault and the lock. The only extension context that sees
 * the master key. Nothing leaves the browser: no fetch, no telemetry.
 */
import { PrivacyError, type Recognizer, type Span } from "@datacool/lite";
import { Core } from "./core.js";
import { messages, resolveLang } from "./i18n.js";
import { MODEL, modelFile } from "./ner/model.js";
import { createKeyRecord, MIN_PASSPHRASE, toHex, unlockWith, type KeyRecord } from "./keyring.js";
import { DEFAULT_SETTINGS, type FromPage, type FromPanel, type InterceptResult, type NerStatus, type PanelEvent, type Pending, type Settings, type State, type Status, type ToPage } from "./messages.js";
import { IdbMappingStore, openDb } from "./store.js";

let store: Promise<IdbMappingStore> | null = null;
let core: Promise<Core> | null = null;
const pendings = new Map<string, Pending>();
const panels = new Set<chrome.runtime.Port>();

// ---- Name detector (GLiNER in the offscreen document) ----
let nerReady = false;
let nerBackend = "";
let nerLoading: Promise<boolean> | null = null;

async function ensureOffscreen() {
  const has = await (chrome.offscreen as unknown as { hasDocument?: () => Promise<boolean> }).hasDocument?.();
  if (has) return;
  await chrome.offscreen
    .createDocument({ url: "offscreen.html", reasons: [chrome.offscreen.Reason.WORKERS], justification: "Détection locale des noms (GLiNER) dans un worker, sans réseau." })
    .catch((e) => {
      if (!String(e).includes("single offscreen")) throw e;
    });
}

type NerReply = { ok: boolean; code?: string; result?: unknown };
const toOffscreen = (m: object) => chrome.runtime.sendMessage({ target: "offscreen", ...m }) as Promise<NerReply | undefined>;

/** Loads the model once (a few seconds); true when it runs. */
function loadNer(): Promise<boolean> {
  nerLoading ??= (async () => {
    if (!(await modelFile())) return (nerReady = false);
    await ensureOffscreen();
    const r = await toOffscreen({ type: "ner:load" });
    nerReady = !!r?.ok;
    nerBackend = (r?.result as { backend?: string } | undefined)?.backend ?? "";
    return nerReady;
  })()
    .catch(() => (nerReady = false))
    .finally(() => (nerLoading = null));
  return nerLoading;
}

const nerRecognizer: Recognizer = {
  name: "ner.gliner",
  kind: "ner",
  ready: () => nerReady,
  async analyze(text: string): Promise<Span[]> {
    const r = await toOffscreen({ type: "ner:analyze", text });
    if (!r?.ok) {
      nerReady = false;
      throw new PrivacyError("ner_unavailable");
    }
    const labels = MODEL.labels as Record<string, Span["category"]>;
    return (r.result as { start: number; end: number; label: string; score: number }[])
      .filter((e) => labels[e.label] && e.end > e.start)
      .map((e) => ({ start: e.start, end: e.end, category: labels[e.label]!, confidence: e.score, detector: "ner.gliner" }));
  },
};

async function nerStatus(): Promise<NerStatus> {
  return { enabled: (await settings()).ner, installed: !!(await modelFile()), ready: nerReady, backend: nerBackend };
}

const getStore = () => (store ??= openDb().then((db) => new IdbMappingStore(db)));

async function settings(): Promise<Settings> {
  const { settings: s } = await chrome.storage.local.get("settings");
  return { ...DEFAULT_SETTINGS, ...(s ?? {}) };
}

async function keyRecord(): Promise<KeyRecord | undefined> {
  return (await chrome.storage.local.get("keyRecord")).keyRecord;
}

async function masterHex(): Promise<string | undefined> {
  return (await chrome.storage.session.get("master")).master;
}

async function state(): Promise<State> {
  if (!(await keyRecord())) return "setup";
  return (await masterHex()) ? "ready" : "locked";
}

async function engine(): Promise<Core | null> {
  const hex = await masterHex();
  if (!hex) return null;
  core ??= (async () => {
    const master = new Uint8Array(hex.match(/../g)!.map((b) => parseInt(b, 16)));
    const s = await settings();
    return Core.open(master, await getStore(), s.amountRanges, s.ner ? nerRecognizer : null);
  })().catch((e) => {
    core = null;
    throw e;
  });
  return core;
}

/** Toolbar badge: nothing when protecting, "!" when the vault is locked or not created yet. */
async function badge() {
  const st = await state();
  await chrome.action.setBadgeText({ text: st === "ready" ? "" : "!" });
  await chrome.action.setBadgeBackgroundColor({ color: "#FF8FB1" });
  await chrome.action.setBadgeTextColor?.({ color: "#111111" });
  const t = messages(resolveLang((await settings()).lang));
  await chrome.action.setTitle({ title: st === "ready" ? t("badge.ready") : st === "locked" ? t("badge.locked") : t("badge.setup") });
}

function broadcast(e: PanelEvent) {
  if (e.type === "event:state") void badge();
  for (const p of panels) {
    try {
      p.postMessage(e);
    } catch {
      panels.delete(p);
    }
  }
}

const newId = () => toHex(crypto.getRandomValues(new Uint8Array(8)));

async function sendToTab(tabId: number, m: ToPage) {
  try {
    return await chrome.tabs.sendMessage(tabId, m);
  } catch {
    return undefined;
  }
}

async function onIntercept(text: string, site: string, tabId: number, field = false): Promise<InterceptResult> {
  const s = await settings();
  if (s.sites[site] === false) return { action: "pass", reason: "off" };
  const st = await state();
  if (st !== "ready") return { action: "block", code: st };
  const c = (await engine())!;
  if (s.ner && !nerReady) {
    if (!(await modelFile())) return { action: "block", code: "ner_missing" };
    if (!(await loadNer())) return { action: "block", code: "ner_unavailable" };
  }
  const r = await c.protect(text);
  if (!r.ok) return { action: "block", code: r.code, category: r.category };
  if (!r.detections.length && !r.warnings) return { action: "pass", reason: "nothing", nerOff: !s.ner };
  const id = newId();
  if (!s.review) return { action: "send", id, text: r.text };
  if (!panels.size) return { action: "block", code: "no_panel" };
  const p: Pending = { id, tabId, site, original: text, text: r.text, detections: r.detections, warnings: r.warnings, origin: field ? "field" : "page", separate: [] };
  pendings.clear(); // one review at a time; a new send replaces an unanswered one
  pendings.set(id, p);
  broadcast({ type: "event:pending", pending: p });
  return { action: "review", id };
}

chrome.runtime.onMessage.addListener((m: FromPage | FromPanel, sender, reply) => {
  handle(m, sender).then(reply, () => reply({ error: "error" }));
  return true; // async reply
});

async function handle(m: FromPage | FromPanel, sender: chrome.runtime.MessageSender): Promise<unknown> {
  // Page scripts may only use page:* messages; panel:* messages must come from the extension's own
  // pages (side panel, options), recognised by their origin, not by the presence of a tab.
  const fromExtension = sender.id === chrome.runtime.id && !!sender.url?.startsWith(chrome.runtime.getURL(""));
  if (fromExtension === m.type.startsWith("page:")) return { error: "forbidden" };
  if (!fromExtension && !sender.tab?.id) return { error: "forbidden" };
  switch (m.type) {
    case "page:status":
      return { state: await state(), settings: await settings() };
    case "page:intercept":
      return onIntercept(m.text, m.site, sender.tab!.id!, !!m.field);
    case "page:resolve": {
      if (!(await settings()).restoreInPage) return {};
      const c = await engine();
      return c ? c.resolve(m.tokens.slice(0, 200)) : {};
    }
    case "page:blocked-file":
      broadcast({ type: "event:notice", tabId: sender.tab!.id!, site: m.site, text: m.name }); // the panel words it in its language
      return {};
    case "page:answer":
      return {};

    case "panel:status": {
      const c = await engine().catch(() => null);
      const st: Status = { state: await state(), terms: c?.dictionary.length ?? 0, mappings: c ? await c.mappings() : 0, settings: await settings(), ner: await nerStatus() };
      return st;
    }
    case "panel:setup": {
      if (await keyRecord()) return { error: "already_setup" };
      if (m.passphrase.length < MIN_PASSPHRASE) return { error: "passphrase_too_short" };
      const { record, master } = await createKeyRecord(m.passphrase);
      await chrome.storage.local.set({ keyRecord: record });
      await chrome.storage.session.set({ master: toHex(master) });
      broadcast({ type: "event:state", state: "ready" });
      return { ok: true };
    }
    case "panel:unlock": {
      const rec = await keyRecord();
      if (!rec) return { error: "setup" };
      const master = await unlockWith(rec, m.passphrase);
      if (!master) return { error: "wrong_passphrase" };
      await chrome.storage.session.set({ master: toHex(master) });
      core = null;
      broadcast({ type: "event:state", state: "ready" });
      return { ok: true };
    }
    case "panel:lock":
      await chrome.storage.session.remove("master");
      core = null;
      pendings.clear();
      broadcast({ type: "event:state", state: "locked" });
      return { ok: true };
    case "panel:pending":
      return [...pendings.values()][0] ?? null;
    case "panel:approve": {
      const p = pendings.get(m.id);
      if (!p) return { error: "expired" };
      pendings.delete(m.id);
      broadcast({ type: "event:pending", pending: null });
      const r = await sendToTab(p.tabId, { type: "page:send", id: p.id, text: p.text });
      return r ?? { error: "tab_unreachable" };
    }
    case "panel:reject": {
      const p = pendings.get(m.id);
      pendings.delete(m.id);
      broadcast({ type: "event:pending", pending: null });
      if (p) await sendToTab(p.tabId, { type: "page:cancel", id: p.id });
      return { ok: true };
    }
    case "panel:separate": {
      // The user says "JM" is not Jean-Michel Bernard: protect again, keeping that value apart.
      const p = pendings.get(m.id);
      if (!p) return { error: "expired" };
      const separate = [...new Set([...p.separate, m.value])];
      const r = await (await engine())!.protect(p.original, separate);
      if (!r.ok) return { error: r.code };
      const next: Pending = { ...p, text: r.text, detections: r.detections, warnings: r.warnings, separate };
      pendings.set(p.id, next);
      broadcast({ type: "event:pending", pending: next });
      return next;
    }
    case "panel:prepare": {
      if ((await state()) !== "ready") return { error: "locked" };
      if ((await settings()).ner && !nerReady && !(await loadNer())) return { error: "ner_unavailable" };
      const r = await (await engine())!.protect(m.text);
      if (!r.ok) return { error: r.code, category: r.category };
      const tab = await chrome.tabs.get(m.tabId).catch(() => null);
      const site = tab?.url ? new URL(tab.url).hostname : "";
      const p: Pending = { id: newId(), tabId: m.tabId, site, original: m.text, text: r.text, detections: r.detections, warnings: r.warnings, origin: "panel", separate: [] };
      pendings.clear();
      pendings.set(p.id, p);
      broadcast({ type: "event:pending", pending: p });
      return p;
    }
    case "panel:restore": {
      const c = await engine();
      return c ? c.restore(m.text) : { error: "locked" };
    }
    case "panel:last-answer": {
      const c = await engine();
      if (!c) return { error: "locked" };
      const r = (await sendToTab(m.tabId, { type: "page:last-answer" })) as { text?: string } | undefined;
      if (!r?.text) return { text: "" };
      return c.restore(r.text);
    }
    case "panel:selection": {
      const c = await engine();
      if (!c) return { error: "locked" };
      const r = (await sendToTab(m.tabId, { type: "page:selection" })) as { text?: string } | undefined;
      if (!r?.text) return { text: "", noSelection: true };
      return c.restore(r.text);
    }
    case "panel:site-status":
      return siteStatus(m.tabId);
    case "panel:enable-site": {
      // The panel has just been granted this origin by the user (chrome.permissions.request).
      const origin = originsFor(m.host);
      if (!(await chrome.permissions.contains({ origins: origin }))) return { error: "denied" };
      await registerSite(m.host);
      const s = await settings();
      if (!s.customSites.includes(m.host)) await chrome.storage.local.set({ settings: { ...s, customSites: [...s.customSites, m.host] } });
      await chrome.scripting.executeScript({ target: { tabId: m.tabId }, files: ["content.js"] }).catch(() => {});
      return { ok: true };
    }
    case "panel:disable-site": {
      await chrome.scripting.unregisterContentScripts({ ids: [scriptId(m.host)] }).catch(() => {});
      await chrome.permissions.remove({ origins: originsFor(m.host) }).catch(() => {});
      const s = await settings();
      await chrome.storage.local.set({ settings: { ...s, customSites: s.customSites.filter((h) => h !== m.host) } });
      for (const tab of await chrome.tabs.query({})) if (tab.id !== undefined) void sendToTab(tab.id, { type: "page:settings", settings: { ...s, sites: { ...s.sites, [m.host]: false } } });
      return { ok: true };
    }
    case "panel:dictionary": {
      const c = await engine();
      return c ? c.dictionary : { error: "locked" };
    }
    case "panel:set-dictionary": {
      const c = await engine();
      if (!c) return { error: "locked" };
      await c.setDictionary(m.terms);
      return { ok: true, terms: c.dictionary.length };
    }
    case "panel:settings":
      return settings();
    case "panel:set-settings": {
      const before = await settings();
      await chrome.storage.local.set({ settings: m.settings });
      if (before.lang !== m.settings.lang) void badge();
      if (before.amountRanges !== m.settings.amountRanges) (await engine())?.setPolicy(m.settings.amountRanges);
      if (before.ner !== m.settings.ner) {
        (await engine())?.setNer(m.settings.ner ? nerRecognizer : null);
        if (m.settings.ner) void loadNer();
      }
      for (const t of await chrome.tabs.query({})) if (t.id !== undefined) void sendToTab(t.id, { type: "page:settings", settings: m.settings });
      return { ok: true };
    }
    case "panel:ner-status":
      return nerStatus();
    case "panel:ner-load":
      return { ok: await loadNer(), ...(await nerStatus()) };
    case "panel:ner-installed":
      nerReady = false;
      return { ok: true };
    case "panel:stats": {
      const c = await engine();
      return { mappings: c ? await c.mappings() : 0 };
    }
    case "panel:reset": {
      await (await getStore()).clear();
      await chrome.storage.local.remove("keyRecord");
      await chrome.storage.session.remove("master");
      core = null;
      pendings.clear();
      broadcast({ type: "event:state", state: "setup" });
      return { ok: true };
    }
  }
}

// ---- Sites turned on by the user (any site, "Protéger" button on input fields) ----
const BUILTIN = ["claude.ai", "chatgpt.com", "gemini.google.com"];
const scriptId = (host: string) => `site:${host}`;
const originsFor = (host: string) => [`https://${host}/*`, `http://${host}/*`];

async function registerSite(host: string) {
  const id = scriptId(host);
  const existing = await chrome.scripting.getRegisteredContentScripts({ ids: [id] });
  if (existing.length) return;
  await chrome.scripting.registerContentScripts([{ id, matches: originsFor(host), js: ["content.js"], runAt: "document_start", persistAcrossSessions: true }]);
}

async function siteStatus(tabId: number) {
  const tab = await chrome.tabs.get(tabId).catch(() => null);
  // Chrome only tells the page's address for a site the extension can already reach, or after the
  // user clicks the datacool icon on that page (activeTab). Before that, the site is "unknown".
  if (!tab?.url) return { host: "", kind: "unknown" as const };
  const url = new URL(tab.url);
  if (!/^https?:$/.test(url.protocol)) return { host: url.hostname, kind: "unsupported" as const };
  const host = url.hostname;
  if (BUILTIN.some((b) => host === b || host.endsWith(`.${b}`))) return { host, kind: "builtin" as const };
  const on = (await settings()).customSites.includes(host) && (await chrome.permissions.contains({ origins: originsFor(host) }));
  return { host, kind: on ? ("on" as const) : ("off" as const) };
}

// Keyboard shortcut: protect the field being typed in, in the active tab.
chrome.commands?.onCommand.addListener(async (command) => {
  if (command !== "protect-field") return;
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (tab?.id !== undefined) void sendToTab(tab.id, { type: "page:protect-active" });
});

chrome.runtime.onConnect.addListener((port) => {
  if (port.name !== "panel" || !port.sender?.url?.startsWith(chrome.runtime.getURL(""))) return port.disconnect();
  panels.add(port);
  port.onDisconnect.addListener(() => panels.delete(port));
});

// The toolbar icon opens the panel here rather than through openPanelOnActionClick: only a click the
// extension handles itself grants activeTab, which lets the panel read the page's address and offer
// "Activer sur ce site". sidePanel.open must run first, while the click still counts as a user gesture.
chrome.action.onClicked.addListener((tab) => {
  void chrome.sidePanel.open({ windowId: tab.windowId });
});
void chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: false });
void badge();
chrome.runtime.onStartup.addListener(() => void badge());
