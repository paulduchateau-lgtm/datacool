import type { Term } from "@datacool/lite";
import { formatDictionary, normalizeTerms, parseDictionary } from "../dict.js";
import type { FromPanel, Settings, Status } from "../messages.js";

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const ask = <T>(m: FromPanel) => chrome.runtime.sendMessage(m) as Promise<T>;
const HOSTS: [string, string][] = [
  ["claude.ai", "Claude"],
  ["chatgpt.com", "ChatGPT"],
  ["gemini.google.com", "Gemini"],
];

let settings: Settings;

async function saveSettings() {
  await ask({ type: "panel:set-settings", settings });
}

async function load() {
  const st = await ask<Status>({ type: "panel:status" });
  settings = st.settings;
  const ready = st.state === "ready";
  $("locked").hidden = ready;
  $("dict-section").hidden = !ready;
  $("stats").textContent = ready ? `${st.terms} terme${st.terms > 1 ? "s" : ""} · ${st.mappings} correspondance${st.mappings > 1 ? "s" : ""}` : "";
  if (ready) $<HTMLTextAreaElement>("dict").value = formatDictionary(await ask<Term[]>({ type: "panel:dictionary" }));

  const bind = (id: string, key: "review" | "amountRanges" | "restoreInPage") => {
    const el = $<HTMLInputElement>(id);
    el.checked = settings[key];
    el.onchange = () => {
      settings = { ...settings, [key]: el.checked };
      void saveSettings();
    };
  };
  bind("s-review", "review");
  bind("s-amounts", "amountRanges");
  bind("s-inpage", "restoreInPage");

  $("sites").replaceChildren(
    ...HOSTS.map(([host, name]) => {
      const label = document.createElement("label");
      label.className = "check";
      const box = document.createElement("input");
      box.type = "checkbox";
      box.checked = settings.sites[host] !== false;
      box.onchange = () => {
        settings = { ...settings, sites: { ...settings.sites, [host]: box.checked } };
        void saveSettings();
      };
      const text = document.createElement("span");
      text.textContent = `${name} (${host})`;
      label.append(box, text);
      return label;
    }),
  );
}

async function saveTerms(terms: Term[]) {
  const r = await ask<{ ok?: boolean; terms?: number; error?: string }>({ type: "panel:set-dictionary", terms });
  $("dict-status").textContent = r.ok ? `Enregistré : ${r.terms} terme${r.terms! > 1 ? "s" : ""}.` : "Coffre verrouillé : rien n'est enregistré.";
  if (r.ok) await load();
}

$("dict-save").onclick = () => void saveTerms(parseDictionary($<HTMLTextAreaElement>("dict").value));

$("dict-export").onclick = async () => {
  const terms = await ask<Term[]>({ type: "panel:dictionary" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(terms, null, 2)], { type: "application/json" }));
  a.download = "datacool-dictionnaire.json";
  a.click();
  URL.revokeObjectURL(a.href);
};

$("dict-import").onclick = () => $("dict-file").click();
$<HTMLInputElement>("dict-file").onchange = async (e) => {
  const file = (e.target as HTMLInputElement).files?.[0];
  if (!file) return;
  try {
    const data = JSON.parse(await file.text());
    const incoming = normalizeTerms(Array.isArray(data) ? data : data.terms ?? []);
    const existing = parseDictionary($<HTMLTextAreaElement>("dict").value);
    await saveTerms([...existing, ...incoming]);
  } catch {
    $("dict-status").textContent = "Fichier illisible : un tableau JSON de { category, term } est attendu.";
  }
};

$("reset").onclick = async () => {
  if (!confirm("Effacer le coffre, le dictionnaire et toutes les correspondances de ce navigateur ? Les codes déjà envoyés ne pourront plus être retraduits. Cette action est définitive.")) return;
  await ask({ type: "panel:reset" });
  $("reset-status").textContent = "Tout est effacé.";
  await load();
};

void load();
