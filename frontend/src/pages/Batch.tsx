import { useCallback, useEffect, useState } from "react";
import { api, waitJob, type Doc, type Issue, type Summary } from "../api";
import { go } from "../App";
import { DropZone } from "../components/DropZone";
import { Button, Card, Disclaimer, ErrorLine, Mono, Title } from "../components/ui";
import { exportFolder, runDirectExport } from "../exporting";
import { CATEGORY, DOC_STATUS, ISSUE, NER_REASON, NOTE } from "../labels";

// L1 (import) and L2 (batch summary).
export function Batch({ pid }: { pid: string }) {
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
  useEffect(() => { refresh().catch((e) => setError(e.message)); }, [refresh]);

  async function addFiles(files: File[]) {
    setError(null);
    try {
      for (const [n, f] of files.entries()) {
        setBusy(`Import ${n + 1} sur ${files.length}`);
        await api.upload(pid, f);
      }
      setBusy("Traitement automatique");
      const job = await waitJob((await api.process(pid)).job_id, (j) => setBusy(`Traitement automatique ${Math.round(j.progress * 100)} %`));
      if (job.status !== "succeeded") setError(`Traitement interrompu (${job.error_code ?? job.status}).`);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
      refresh();
    }
  }

  async function exportNow() {
    setBusy("Export");
    try {
      await runDirectExport(pid);
      go(pid, "export");
    } catch (e) {
      setError((e as Error).message);
      setBusy(null);
    }
  }

  if (!summary) return <ErrorLine error={error} />;
  const d = summary.documents;
  if (d.total === 0) {
    return (
      <>
        <Title>Importer des fichiers</Title>
        <p className="text-ink-2 mb-6">Datacool applique la politique du projet et ses contrôles automatiquement. Vous n'intervenez que sur les problèmes.</p>
        <DropZone onFiles={addFiles} busy={busy} />
        <ErrorLine error={error} />
        <Disclaimer />
      </>
    );
  }
  const notes = Object.entries(summary.notes).map(([code, n]) => NOTE[code]?.(n.documents)).filter(Boolean) as string[];
  return (
    <>
      <Title>Lot en cours</Title>
      {summary.detection.degraded && (
        <div className="mb-6 rounded-md border-l-2 border-block bg-block-soft px-4 py-3 text-[14px]">
          <strong>Mode dégradé.</strong> La reconnaissance des noms ({summary.detection.ner_model}) est indisponible :{" "}
          {NER_REASON[summary.detection.ner_reason ?? ""] ?? summary.detection.ner_reason}. Les fichiers traités ainsi ne sont pas exportés.
        </div>
      )}
      <p className="text-[20px] font-semibold mb-6">
        <span className="text-ok">{d.ready} fichier{d.ready > 1 ? "s" : ""} prêt{d.ready > 1 ? "s" : ""}</span>
        {summary.problems.count > 0 && (
          <>, <span className="text-block">{summary.problems.count} problème{summary.problems.count > 1 ? "s" : ""} sur {summary.problems.documents} fichier{summary.problems.documents > 1 ? "s" : ""}</span></>
        )}
      </p>
      <div className="flex gap-3 mb-3">
        <Button variant="primary" disabled={!d.ready || !!busy} onClick={exportNow}>Exporter les {d.ready} fichiers</Button>
        {summary.problems.count > 0 && <Button onClick={() => go(pid, "problemes")}>Voir les {summary.problems.count} problèmes</Button>}
      </div>
      <p className="text-[14px] text-ink-2 mb-2">
        Vers <Mono>{exportFolder(pid)}</Mono> (dernier dossier utilisé) <Button variant="link" onClick={() => go(pid, "export")}>Modifier…</Button>
      </p>
      {d.in_progress > 0 && <p className="text-[14px] text-ink-2">◔ {d.in_progress} fichier{d.in_progress > 1 ? "s" : ""} encore en traitement, hors de ce bilan</p>}
      {busy && <p className="text-[14px] text-accent mt-2">{busy}…</p>}
      <ErrorLine error={error} />

      {issues.length > 0 && (
        <div className="mt-8"><Card>
          {issues.slice(0, 3).map((i) => (
            <div key={i.id} className="flex items-center gap-4 px-4 py-3.5">
              <span className="size-2 bg-block shrink-0" />
              <span className="flex-1">{ISSUE[i.code] ?? i.code} : {docs.find((x) => x.id === i.document_id)?.filename}</span>
              <Button variant="link" onClick={() => go(pid, "problemes")}>Résoudre</Button>
            </div>
          ))}
        </Card></div>
      )}

      <ul className="mt-8 divide-y divide-rule border-b border-rule text-[14px] text-ink-2">
        {summary.identities.ambiguous > 0 && (
          <li className="py-2.5">• {summary.identities.ambiguous} identité{summary.identities.ambiguous > 1 ? "s" : ""} ambiguë{summary.identities.ambiguous > 1 ? "s" : ""}, jeton distinct, exportable{summary.identities.ambiguous > 1 ? "s" : ""} <Button variant="link" onClick={() => go(pid, "entites")}>Rattacher…</Button></li>
        )}
        {summary.kept_in_clear.length > 0 && (
          <li className="py-2.5">• Politique appliquée : {summary.kept_in_clear.map((c) => CATEGORY[c]?.toLowerCase()).join(" et ")} en clair</li>
        )}
        {notes.map((n) => <li key={n} className="py-2.5">• {n}</li>)}
        <li className="py-2.5">
          <button onClick={() => setShowFiles(!showFiles)}>• {d.total} fichiers et statuts {showFiles ? "▴" : "▾"}</button>
          {showFiles && (
            <ul className="mt-2 ml-3 space-y-1">
              {docs.map((x) => <li key={x.id}>{x.filename} <span className="text-ink-3">{DOC_STATUS[x.status] ?? x.status}</span></li>)}
            </ul>
          )}
        </li>
      </ul>
      <div className="mt-8"><DropZone onFiles={addFiles} busy={busy} compact /></div>
      <Disclaimer />
    </>
  );
}
