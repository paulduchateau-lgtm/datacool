import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { de } from "./de";
import { en } from "./en";
import { es } from "./es";
import { fr, type Messages } from "./fr";
import { it } from "./it";
import { pt } from "./pt";

// Interface languages. French is the source and the default.
export const LANGS = ["fr", "en", "es", "de", "it", "pt"] as const;
export type Lang = (typeof LANGS)[number];
export type { Messages };

export const DICTIONARIES: Record<Lang, Messages> = { fr, en, es, de, it, pt };

const STORAGE_KEY = "datacool-lang";

const isLang = (v: unknown): v is Lang => typeof v === "string" && (LANGS as readonly string[]).includes(v);

// Saved choice, otherwise the browser's languages (first two letters), otherwise French.
export function detectLang(): Lang {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (isLang(saved)) return saved;
  } catch { /* storage unavailable */ }
  try {
    const wanted = navigator.languages?.length ? navigator.languages : [navigator.language];
    for (const tag of wanted) {
      const code = tag?.slice(0, 2).toLowerCase();
      if (isLang(code)) return code;
    }
  } catch { /* no navigator */ }
  return "fr";
}

// Current language for code outside React (api.ts prompt and fallback message).
let active: Lang = "fr";
export const messages = (): Messages => DICTIONARIES[active];

// Looks a code up in a code → wording map; unknown codes are shown as is.
export function label(map: Record<string, string>, code: string | null | undefined): string {
  return code ? (map[code] ?? code) : "";
}

// User-facing text for a caught error. In French the API's own message is kept
// (unchanged behaviour); other languages translate the stable error code.
export function errorText(e: unknown, lang: Lang): string {
  const t = DICTIONARIES[lang];
  const code = typeof e === "object" && e !== null && "code" in e ? String((e as { code: unknown }).code) : null;
  const message = e instanceof Error ? e.message : String(e);
  if (code === null || lang === "fr") return message;
  return (t.error as Record<string, string>)[code] ?? t.api.genericError(code);
}

type Ctx = {
  lang: Lang;
  t: Messages;
  setLang: (l: Lang) => void;
  formatDateTime: (iso: string) => string;
  errorText: (e: unknown) => string;
};

const I18nContext = createContext<Ctx | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(detectLang);
  active = lang;
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  const setLang = useCallback((l: Lang) => {
    setLangState(l);
    try { localStorage.setItem(STORAGE_KEY, l); } catch { /* storage unavailable: choice lasts for this page */ }
  }, []);
  const value = useMemo<Ctx>(() => {
    const t = DICTIONARIES[lang];
    return {
      lang,
      t,
      setLang,
      formatDateTime: (iso: string) => new Date(iso).toLocaleString(t.meta.locale),
      errorText: (e: unknown) => errorText(e, lang),
    };
  }, [lang, setLang]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): Ctx {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n outside I18nProvider");
  return ctx;
}
