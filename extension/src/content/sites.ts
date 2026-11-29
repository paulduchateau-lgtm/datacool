/**
 * Where each site keeps its input box, its send button and its answers. These selectors follow
 * the sites' current markup and will break when a site changes it. When the input box can no
 * longer be found, Enter in any editable field is held back and reported (src/content/index.ts);
 * a click on a send button that no selector matches cannot be caught.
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
    // Signed in (checked 30 Nov. 2026): ProseMirror editor without the old #prompt-textarea id,
    // marked data-composer-markdown; send button = the composer form's submit button (aria-label
    // "Envoyer" in French, so matched by structure, not by label); answers in [data-response-body].
    // Signed out: a plain textarea ("prompt", or #mobile-composer-prompt).
    composer: [
      'form [data-composer-markdown][contenteditable="true"]',
      'form .ProseMirror[contenteditable="true"]',
      '#prompt-textarea[contenteditable="true"]',
      "#prompt-textarea",
      'textarea[name="prompt"]',
      "textarea#mobile-composer-prompt",
    ],
    send: [
      '[data-testid="send-button"]',
      "#composer-submit-button",
      'form:has([data-composer-markdown], #prompt-textarea, textarea[name="prompt"], #mobile-composer-prompt) button[type="submit"]',
      'button[aria-label="Envoyer un message"]',
      'button[aria-label="Send message"]',
      'button[aria-label="Send prompt"]',
    ],
    answers: ["[data-response-body]", "[data-dil-response]", '[data-message-author-role="assistant"]'],
  },
  {
    host: "gemini.google.com",
    composer: ['rich-textarea .ql-editor[contenteditable="true"]', '.ql-editor[contenteditable="true"]'],
    // Checked 29 Nov. 2026 (signed out): Quill editor, send button labelled "Envoyer un message".
    send: ["button.send-button", 'button[aria-label="Envoyer un message"]', 'button[aria-label="Send message"]'],
    answers: ["model-response message-content", "model-response"],
  },
  // Local test bench (dev build only, see build.mjs). localhost is left generic: it tests the any-site mode.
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
    if (last) return readableText(last);
  }
  return "";
}

/** Not part of what the reader sees: screen-reader labels, icons, buttons, status regions. */
const SKIP = '.sr-only, [aria-hidden="true"], button, svg, style, script, [role="status"], [role="tooltip"]';
const BLOCK = new Set(["P", "LI", "H1", "H2", "H3", "H4", "H5", "H6", "PRE", "BLOCKQUOTE", "TR", "UL", "OL", "TABLE", "HR"]);

/**
 * The answer as the reader sees it. Leaves out what innerText would bring along on Claude: the
 * "Claude a répondu" label for screen readers, the collapsible reasoning header (a group holding
 * its toggle button), icon glyphs.
 */
export function readableText(root: HTMLElement): string {
  let out = "";
  const walk = (node: Node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      out += (node as Text).data;
      return;
    }
    if (!(node instanceof HTMLElement)) return;
    if (node.matches(SKIP)) return;
    if (node.getAttribute("role") === "group" && [...node.children].some((c) => c.tagName === "BUTTON")) return;
    if (node.tagName === "BR") {
      out += "\n";
      return;
    }
    const block = BLOCK.has(node.tagName);
    if (block) out += "\n";
    node.childNodes.forEach(walk);
    if (block) out += "\n";
  };
  walk(root);
  return out
    .replace(/[ \t\u00a0]+/g, " ")
    .replace(/ *\n */g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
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
