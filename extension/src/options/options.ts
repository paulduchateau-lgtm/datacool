import type { Term } from "@datacool/lite";
import { formatDictionary, normalizeTerms, parseDictionary } from "../dict.js";
import type { FromPanel, NerStatus, Settings, Status } from "../messages.js";
import { deleteModel, installModel, MODEL, MODEL_URL } from "../ner/model.js";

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
  renderNer(st.ner);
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

// ---- Name detector ----
function renderNer(n: NerStatus) {
  const box = $("ner-state");
  box.className = `callout ${n.installed ? (n.enabled ? "ok" : "") : "warn"}`;
  box.textContent = !n.installed
    ? "Modèle non installé : seuls le dictionnaire et les formes reconnaissables sont protégés."
    : n.enabled
      ? `Modèle installé et activé${n.ready ? `, chargé (${n.backend === "webgpu" ? "carte graphique" : "processeur"})` : ", chargé au premier envoi"}.`
      : "Modèle installé, détection désactivée.";
  $("ner-install").hidden = n.installed;
  $("ner-toggle-row").hidden = !n.installed;
  $("ner-delete").hidden = !n.installed;
  $("ner-test").hidden = !n.installed || !n.enabled;
  const t = $<HTMLInputElement>("s-ner");
  t.checked = n.enabled;
  t.onchange = async () => {
    settings = { ...settings, ner: t.checked };
    await saveSettings();
    await load();
  };
}

async function afterInstall(r: Awaited<ReturnType<typeof installModel>>) {
  if (r !== "ok") {
    $("ner-progress").textContent = r === "hash_mismatch" ? "Le fichier ne correspond pas au modèle attendu (empreinte différente) : il a été supprimé." : "Le fichier n'a pas la taille attendue : il a été supprimé.";
    return;
  }
  $("ner-progress").textContent = "Modèle vérifié et installé.";
  await ask({ type: "panel:ner-installed" });
  settings = { ...settings, ner: true };
  await saveSettings();
  await load();
}

const progress = (n: number) => ($("ner-progress").textContent = `${Math.floor((100 * n) / MODEL.size)} % (${Math.round(n / 1e6)} Mo sur ${Math.round(MODEL.size / 1e6)})`);

$("ner-download").onclick = async () => {
  // Access to Hugging Face is asked only now, and given back once the file is in place.
  const origins = ["https://huggingface.co/*", "https://*.hf.co/*"];
  if (!(await chrome.permissions.request({ origins }))) return void ($("ner-progress").textContent = "Téléchargement annulé.");
  try {
    $("ner-progress").textContent = "Connexion à Hugging Face…";
    const res = await fetch(MODEL_URL, { credentials: "omit", referrerPolicy: "no-referrer" });
    if (!res.ok || !res.body) throw new Error(String(res.status));
    $("ner-progress").textContent = "Téléchargement…";
    const r = await installModel(res.body, progress);
    if (r === "ok") $("ner-progress").textContent = "Vérification de l'empreinte…";
    await afterInstall(r);
  } catch {
    $("ner-progress").textContent = "Téléchargement interrompu. Réessayez, ou importez le fichier.";
  } finally {
    await chrome.permissions.remove({ origins }).catch(() => {});
  }
};

$("ner-import").onclick = () => $("ner-file").click();
$<HTMLInputElement>("ner-file").onchange = async (e) => {
  const file = (e.target as HTMLInputElement).files?.[0];
  if (!file) return;
  $("ner-progress").textContent = "Copie…";
  await afterInstall(await installModel(file.stream(), progress));
};

$("ner-delete").onclick = async () => {
  if (!confirm("Supprimer le modèle de détection des noms (580 Mo) ? Il faudra le réinstaller pour s'en servir.")) return;
  settings = { ...settings, ner: false };
  await saveSettings();
  await deleteModel();
  await ask({ type: "panel:ner-installed" });
  $("ner-progress").textContent = "Modèle supprimé.";
  await load();
};

$("ner-test").onclick = async () => {
  $("ner-test-out").textContent = "Chargement du modèle…";
  const r = await ask<{ ok: boolean; backend: string }>({ type: "panel:ner-load" });
  if (!r.ok) return void ($("ner-test-out").textContent = "Le modèle ne se charge pas sur cet appareil.");
  $("ner-test-out").textContent = `Chargé (${r.backend === "webgpu" ? "carte graphique" : "processeur"}). Ouvrez le panneau et préparez un message dans « Rédiger ici » pour voir ce qu'il repère.`;
};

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
