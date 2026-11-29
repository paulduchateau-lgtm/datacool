import { useCallback, useEffect, useState } from "react";
import { api, type Export } from "../api";
import { Button, Card, Disclaimer, ErrorLine, Mono, Title } from "../components/ui";
import { exportFolder, folderName, runDirectExport, setFolderName } from "../exporting";
import { label, useI18n } from "../i18n";

async function download(pid: string, id: string) {
  const url = URL.createObjectURL(await api.download(pid, id));
  const a = Object.assign(document.createElement("a"), { href: url, download: `datacool-export-${id.slice(0, 8)}.zip` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// L5 (result of the latest export) and L4 (modify the export, optional).
export function ExportPage({ pid }: { pid: string }) {
  const { t, errorText, formatDateTime } = useI18n();
  const [last, setLast] = useState<Export | null>(null);
  const [format, setFormat] = useState("md");
  const [folder, setFolder] = useState(folderName(pid));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const refresh = useCallback(() => api.exports(pid).then((e) => setLast(e[0] ?? null)), [pid]);
  useEffect(() => { refresh().catch((e) => setError(errorText(e))); }, [refresh]);

  async function run() {
    setBusy(true);
    setError(null);
    try {
      setFolderName(pid, folder.trim() || "Projet");
      await runDirectExport(pid, format);
      await refresh();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  }

  const held = last ? last.report.documents.filter((d) => !d.included).length : 0;
  const warnings = last ? last.report.documents.flatMap((d) => d.checks.filter((c) => c.severity === "warning")) : [];
  return (
    <>
      <Title>{t.exportPage.title}</Title>
      {last && (
        <section className="mb-10">
          <p className="text-[20px] font-semibold mb-2">
            <span className="text-ok">{t.exportPage.exported(last.file_count)}</span>
            {held > 0 && <>, <span className="text-block">{t.exportPage.held(held)}</span></>}
          </p>
          <p className="text-[14px] text-ink-2 mb-4">
            {t.exportPage.meta(formatDateTime(last.created_at), last.format === "md" ? t.exportPage.formatMdInline : t.exportPage.formatTxtInline, last.mapping_version)}{" "}
            {t.exportPage.mappingsStay}
          </p>
          <div className="flex gap-3 items-center">
            <Button onClick={() => download(pid, last.id).catch((e) => setError(errorText(e)))}>{t.exportPage.download}</Button>
            <span className="text-[14px] text-ink-2">{t.exportPage.orIn}<Mono>{exportFolder(pid)}</Mono>{t.exportPage.macMode}</span>
          </div>
          {warnings.length > 0 && (
            <div className="mt-6"><Card>
              {warnings.map((w, n) => <div key={n} className="px-4 py-2.5 text-[14px]"><span className="text-review">{t.exportPage.warning}</span>{t.exportPage.warningRest(w.count ?? 1, label(t.check, w.code))}</div>)}
            </Card></div>
          )}
        </section>
      )}
      <section className="max-w-[520px] space-y-4">
        <h2 className="font-semibold">{last ? t.exportPage.modify : t.exportPage.first}</h2>
        <label className="block text-[14px] text-ink-2">{t.exportPage.format}
          <select value={format} onChange={(e) => setFormat(e.target.value)} className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2.5 bg-surface">
            <option value="md">{t.exportPage.formatMd}</option><option value="txt">{t.exportPage.formatTxt}</option>
          </select>
        </label>
        <label className="block text-[14px] text-ink-2">{t.exportPage.folder}
          <input value={folder} onChange={(e) => setFolder(e.target.value)} pattern="[\w\- .]+" maxLength={100}
            className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2.5 font-mono" />
        </label>
        <p className="text-[13px] text-ink-3">{t.exportPage.onlyReady}</p>
        <Button variant="primary" disabled={busy} onClick={run}>{busy ? t.exportPage.exporting : t.exportPage.exportReady}</Button>
        <ErrorLine error={error} />
      </section>
      <Disclaimer />
    </>
  );
}
