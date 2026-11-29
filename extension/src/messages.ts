/**
 * Messages between the page script, the side panel and the service worker.
 *
 * Rule: real values (names, e-mails…) never reach the page script, except restored answers when
 * the user has turned on "Afficher les vrais noms dans la page" (off by default).
 */
import type { Category } from "@datacool/lite";

export type State = "setup" | "locked" | "ready";

export interface Settings {
  /** Review each message in the side panel before it leaves (default true). */
  review: boolean;
  /** Replace tokens by real values in the site's page (default false: the site could read them). */
  restoreInPage: boolean;
  /** Replace amounts by a range instead of keeping them (default false). */
  amountRanges: boolean;
  /** Protection active per site host. */
  sites: Record<string, boolean>;
  /** Name detector (GLiNER). When on, a send waits for it and is blocked if it cannot run. */
  ner: boolean;
  /** Interface language: "auto" (browser language) or fr, en, es, de, it, pt. */
  lang: string;
  /** Other sites the user turned datacool on for (host names): "Protéger" button on input fields. */
  customSites: string[];
  /** On Claude, ChatGPT, Gemini: tell the AI, once per conversation, that the codes are pseudonyms (default true). */
  llmNote: boolean;
}

export const DEFAULT_SETTINGS: Settings = { review: true, restoreInPage: false, amountRanges: false, sites: {}, ner: false, lang: "auto", customSites: [], llmNote: true };

export interface NerStatus {
  enabled: boolean;
  installed: boolean;
  ready: boolean;
  backend: string;
}

export interface DetectionView {
  category: Category;
  value: string;
  replacement: string;
  /** Read as a variant of a known value (typo, initials…) and given its code. */
  link?: { canonical: string; reason: string; category?: Category };
}

export interface Pending {
  id: string;
  tabId: number;
  site: string;
  original: string;
  text: string;
  detections: DetectionView[];
  warnings: number;
  /** "page": intercepted in the site's composer; "panel": written in the panel; "field": an input field of any site. */
  origin: "page" | "panel" | "field";
  /** Values the user asked to keep apart from what they were linked to. */
  separate: string[];
}

/** Page script → service worker. */
export type FromPage =
  | { type: "page:status" }
  | { type: "page:intercept"; text: string; site: string; field?: boolean }
  | { type: "page:resolve"; tokens: string[] }
  | { type: "page:answer"; text: string }
  | { type: "page:blocked-file"; site: string; name: string };

/** Service worker → page script. */
export type ToPage =
  | { type: "page:send"; id: string; text: string }
  | { type: "page:cancel"; id: string; reason?: string }
  | { type: "page:last-answer" }
  | { type: "page:selection" }
  | { type: "page:protect-active" }
  | { type: "page:settings"; settings: Settings };

export type InterceptResult =
  | { action: "pass"; reason: "off" | "nothing"; nerOff?: boolean } // protection off for this site, or nothing to protect
  | { action: "send"; id: string; text: string } // no review: send this text now
  | { action: "review"; id: string } // wait for the side panel
  | { action: "block"; code: "locked" | "setup" | "no_panel" | "transmission_blocked" | "ner_unavailable" | "ner_missing" | "error"; category?: string };

/** Side panel / options → service worker. */
export type FromPanel =
  | { type: "panel:status" }
  | { type: "panel:setup"; passphrase: string }
  | { type: "panel:unlock"; passphrase: string }
  | { type: "panel:lock" }
  | { type: "panel:pending" }
  | { type: "panel:approve"; id: string }
  | { type: "panel:reject"; id: string }
  | { type: "panel:separate"; id: string; value: string }
  | { type: "panel:prepare"; text: string; tabId: number }
  | { type: "panel:restore"; text: string }
  | { type: "panel:last-answer"; tabId: number }
  | { type: "panel:selection"; tabId: number }
  | { type: "panel:site-status"; tabId: number }
  | { type: "panel:enable-site"; tabId: number; host: string }
  | { type: "panel:disable-site"; host: string }
  | { type: "panel:dictionary" }
  | { type: "panel:set-dictionary"; terms: { category: Category; term: string }[] }
  | { type: "panel:settings" }
  | { type: "panel:set-settings"; settings: Settings }
  | { type: "panel:stats" }
  | { type: "panel:ner-status" }
  | { type: "panel:ner-load" }
  | { type: "panel:ner-installed" }
  | { type: "panel:reset" };

export interface Status {
  state: State;
  terms: number;
  mappings: number;
  settings: Settings;
  ner: NerStatus;
}

/** Extension-wide events pushed to open panels. */
export type PanelEvent = { type: "event:pending"; pending: Pending | null } | { type: "event:state"; state: State } | { type: "event:notice"; tabId: number; site: string; text: string };

export const SITES: Record<string, string> = {
  "claude.ai": "Claude",
  "chatgpt.com": "ChatGPT",
  "gemini.google.com": "Gemini",
  localhost: "Banc de test",
  "127.0.0.1": "Banc de test",
};

/** Where the panel stands on the current tab. */
export interface SiteStatus {
  host: string;
  /** "builtin": Claude, ChatGPT, Gemini; "on": turned on by the user; "off": can be turned on; "unsupported": browser page. */
  kind: "builtin" | "on" | "off" | "unsupported" | "unknown";
}
