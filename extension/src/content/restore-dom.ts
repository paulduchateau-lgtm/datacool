/**
 * Optional, off by default: replaces tokens by real values in the site's page. Once shown, the
 * site's own scripts can read those values from the page; the settings say so.
 * Text nodes inside the input box are never touched.
 */
import type { Site } from "./sites.js";

const TOKEN = /\[\[(?:PER|ORG|PRJ|MAIL|TEL|REF|MNT|LOC|DATE)_[0-9A-F]{6}\]\]/g;
let observer: MutationObserver | null = null;
const cache = new Map<string, string>();

function editable(n: Node) {
  const el = n.parentElement;
  return !el || !!el.closest('[contenteditable="true"], textarea, input, datacool-notice');
}

export function startInPageRestore(site: Site, resolve: (tokens: string[]) => Promise<Record<string, string>>) {
  if (observer) return;
  let queued = new Set<Text>();
  let scheduled = false;

  const flush = async () => {
    scheduled = false;
    const nodes = [...queued];
    queued = new Set();
    const wanted = new Set<string>();
    for (const n of nodes) for (const m of n.data.matchAll(TOKEN)) if (!cache.has(m[0])) wanted.add(m[0]);
    if (wanted.size) Object.entries(await resolve([...wanted])).forEach(([k, v]) => cache.set(k, v));
    for (const n of nodes) {
      if (!n.isConnected || editable(n)) continue;
      const next = n.data.replace(TOKEN, (t) => cache.get(t) ?? t);
      if (next !== n.data) n.data = next;
    }
  };

  const queue = (n: Node) => {
    if (n.nodeType === Node.TEXT_NODE) {
      if (TOKEN.test((n as Text).data)) queued.add(n as Text);
      TOKEN.lastIndex = 0;
    } else if (n.nodeType === Node.ELEMENT_NODE) {
      const w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT);
      for (let t = w.nextNode(); t; t = w.nextNode()) queue(t);
      return;
    }
    if (!scheduled && queued.size) {
      scheduled = true;
      setTimeout(() => void flush(), 50);
    }
  };

  observer = new MutationObserver((records) => {
    for (const r of records) {
      if (r.type === "characterData") queue(r.target);
      else r.addedNodes.forEach(queue);
    }
  });
  observer.observe(document.body, { subtree: true, childList: true, characterData: true });
  queue(document.body);
  void site;
}

export function stopInPageRestore() {
  observer?.disconnect();
  observer = null;
  cache.clear();
}
