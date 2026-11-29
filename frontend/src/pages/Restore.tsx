import { useEffect, useState } from "react";
import { api, type Export, type RestoreIssue } from "../api";
import { Button, Card, ErrorLine, Mono, Title } from "../components/ui";
import { label, useI18n } from "../i18n";

// Screen 10: paste the AI answer, get the real values back. Nothing is stored.
export function Restore({ pid }: { pid: string }) {
  const { t, errorText, formatDateTime } = useI18n();
  const [exports, setExports] = useState<Export[]>([]);
  const [exportId, setExportId] = useState("");
  const [text, setText] = useState("");
  const [result, setResult] = useState<{ text: string; replaced: number; issues: RestoreIssue[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.exports(pid).then((e) => { setExports(e); setExportId(e[0]?.id ?? ""); }).catch((e) => setError(errorText(e)));
  }, [pid]);

  async function run(acceptAltered = false) {
    setError(null);
    try { setResult(await api.restore(pid, exportId, text, acceptAltered)); } catch (e) { setError(errorText(e)); }
  }

  if (exports.length === 0) return (<><Title>{t.restore.title}</Title><p className="text-ink-2">{t.restore.needExport}</p></>);
  const altered = result?.issues.filter((i) => i.code === "altered_token").length ?? 0;
  return (
    <>
      <Title>{t.restore.title}</Title>
      <p className="text-ink-2 mb-6">{t.restore.intro}</p>
      <label className="block text-[14px] text-ink-2 mb-3">{t.restore.reference}
        <select value={exportId} onChange={(e) => setExportId(e.target.value)} className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2.5 bg-surface">
          {exports.map((e) => <option key={e.id} value={e.id}>{t.restore.option(formatDateTime(e.created_at), e.file_count, e.mapping_version)}</option>)}
        </select>
      </label>
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={8} placeholder={t.restore.placeholder}
        className="w-full rounded-md border border-rule-strong px-3 py-2.5 font-mono text-[14px]" />
      <Button variant="primary" className="mt-3" disabled={!text.trim()} onClick={() => run()}>{t.restore.restore}</Button>
      <ErrorLine error={error} />
      {result && (
        <section className="mt-8">
          <p className="font-semibold mb-3">{t.restore.summary(result.replaced, result.issues.length)}</p>
          <pre className="whitespace-pre-wrap rounded-md border border-rule bg-surface-2 p-4 font-doc text-[17px] leading-[30px]">{result.text}</pre>
          <div className="flex gap-3 mt-3">
            <Button onClick={() => navigator.clipboard.writeText(result.text)}>{t.restore.copy}</Button>
            {altered > 0 && <Button onClick={() => run(true)}>{t.restore.restoreAltered(altered)}</Button>}
          </div>
          {result.issues.length > 0 && (
            <div className="mt-6"><Card>
              {result.issues.map((i, n) => (
                <div key={n} className="px-4 py-2.5 text-[14px] flex gap-3">
                  {i.token && <Mono>{i.token}</Mono>}<span>{label(t.restoreIssue, i.code)}</span>
                </div>
              ))}
            </Card></div>
          )}
        </section>
      )}
    </>
  );
}
