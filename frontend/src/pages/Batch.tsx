import { useCallback, useEffect, useState } from "react";
import { api, waitJob, type Doc, type Issue, type Summary } from "../api";
import { go } from "../App";
import { DropZone } from "../components/DropZone";
import { Button, Card, Disclaimer, ErrorLine, Mono, Title } from "../components/ui";
import { exportFolder, runDirectExport } from "../exporting";
import { label, useI18n } from "../i18n";

// L1 (import) and L2 (batch summary).
export function Batch({ pid }: { pid: string }) {
  const { t, errorText } = useI18n();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [issues, setIssues] = useState<Issue[]>([]);
  const [docs, setDocs] = useState<Doc[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showFiles, setShowFiles] = useState(false);

  const refresh = useCallback(async () => {
    const [s, i, d] = await Promise.all([api.summary(pid), api.issues(pid), api.documents(pid)]);
    setSummary(s);
    setIssues(i.filter((x) => x.severity === "blocking"));
    setDocs(d);
  }, [pid]);
  useEffect(() => { refresh().catch((e) => setError(errorText(e))); }, [refresh]);

  async function addFiles(files: File[]) {
    setError(null);
    try {
      for (const [n, f] of files.entries()) {
        setBusy(t.batch.importing(n + 1, files.length));
        await api.upload(pid, f);
      }
      setBusy(t.batch.autoProcessing);
      const job = await waitJob((await api.process(pid)).job_id, (j) => setBusy(t.batch.autoProcessingProgress(j.progress)));
      if (job.status !== "succeeded") setError(t.batch.interrupted(job.error_code ?? job.status));
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
      refresh();
    }
  }

  async function exportNow() {
    setBusy(t.batch.exportBusy);
    try {
      await runDirectExport(pid);
      go(pid, "export");
    } catch (e) {
      setError(errorText(e));
      setBusy(null);
    }
  }

  if (!summary) return <ErrorLine error={error} />;
  const d = summary.documents;
  if (d.total === 0) {
    return (
      <>
        <Title>{t.batch.importTitle}</Title>
        <p className="text-ink-2 mb-6">{t.batch.importIntro}</p>
        <DropZone onFiles={addFiles} busy={busy} />
        <ErrorLine error={error} />
        <Disclaimer />
      </>
    );
  }
  const notes = Object.entries(summary.notes)
    .map(([code, n]) => (t.note as Record<string, (n: number) => string>)[code]?.(n.documents))
    .filter(Boolean) as string[];
  const fileName = (id: string) => docs.find((x) => x.id === id)?.filename ?? "";
  return (
    <>
      <Title>{t.batch.title}</Title>
      {summary.detection.degraded && (
        <div className="mb-6 rounded-md border-l-2 border-block bg-block-soft px-4 py-3 text-[14px]">
          <strong>{t.batch.degradedLead}</strong>
          {t.batch.degraded(summary.detection.ner_model, label(t.nerReason, summary.detection.ner_reason))}
        </div>
      )}
      <p className="text-[20px] font-semibold mb-6">
        <span className="text-ok">{t.batch.ready(d.ready)}</span>
        {summary.problems.count > 0 && (
          <>, <span className="text-block">{t.batch.problems(summary.problems.count, summary.problems.documents)}</span></>
        )}
      </p>
      <div className="flex gap-3 mb-3">
        <Button variant="primary" disabled={!d.ready || !!busy} onClick={exportNow}>{t.batch.exportN(d.ready)}</Button>
        {summary.problems.count > 0 && <Button onClick={() => go(pid, "problemes")}>{t.batch.seeProblems(summary.problems.count)}</Button>}
      </div>
      <p className="text-[14px] text-ink-2 mb-2">
        {t.batch.toBefore}<Mono>{exportFolder(pid)}</Mono>{t.batch.toAfter}<Button variant="link" onClick={() => go(pid, "export")}>{t.batch.modify}</Button>
      </p>
      {d.in_progress > 0 && <p className="text-[14px] text-ink-2">{t.batch.inProgress(d.in_progress)}</p>}
      {busy && <p className="text-[14px] text-accent mt-2">{busy}…</p>}
      <ErrorLine error={error} />

      {issues.length > 0 && (
        <div className="mt-8"><Card>
          {issues.slice(0, 3).map((i) => (
            <div key={i.id} className="flex items-center gap-4 px-4 py-3.5">
              <span className="size-2 bg-block shrink-0" />
              <span className="flex-1">{t.common.labelled(label(t.issue, i.code), fileName(i.document_id))}</span>
              <Button variant="link" onClick={() => go(pid, "problemes")}>{t.batch.resolve}</Button>
            </div>
          ))}
        </Card></div>
      )}

      <ul className="mt-8 divide-y divide-rule border-b border-rule text-[14px] text-ink-2">
        {summary.identities.ambiguous > 0 && (
          <li className="py-2.5">{t.batch.ambiguous(summary.identities.ambiguous)}<Button variant="link" onClick={() => go(pid, "entites")}>{t.batch.attach}</Button></li>
        )}
        {summary.kept_in_clear.length > 0 && (
          <li className="py-2.5">{t.batch.policyApplied(summary.kept_in_clear.map((c) => label(t.categoryInline, c)).join(t.common.and))}</li>
        )}
        {notes.map((n) => <li key={n} className="py-2.5">• {n}</li>)}
        <li className="py-2.5">
          <button onClick={() => setShowFiles(!showFiles)}>{t.batch.filesAndStatuses(d.total)}{showFiles ? "▴" : "▾"}</button>
          {showFiles && (
            <ul className="mt-2 ml-3 space-y-1">
              {docs.map((x) => <li key={x.id}>{x.filename} <span className="text-ink-3">{label(t.docStatus, x.status)}</span></li>)}
            </ul>
          )}
        </li>
      </ul>
      <div className="mt-8"><DropZone onFiles={addFiles} busy={busy} compact /></div>
      <Disclaimer />
    </>
  );
}
