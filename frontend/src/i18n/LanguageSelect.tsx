import { DICTIONARIES, LANGS, useI18n, type Lang } from ".";

// Compact language choice for the header, styled like the status pill.
export function LanguageSelect() {
  const { lang, setLang, t } = useI18n();
  return (
    <select
      value={lang}
      onChange={(e) => setLang(e.target.value as Lang)}
      aria-label={t.shell.language}
      title={t.shell.language}
      className="rounded-full border border-rule bg-surface-2 px-2.5 py-1 text-[13px] cursor-pointer"
    >
      {LANGS.map((l) => (
        <option key={l} value={l} lang={l} title={DICTIONARIES[l].meta.name}>{l.toUpperCase()}</option>
      ))}
    </select>
  );
}
