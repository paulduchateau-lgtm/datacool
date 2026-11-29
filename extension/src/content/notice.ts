/**
 * Small status card at the bottom right of the site, in a closed shadow root (the site's scripts
 * cannot reach into it). It never shows a real value.
 */
type Tone = "ok" | "info" | "warn" | "block";

let root: ShadowRoot | null = null;
let timer: ReturnType<typeof setTimeout> | undefined;

// The datacool pill (Paper « Chill llm »), static markup.
const PILL = `<svg viewBox="0 0 100 100" aria-hidden="true"><g transform="rotate(-32 50 50)"><rect x="20.5" y="39" width="66" height="30" rx="15" fill="#111"/><path d="M32 35H50V65H32A15 15 0 0 1 32 35Z" fill="#FF8FB1"/><path d="M50 35H68A15 15 0 0 1 68 65H50Z" fill="#00A6D6"/><path d="M50 35V65" stroke="#111" stroke-width="6"/><rect x="17" y="35" width="66" height="30" rx="15" fill="none" stroke="#111" stroke-width="6"/></g></svg>`;

const CSS = `
  :host { all: initial; }
  .card { position: fixed; right: 20px; bottom: 20px; z-index: 2147483647; max-width: 340px;
    font: 13px/18px Inter, system-ui, -apple-system, sans-serif; color: #13261F; background: #FFFFFF;
    border: 2px solid #111111; border-left: 6px solid var(--tone); border-radius: 12px;
    padding: 10px 12px; box-shadow: 4px 4px 0 #111111; display: flex; gap: 10px; align-items: flex-start; }
  .brand { display: flex; align-items: center; gap: 6px; font-weight: 700; white-space: nowrap; }
  .brand svg { width: 22px; height: 22px; flex-shrink: 0; }
  .close { margin-left: auto; border: 0; background: none; color: #5E6B66; cursor: pointer; font: inherit; padding: 0 0 0 6px; }
  .ok { --tone: #2F7A55; } .info { --tone: #1F6B4F; } .warn { --tone: #9A6410; } .block { --tone: #B23A2B; }
`;

function ensure(): ShadowRoot {
  if (root) return root;
  const host = document.createElement("datacool-notice");
  document.documentElement.appendChild(host);
  root = host.attachShadow({ mode: "closed" });
  const style = document.createElement("style");
  style.textContent = CSS;
  root.appendChild(style);
  return root;
}

export function notify(text: string, tone: Tone) {
  const r = ensure();
  r.querySelector(".card")?.remove();
  const card = document.createElement("div");
  card.className = `card ${tone}`;
  card.setAttribute("role", tone === "block" ? "alert" : "status");
  const brand = document.createElement("span");
  brand.className = "brand";
  brand.innerHTML = PILL; // constant markup, no data
  brand.append("datacool");
  const msg = document.createElement("span");
  msg.textContent = text;
  const close = document.createElement("button");
  close.className = "close";
  close.textContent = "×";
  close.setAttribute("aria-label", "Fermer");
  close.onclick = () => card.remove();
  card.append(brand, msg, close);
  r.appendChild(card);
  clearTimeout(timer);
  if (tone === "ok" || tone === "info") timer = setTimeout(() => card.remove(), tone === "ok" ? 2500 : 8000);
}
