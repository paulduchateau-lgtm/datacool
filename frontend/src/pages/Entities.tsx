import { useCallback, useEffect, useState } from "react";
import { api, type Entity } from "../api";
import { ErrorLine, Mono, Title } from "../components/ui";
import { UndoBar, type Undo } from "../components/UndoBar";
import { CATEGORY } from "../labels";

// Registry: one pseudonym per entity across the project's files.
export function Entities({ pid }: { pid: string }) {
  const [entities, setEntities] = useState<Entity[]>([]);
  const [category, setCategory] = useState<string>("PER");
  const [error, setError] = useState<string | null>(null);
  const [undo, setUndo] = useState<Undo>(null);
  const clearUndo = useCallback(() => setUndo(null), []);
  const refresh = useCallback(() => api.entities(pid).then(setEntities).catch((e) => setError(e.message)), [pid]);
  useEffect(() => { refresh(); }, [refresh]);

  const categories = [...new Set(entities.map((e) => e.category))];
  const shown = entities.filter((e) => e.category === category && !e.merged_into_id);
  async function toggleKeep(e: Entity) {
    const kept = e.status !== "keep";
    try {
      await api.keep(pid, e.id, kept);
      refresh();
      setUndo({ label: kept ? `« ${e.value} » restera en clair.` : `« ${e.value} » est de nouveau protégé.`,
                run: async () => { await api.keep(pid, e.id, !kept); refresh(); } });
    } catch (err) { setError((err as Error).message); }
  }
  return (
    <>
      <Title>Entités</Title>
      <p className="text-ink-2 mb-6">Une même entité garde le même jeton dans tous les fichiers du projet. Les rapprochements incertains ne sont jamais faits sans vous.</p>
      <div className="flex gap-2 mb-4 flex-wrap">
        {categories.map((c) => (
          <button key={c} onClick={() => setCategory(c)}
            className={`rounded-full px-3 py-1 text-[14px] border ${c === category ? "border-ink bg-ink text-surface" : "border-rule-strong"}`}>
            {CATEGORY[c] ?? c} {entities.filter((e) => e.category === c && !e.merged_into_id).length}
          </button>
        ))}
      </div>
      <table className="w-full text-[14px]">
        <thead className="text-left text-ink-3">
          <tr className="border-b border-rule"><th className="py-2 font-normal">Valeur</th><th className="font-normal">Jeton</th><th className="font-normal">Fichiers</th><th /></tr>
        </thead>
        <tbody>
          {shown.map((e) => (
            <tr key={e.id} className="border-b border-rule">
              <td className="py-2.5">{e.value}{e.partial && <span className="ml-2 text-review text-[13px]">forme partielle</span>}</td>
              <td><Mono>{e.status === "keep" ? "en clair" : e.used_pseudonym}</Mono></td>
              <td>{e.documents}</td>
              <td className="text-right">
                <button className="text-accent font-medium" onClick={() => toggleKeep(e)}>
                  {e.status === "keep" ? "Protéger à nouveau" : "Peut rester en clair"}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {entities.length === 0 && <p className="text-ink-3">Aucune entité pour l'instant.</p>}
      <ErrorLine error={error} />
      <UndoBar undo={undo} onDone={clearUndo} />
    </>
  );
}
