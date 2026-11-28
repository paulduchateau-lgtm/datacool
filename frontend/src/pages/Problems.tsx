import { useCallback, useEffect, useState } from "react";
import { api, waitJob, type Doc, type Entity, type Issue } from "../api";
import { go } from "../App";
import { Button, Card, ErrorLine, Mono, Title } from "../components/ui";
import { UndoBar, type Undo } from "../components/UndoBar";
import { ACTION, ISSUE } from "../labels";

// L3: only problems with concrete consequences, each with a collective resolution.
export function Problems({ pid }: { pid: string }) {
  const [issues, setIssues] = useState<Issue[]>([]);
  const [docs, setDocs] = useState<Doc[]>([]);
  const [uncertain, setUncertain] = useState<Entity[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [undo, setUndo] = useState<Undo>(null);
  const clearUndo = useCallback(() => setUndo(null), []);

  const refresh = useCallback(async () => {
    const [i, d, e] = await Promise.all([api.issues(pid), api.documents(pid), api.entities(pid)]);
    setIssues(i.filter((x) => x.severity === "blocking"));
    setDocs(d);
    setUncertain(e.filter((x) => !x.merged_into_id && x.suggestions.length > 0));
  }, [pid]);
  useEffect(() => { refresh().catch((e) => setError(e.message)); }, [refresh]);

  async function act(fn: () => Promise<void>, undoWith?: Undo) {
    setError(null);
    try {
      await fn();
      await refresh();
      if (undoWith) setUndo({ ...undoWith, run: async () => { await undoWith.run(); await refresh(); } });
    } catch (e) { setError((e as Error).message); }
  }
  const name = (id: string) => docs.find((d) => d.id === id)?.filename ?? "";

  return (
    <>
      <button className="text-[14px] text-ink-3 mb-4" onClick={() => go(pid)}>← Lot en cours</button>
      <Title>{issues.length} problème{issues.length > 1 ? "s" : ""} sur {new Set(issues.map((i) => i.document_id)).size} fichier{issues.length > 1 ? "s" : ""}</Title>
      <p className="text-ink-2 mb-6">Ces fichiers attendent votre décision. Les autres sont déjà exportables.</p>
      {issues.length > 0 && <Card>
        {issues.map((i) => (
          <div key={i.id} className="px-4 py-4">
            <div className="flex items-start gap-4">
              <span className="size-2 bg-block mt-2 shrink-0" />
              <div className="flex-1">
                <div className="font-medium">{ISSUE[i.code] ?? i.code}</div>
                <div className="text-[14px] text-ink-2">{name(i.document_id)}{i.details.page ? `, page ${i.details.page}` : ""}</div>
              </div>
              <div className="flex gap-2 shrink-0">
                {i.actions.map((a) => <Button key={a} onClick={() => act(async () => {
                  await api.resolve(pid, i.id, a);
                  if (a === "reprocess") await waitJob((await api.process(pid)).job_id);
                }, a === "reprocess" ? null : { label: `${ACTION[a] ?? a} : fait.`, run: () => api.reopenIssue(pid, i.id) })}>
                  {ACTION[a] ?? a}</Button>)}
              </div>
            </div>
          </div>
        ))}
      </Card>}

      {uncertain.length > 0 && (
        <section className="mt-10">
          <h2 className="font-semibold mb-1">Identités incertaines</h2>
          <p className="text-[14px] text-ink-2 mb-4">Choix par défaut : un jeton distinct, le fichier reste exportable. Rattacher à une personne connue est facultatif.</p>
          <Card>
            {uncertain.map((e) => (
              <div key={e.id} className="px-4 py-3.5">
                <div className="mb-2">« {e.value} » <span className="text-ink-3 text-[14px]">({e.occurrences} mention{e.occurrences > 1 ? "s" : ""}, <Mono>{e.pseudonym}</Mono>)</span></div>
                <div className="flex flex-wrap gap-2 text-[14px]">
                  <span className="rounded-md border border-accent bg-accent-soft px-3 py-1.5">Jeton distinct (par défaut)</span>
                  {e.suggestions.map((s) => (
                    <button key={s.id} className="rounded-md border border-rule-strong px-3 py-1.5 hover:bg-surface-2"
                      onClick={() => act(() => api.merge(pid, e.id, s.candidate_id),
                        { label: `« ${e.value} » rattaché à ${s.candidate_value}.`, run: () => api.unmerge(pid, e.id) })}>
                      Rattacher à {s.candidate_value}</button>
                  ))}
                  <button className="px-2 text-ink-3 hover:text-ink" onClick={() => act(
                    async () => { for (const s of e.suggestions) await api.rejectSuggestion(pid, s.id); },
                    { label: "Suggestion retirée.", run: async () => { for (const s of e.suggestions) await api.reopenSuggestion(pid, s.id); } })}>
                    Ne plus proposer
                  </button>
                </div>
              </div>
            ))}
          </Card>
        </section>
      )}
      {issues.length === 0 && uncertain.length === 0 && <p className="text-ok">Aucun problème en attente.</p>}
      <ErrorLine error={error} />
      <UndoBar undo={undo} onDone={clearUndo} />
    </>
  );
}
