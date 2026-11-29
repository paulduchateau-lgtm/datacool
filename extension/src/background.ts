/**
 * Service worker: holds the engine, the vault and the lock. The only extension context that sees
 * the master key. Nothing leaves the browser: no fetch, no telemetry.
 */
import { Core } from "./core.js";
import { createKeyRecord, MIN_PASSPHRASE, toHex, unlockWith, type KeyRecord } from "./keyring.js";
import { DEFAULT_SETTINGS, type FromPage, type FromPanel, type InterceptResult, type PanelEvent, type Pending, type Settings, type State, type Status, type ToPage } from "./messages.js";
import { IdbMappingStore, openDb } from "./store.js";

let store: Promise<IdbMappingStore> | null = null;
let core: Promise<Core> | null = null;
const pendings = new Map<string, Pending>();
const panels = new Set<chrome.runtime.Port>();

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
    return Core.open(master, await getStore(), (await settings()).amountRanges);
  })().catch((e) => {
    core = null;
    throw e;
  });
  return core;
}

function broadcast(e: PanelEvent) {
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

async function onIntercept(text: string, site: string, tabId: number): Promise<InterceptResult> {
  const s = await settings();
  if (s.sites[site] === false) return { action: "pass" };
  const st = await state();
  if (st !== "ready") return { action: "block", code: st };
  const c = (await engine())!;
  const r = await c.protect(text);
  if (!r.ok) return { action: "block", code: r.code, category: r.category };
  if (!r.detections.length && !r.warnings) return { action: "pass" };
  const id = newId();
  if (!s.review) return { action: "send", id, text: r.text };
  if (!panels.size) return { action: "block", code: "no_panel" };
  const p: Pending = { id, tabId, site, original: text, text: r.text, detections: r.detections, warnings: r.warnings, origin: "page" };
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
      return onIntercept(m.text, m.site, sender.tab!.id!);
    case "page:resolve": {
      if (!(await settings()).restoreInPage) return {};
      const c = await engine();
      return c ? c.resolve(m.tokens.slice(0, 200)) : {};
    }
    case "page:blocked-file":
      broadcast({ type: "event:notice", tabId: sender.tab!.id!, site: m.site, text: `Fichier « ${m.name} » non joint : Datacool Lite ne protège que le texte.` });
      return {};
    case "page:answer":
      return {};

    case "panel:status": {
      const c = await engine().catch(() => null);
      const st: Status = { state: await state(), terms: c?.dictionary.length ?? 0, mappings: c ? await c.mappings() : 0, settings: await settings() };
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
    case "panel:prepare": {
      if ((await state()) !== "ready") return { error: "locked" };
      const r = await (await engine())!.protect(m.text);
      if (!r.ok) return { error: r.code, category: r.category };
      const tab = await chrome.tabs.get(m.tabId).catch(() => null);
      const site = tab?.url ? new URL(tab.url).hostname : "";
      const p: Pending = { id: newId(), tabId: m.tabId, site, original: m.text, text: r.text, detections: r.detections, warnings: r.warnings, origin: "panel" };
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
      if (before.amountRanges !== m.settings.amountRanges) (await engine())?.setPolicy(m.settings.amountRanges);
      for (const t of await chrome.tabs.query({})) if (t.id !== undefined) void sendToTab(t.id, { type: "page:settings", settings: m.settings });
      return { ok: true };
    }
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

chrome.runtime.onConnect.addListener((port) => {
  if (port.name !== "panel" || !port.sender?.url?.startsWith(chrome.runtime.getURL(""))) return port.disconnect();
  panels.add(port);
  port.onDisconnect.addListener(() => panels.delete(port));
});

chrome.runtime.onInstalled.addListener(() => {
  void chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
});
void chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
