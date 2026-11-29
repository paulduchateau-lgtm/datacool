import type { Term } from "@datacool/lite";
import { formatDictionary, normalizeTerms, parseDictionary } from "../dict.js";
import { LANG_NAMES, LANGS, localize, messages, resolveLang } from "../i18n.js";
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
let t = messages(resolveLang(undefined));

async function saveSettings() {
  await ask({ type: "panel:set-settings", settings });
}

async function load() {
  const st = await ask<Status>({ type: "panel:status" });
  settings = st.settings;
  const lang = resolveLang(settings.lang);
  t = messages(lang);
  localize(document, lang);
  const sel = $<HTMLSelectElement>("s-lang");
  sel.replaceChildren(
    ...[["auto", t("set.langAuto")], ...LANGS.map((l) => [l, LANG_NAMES[l]])].map(([v, n]) => Object.assign(document.createElement("option"), { value: v!, textContent: n! })),
  );
  sel.value = settings.lang ?? "auto";
  sel.onchange = async () => {
    settings = { ...settings, lang: sel.value };
    await saveSettings();
    await load();
  };
  const ready = st.state === "ready";
  $("locked").hidden = ready;
  $("dict-section").hidden = !ready;
  $("stats").textContent = ready ? t("opt.stats")(st.terms, st.mappings) : "";
  if (ready) $<HTMLTextAreaElement>("dict").value = formatDictionary(await ask<Term[]>({ type: "panel:dictionary" }));

  const bind = (id: string, key: "review" | "amountRanges" | "restoreInPage" | "llmNote") => {
    const el = $<HTMLInputElement>(id);
    el.checked = settings[key] !== false && (key === "llmNote" || !!settings[key]);
    el.onchange = () => {
      settings = { ...settings, [key]: el.checked };
      void saveSettings();
    };
  };
  renderNer(st.ner);
  bind("s-review", "review");
  bind("s-amounts", "amountRanges");
  bind("s-inpage", "restoreInPage");
  bind("s-llmnote", "llmNote");
  // Opened from the panel's "install name detection" callout: go straight to that section.
  if (location.hash === "#ner") {
    $("ner-section").scrollIntoView({ block: "start" });
    $("ner-section").classList.add("focus");
  }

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
    customSites(),
  );
}

/** Sites turned on from the panel, each with a way to turn it off (access given back to Chrome). */
function customSites() {
  const wrap = document.createElement("div");
  const h = document.createElement("h2");
  h.textContent = t("set.customSites");
  h.style.marginTop = "18px";
  wrap.append(h);
  if (!settings.customSites?.length) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = t("set.noCustom");
    wrap.append(p);
    return wrap;
  }
  for (const host of settings.customSites) {
    const row = document.createElement("div");
    row.className = "check";
    row.style.gridTemplateColumns = "1fr auto";
    const name = document.createElement("span");
    name.textContent = host;
    const remove = document.createElement("button");
    remove.className = "link";
    remove.textContent = t("set.remove");
    remove.onclick = async () => {
      await ask({ type: "panel:disable-site", host });
      await load();
    };
    row.append(name, remove);
    wrap.append(row);
  }
  return wrap;
}

async function saveTerms(terms: Term[]) {
  const r = await ask<{ ok?: boolean; terms?: number; error?: string }>({ type: "panel:set-dictionary", terms });
  $("dict-status").textContent = r.ok ? t("dict.saved")(r.terms!) : t("dict.lockedNot");
  if (r.ok) await load();
}

// ---- Name detector ----
function renderNer(n: NerStatus) {
  const box = $("ner-state");
  box.className = `callout ${n.installed ? (n.enabled ? "ok" : "") : "warn"}`;
  box.textContent = !n.installed ? t("ner.missing") : n.enabled ? t("ner.on")(n.ready ? (n.backend === "webgpu" ? t("ner.gpu") : t("ner.cpu")) : null) : t("ner.off");
  $("ner-install").hidden = n.installed;
  $("ner-toggle-row").hidden = !n.installed;
  $("ner-delete").hidden = !n.installed;
  $("ner-test").hidden = !n.installed || !n.enabled;
  const toggle = $<HTMLInputElement>("s-ner");
  toggle.checked = n.enabled;
  toggle.onchange = async () => {
    settings = { ...settings, ner: toggle.checked };
    await saveSettings();
    await load();
  };
}

async function afterInstall(r: Awaited<ReturnType<typeof installModel>>) {
  if (r !== "ok") {
    $("ner-progress").textContent = r === "hash_mismatch" ? t("ner.hashMismatch") : t("ner.sizeMismatch");
    return;
  }
  $("ner-progress").textContent = t("ner.installed");
  await ask({ type: "panel:ner-installed" });
  settings = { ...settings, ner: true };
  await saveSettings();
  await load();
}

const progress = (n: number) => ($("ner-progress").textContent = t("ner.progress")(Math.floor((100 * n) / MODEL.size), Math.round(n / 1e6), Math.round(MODEL.size / 1e6)));

$("ner-download").onclick = async () => {
  // Access to Hugging Face is asked only now, and given back once the file is in place.
  const origins = ["https://huggingface.co/*", "https://*.hf.co/*"];
  if (!(await chrome.permissions.request({ origins }))) return void ($("ner-progress").textContent = t("ner.cancelled"));
  try {
    $("ner-progress").textContent = t("ner.connecting");
    const res = await fetch(MODEL_URL, { credentials: "omit", referrerPolicy: "no-referrer" });
    if (!res.ok || !res.body) throw new Error(String(res.status));
    $("ner-progress").textContent = t("ner.downloading");
    const r = await installModel(res.body, progress);
    if (r === "ok") $("ner-progress").textContent = t("ner.verifying");
    await afterInstall(r);
  } catch {
    $("ner-progress").textContent = t("ner.interrupted");
  } finally {
    await chrome.permissions.remove({ origins }).catch(() => {});
  }
};

$("ner-import").onclick = () => $("ner-file").click();
$<HTMLInputElement>("ner-file").onchange = async (e) => {
  const file = (e.target as HTMLInputElement).files?.[0];
  if (!file) return;
  $("ner-progress").textContent = t("ner.copying");
  await afterInstall(await installModel(file.stream(), progress));
};

$("ner-delete").onclick = async () => {
  if (!confirm(t("ner.confirmDelete"))) return;
  settings = { ...settings, ner: false };
  await saveSettings();
  await deleteModel();
  await ask({ type: "panel:ner-installed" });
  $("ner-progress").textContent = t("ner.deleted");
  await load();
};

$("ner-test").onclick = async () => {
  $("ner-test-out").textContent = t("ner.testLoading");
  const r = await ask<{ ok: boolean; backend: string }>({ type: "panel:ner-load" });
  if (!r.ok) return void ($("ner-test-out").textContent = t("ner.testFail"));
  $("ner-test-out").textContent = t("ner.testOk")(r.backend === "webgpu" ? t("ner.gpu") : t("ner.cpu"));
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
    $("dict-status").textContent = t("dict.badFile");
  }
};

$("reset").onclick = async () => {
  if (!confirm(t("reset.confirm"))) return;
  await ask({ type: "panel:reset" });
  $("reset-status").textContent = t("reset.done");
  await load();
};

void load();
