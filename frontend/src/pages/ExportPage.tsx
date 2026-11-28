import { useCallback, useEffect, useState } from "react";
import { api, type Export } from "../api";
import { Button, Card, Disclaimer, ErrorLine, Mono, Title } from "../components/ui";
import { exportFolder, folderName, runDirectExport, setFolderName } from "../exporting";

const CHECK: Record<string, string> = {
  residual_possible_name: "nom possible resté en clair, à vérifier",
  residual_possible_identifier: "référence possible restée en clair, à vérifier",
  known_value_in_output: "valeur protégée restée en clair",
  residual_identifier: "identifiant resté en clair",
};

async function download(pid: string, id: string) {
  const url = URL.createObjectURL(await api.download(pid, id));
  const a = Object.assign(document.createElement("a"), { href: url, download: `datacool-export-${id.slice(0, 8)}.zip` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// L5 (result of the latest export) and L4 (modify the export, optional).
export function ExportPage({ pid }: { pid: string }) {
  const [last, setLast] = useState<Export | null>(null);
  const [format, setFormat] = useState("md");
  const [folder, setFolder] = useState(folderName(pid));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const refresh = useCallback(() => api.exports(pid).then((e) => setLast(e[0] ?? null)), [pid]);
  useEffect(() => { refresh().catch((e) => setError(e.message)); }, [refresh]);

  async function run() {
    setBusy(true);
    setError(null);
    try {
      setFolderName(pid, folder.trim() || "Projet");
      await runDirectExport(pid, format);
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const held = last ? last.report.documents.filter((d) => !d.included).length : 0;
  const warnings = last ? last.report.documents.flatMap((d) => d.checks.filter((c) => c.severity === "warning")) : [];
  return (
    <>
      <Title>Export</Title>
      {last && (
        <section className="mb-10">
          <p className="text-[20px] font-semibold mb-2">
            <span className="text-ok">{last.file_count} fichier{last.file_count > 1 ? "s" : ""} exporté{last.file_count > 1 ? "s" : ""}</span>
            {held > 0 && <>, <span className="text-block">{held} retenu{held > 1 ? "s" : ""} par le contrôle</span></>}
          </p>
          <p className="text-[14px] text-ink-2 mb-4">
            {new Date(last.created_at).toLocaleString("fr-FR")}, format {last.format === "md" ? "Markdown" : "texte"}, référentiel version {last.mapping_version}.
            Les correspondances restent dans le coffre et ne sont jamais exportées.
          </p>
          <div className="flex gap-3 items-center">
            <Button onClick={() => download(pid, last.id).catch((e) => setError(e.message))}>Télécharger l'archive</Button>
            <span className="text-[14px] text-ink-2">ou dans <Mono>{exportFolder(pid)}</Mono> (mode Mac)</span>
          </div>
          {warnings.length > 0 && (
            <div className="mt-6"><Card>
              {warnings.map((w, n) => <div key={n} className="px-4 py-2.5 text-[14px]"><span className="text-review">Avertissement</span> : {w.count ?? 1} {CHECK[w.code] ?? w.code}</div>)}
            </Card></div>
          )}
        </section>
      )}
      <section className="max-w-[520px] space-y-4">
        <h2 className="font-semibold">{last ? "Modifier l'export" : "Premier export"}</h2>
        <label className="block text-[14px] text-ink-2">Format
          <select value={format} onChange={(e) => setFormat(e.target.value)} className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2.5 bg-surface">
            <option value="md">Markdown</option><option value="txt">Texte brut</option>
          </select>
        </label>
        <label className="block text-[14px] text-ink-2">Dossier dans ~/Datacool/Exports (mode Mac)
          <input value={folder} onChange={(e) => setFolder(e.target.value)} pattern="[\w\- .]+" maxLength={100}
            className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2.5 font-mono" />
        </label>
        <p className="text-[13px] text-ink-3">Seuls les fichiers prêts sont exportés. Les fichiers en exception attendent votre décision.</p>
        <Button variant="primary" disabled={busy} onClick={run}>{busy ? "Export…" : "Exporter les fichiers prêts"}</Button>
        <ErrorLine error={error} />
      </section>
      <Disclaimer />
    </>
  );
}
