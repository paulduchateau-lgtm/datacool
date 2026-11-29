/**
 * Small status card at the bottom right of the site, in a closed shadow root (the site's scripts
 * cannot reach into it). It never shows a real value.
 */
type Tone = "ok" | "info" | "warn" | "block";

let root: ShadowRoot | null = null;
let timer: ReturnType<typeof setTimeout> | undefined;

const CSS = `
  :host { all: initial; }
  .card { position: fixed; right: 20px; bottom: 20px; z-index: 2147483647; max-width: 340px;
    font: 13px/18px Inter, system-ui, -apple-system, sans-serif; color: #13261F; background: #FFFFFF;
    border: 1px solid #D5DED8; border-left: 3px solid var(--tone); border-radius: 10px;
    padding: 10px 12px 10px 12px; box-shadow: 0 6px 24px rgba(19, 38, 31, 0.12); display: flex; gap: 10px; }
  .brand { font-weight: 600; white-space: nowrap; }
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
  brand.textContent = "Datacool";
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
