/**
 * Where each site keeps its input box, its send button and its answers. These selectors follow
 * the sites' current markup and will break when a site changes it: in that case the extension
 * blocks the send (it cannot read or replace the text) rather than letting the original through.
 */
export interface Site {
  host: string;
  composer: string[];
  send: string[];
  answers: string[];
}

export const ADAPTERS: Site[] = [
  {
    host: "claude.ai",
    composer: ['div.ProseMirror[contenteditable="true"]', 'fieldset [contenteditable="true"]'],
    send: ['button[aria-label="Send message"]', 'button[aria-label="Envoyer le message"]', 'button[aria-label="Envoyer un message"]'],
    answers: ["[data-is-streaming]", ".font-claude-response", ".font-claude-message"],
  },
  {
    host: "chatgpt.com",
    // Desktop signed in: ProseMirror (#prompt-textarea). Signed out (checked 29 Nov. 2026): a plain
    // textarea named "prompt", send button labelled "Envoyer un message".
    composer: ['#prompt-textarea[contenteditable="true"]', "#prompt-textarea", 'textarea[name="prompt"]'],
    send: ['[data-testid="send-button"]', "#composer-submit-button", 'button[aria-label="Envoyer un message"]', 'button[aria-label="Send message"]', 'button[aria-label="Send prompt"]'],
    answers: ['[data-message-author-role="assistant"]'],
  },
  {
    host: "gemini.google.com",
    composer: ['rich-textarea .ql-editor[contenteditable="true"]', '.ql-editor[contenteditable="true"]'],
    // Checked 29 Nov. 2026 (signed out): Quill editor, send button labelled "Envoyer un message".
    send: ["button.send-button", 'button[aria-label="Envoyer un message"]', 'button[aria-label="Send message"]'],
    answers: ["model-response message-content", "model-response"],
  },
  // Local test bench (dev build only, see build.mjs).
  { host: "localhost", composer: ["#composer"], send: ["#send"], answers: [".answer"] },
  { host: "127.0.0.1", composer: ["#composer"], send: ["#send"], answers: [".answer"] },
];

export function siteFor(host: string): Site | undefined {
  return ADAPTERS.find((s) => host === s.host || host.endsWith(`.${s.host}`));
}

function first(selectors: string[], root: ParentNode = document): HTMLElement | null {
  for (const sel of selectors) {
    const all = [...root.querySelectorAll<HTMLElement>(sel)].filter((e) => e.isConnected && e.getClientRects().length);
    if (all.length) return all[all.length - 1]!;
  }
  return null;
}

export const composerOf = (s: Site) => first(s.composer);
export const sendButtonOf = (s: Site) => first(s.send);

export function lastAnswerOf(s: Site): string {
  for (const sel of s.answers) {
    const all = document.querySelectorAll<HTMLElement>(sel);
    const last = all[all.length - 1];
    if (last) return last.innerText;
  }
  return "";
}

/** True when `target` is (inside) one of the site's send buttons. */
export function isSendTarget(s: Site, target: EventTarget | null): boolean {
  if (!(target instanceof Element)) return false;
  return s.send.some((sel) => !!target.closest(sel));
}

export function isComposerTarget(s: Site, target: EventTarget | null): boolean {
  if (!(target instanceof Element)) return false;
  return s.composer.some((sel) => !!target.closest(sel));
}
