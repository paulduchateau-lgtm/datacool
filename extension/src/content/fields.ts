/**
 * Any site the user turned datacool on for: a small "Protéger" button follows the input field
 * being typed in (textarea, text input, rich editor). A click (or the keyboard shortcut) replaces
 * the field's text with its protected version, after review in the panel. Sending stays the site's
 * own business: on an unknown site, what triggers a send cannot be guessed reliably.
 *
 * The button lives in a closed shadow root: the site's scripts cannot reach into it.
 */
const TEXT_INPUTS = new Set(["text", "search", ""]);

/** The editable element a target belongs to, or null (password, e-mail, number fields are left alone). */
export function editableOf(target: EventTarget | null): HTMLElement | null {
  if (!(target instanceof HTMLElement)) return null;
  if (target instanceof HTMLTextAreaElement) return target.readOnly || target.disabled ? null : target;
  if (target instanceof HTMLInputElement) return TEXT_INPUTS.has(target.type) && !target.readOnly && !target.disabled ? target : null;
  const host = target.closest<HTMLElement>('[contenteditable=""], [contenteditable="true"], [contenteditable="plaintext-only"]');
  if (!host) return null;
  // The outermost editable root: rich editors nest editable nodes.
  let root = host;
  for (let p = root.parentElement; p; p = p.parentElement) if (p.isContentEditable) root = p;
  return root;
}

const CSS = `
  :host { all: initial; }
  button { position: fixed; z-index: 2147483646; display: flex; align-items: center; gap: 6px;
    font: 600 12px/16px Inter, system-ui, -apple-system, sans-serif; color: #111; background: #FFD23F;
    border: 2px solid #111; border-radius: 999px; padding: 4px 10px 4px 6px; box-shadow: 2px 2px 0 #111;
    cursor: pointer; }
  button:hover { transform: translate(-1px, -1px); box-shadow: 3px 3px 0 #111; }
  button[hidden] { display: none; }
  svg { width: 18px; height: 18px; }
`;
const PILL = `<svg viewBox="0 0 100 100" aria-hidden="true"><g transform="rotate(-32 50 50)"><rect x="20.5" y="39" width="66" height="30" rx="15" fill="#111"/><path d="M32 35H50V65H32A15 15 0 0 1 32 35Z" fill="#FF8FB1"/><path d="M50 35H68A15 15 0 0 1 68 65H50Z" fill="#00A6D6"/><path d="M50 35V65" stroke="#111" stroke-width="6"/><rect x="17" y="35" width="66" height="30" rx="15" fill="none" stroke="#111" stroke-width="6"/></g></svg>`;

export interface FieldButton {
  /** The field the button is attached to (the last one focused). */
  current(): HTMLElement | null;
  setLabel(label: string, title: string): void;
  destroy(): void;
}

export function startFieldButton(onProtect: (field: HTMLElement) => void, label: string, title: string): FieldButton {
  const host = document.createElement("datacool-field");
  const root = host.attachShadow({ mode: "closed" });
  const style = document.createElement("style");
  style.textContent = CSS;
  const button = document.createElement("button");
  button.type = "button";
  button.hidden = true;
  button.innerHTML = PILL; // constant markup, no data
  const text = document.createElement("span");
  button.append(text);
  root.append(style, button);
  document.documentElement.appendChild(host);

  let field: HTMLElement | null = null;
  let hideTimer: ReturnType<typeof setTimeout> | undefined;

  const place = () => {
    if (!field || !field.isConnected) return void (button.hidden = true);
    const r = field.getBoundingClientRect();
    if (r.width < 120 || r.height < 18 || r.bottom < 0 || r.top > innerHeight) return void (button.hidden = true);
    button.hidden = false;
    const w = button.offsetWidth || 100;
    button.style.left = `${Math.max(4, Math.min(r.right - w - 6, innerWidth - w - 4))}px`;
    button.style.top = `${Math.max(4, Math.min(r.bottom - 30, innerHeight - 30))}px`;
  };

  const onFocus = (e: FocusEvent) => {
    const f = editableOf(e.target);
    if (!f) return;
    clearTimeout(hideTimer);
    field = f;
    place();
  };
  const onBlur = () => {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => (button.hidden = true), 250);
  };
  // Keep the focus (and the selection) in the field when the button is pressed.
  button.addEventListener("mousedown", (e) => e.preventDefault());
  button.addEventListener("click", () => field && onProtect(field));

  document.addEventListener("focusin", onFocus, true);
  document.addEventListener("focusout", onBlur, true);
  addEventListener("scroll", place, true);
  addEventListener("resize", place);
  const watch = setInterval(place, 800); // fields grow while typing

  const setLabel = (l: string, ti: string) => {
    text.textContent = l;
    button.title = ti;
    button.setAttribute("aria-label", ti);
  };
  setLabel(label, title);

  return {
    current: () => (field?.isConnected ? field : null),
    setLabel,
    destroy() {
      document.removeEventListener("focusin", onFocus, true);
      document.removeEventListener("focusout", onBlur, true);
      removeEventListener("scroll", place, true);
      removeEventListener("resize", place);
      clearInterval(watch);
      host.remove();
    },
  };
}
