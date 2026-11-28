import { useEffect, useState } from "react";
import { api, type Export, type RestoreIssue } from "../api";
import { Button, Card, ErrorLine, Mono, Title } from "../components/ui";
import { RESTORE_ISSUE } from "../labels";

// Screen 10: paste the AI answer, get the real values back. Nothing is stored.
export function Restore({ pid }: { pid: string }) {
  const [exports, setExports] = useState<Export[]>([]);
  const [exportId, setExportId] = useState("");
  const [text, setText] = useState("");
  const [result, setResult] = useState<{ text: string; replaced: number; issues: RestoreIssue[] } | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.exports(pid).then((e) => { setExports(e); setExportId(e[0]?.id ?? ""); }).catch((e) => setError(e.message));
  }, [pid]);

  async function run(acceptAltered = false) {
    setError(null);
    try { setResult(await api.restore(pid, exportId, text, acceptAltered)); } catch (e) { setError((e as Error).message); }
  }

  if (exports.length === 0) return (<><Title>Restauration</Title><p className="text-ink-2">Exportez d'abord des fichiers : la restauration s'appuie sur la version du référentiel utilisée par un export.</p></>);
  const altered = result?.issues.filter((i) => i.code === "altered_token").length ?? 0;
  return (
    <>
      <Title>Restauration</Title>
      <p className="text-ink-2 mb-6">Collez la réponse de l'IA. Les jetons reconnus sont remplacés par les vraies valeurs, ici, sans rien enregistrer. Rien n'est deviné.</p>
      <label className="block text-[14px] text-ink-2 mb-3">Export de référence
        <select value={exportId} onChange={(e) => setExportId(e.target.value)} className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2.5 bg-surface">
          {exports.map((e) => <option key={e.id} value={e.id}>{new Date(e.created_at).toLocaleString("fr-FR")}, {e.file_count} fichiers, version {e.mapping_version}</option>)}
        </select>
      </label>
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={8} placeholder="Réponse de l'IA contenant des jetons comme [[PER_7F2A91]]"
        className="w-full rounded-md border border-rule-strong px-3 py-2.5 font-mono text-[14px]" />
      <Button variant="primary" className="mt-3" disabled={!text.trim()} onClick={() => run()}>Restaurer</Button>
      <ErrorLine error={error} />
      {result && (
        <section className="mt-8">
          <p className="font-semibold mb-3">{result.replaced} valeur{result.replaced > 1 ? "s" : ""} restaurée{result.replaced > 1 ? "s" : ""}{result.issues.length ? `, ${result.issues.length} point${result.issues.length > 1 ? "s" : ""} à vérifier` : ""}</p>
          <pre className="whitespace-pre-wrap rounded-md border border-rule bg-surface-2 p-4 font-doc text-[17px] leading-[30px]">{result.text}</pre>
          <div className="flex gap-3 mt-3">
            <Button onClick={() => navigator.clipboard.writeText(result.text)}>Copier</Button>
            {altered > 0 && <Button onClick={() => run(true)}>{altered > 1 ? `Restaurer aussi les ${altered} jetons modifiés` : "Restaurer aussi le jeton modifié"}</Button>}
          </div>
          {result.issues.length > 0 && (
            <div className="mt-6"><Card>
              {result.issues.map((i, n) => (
                <div key={n} className="px-4 py-2.5 text-[14px] flex gap-3">
                  {i.token && <Mono>{i.token}</Mono>}<span>{RESTORE_ISSUE[i.code] ?? i.code}</span>
                </div>
              ))}
            </Card></div>
          )}
        </section>
      )}
    </>
  );
}
