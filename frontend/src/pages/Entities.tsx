import { useCallback, useEffect, useState } from "react";
import { api, type Entity } from "../api";
import { ErrorLine, Mono, Title } from "../components/ui";
import { UndoBar, type Undo } from "../components/UndoBar";
import { label, useI18n } from "../i18n";

// Registry: one pseudonym per entity across the project's files.
export function Entities({ pid }: { pid: string }) {
  const { t, errorText } = useI18n();
  const [entities, setEntities] = useState<Entity[]>([]);
  const [category, setCategory] = useState<string>("PER");
  const [error, setError] = useState<string | null>(null);
  const [undo, setUndo] = useState<Undo>(null);
  const clearUndo = useCallback(() => setUndo(null), []);
  const refresh = useCallback(() => api.entities(pid).then(setEntities).catch((e) => setError(errorText(e))), [pid, errorText]);
  useEffect(() => { refresh(); }, [refresh]);

  const categories = [...new Set(entities.map((e) => e.category))];
  const shown = entities.filter((e) => e.category === category && !e.merged_into_id);
  async function toggleKeep(e: Entity) {
    const kept = e.status !== "keep";
    try {
      await api.keep(pid, e.id, kept);
      refresh();
      setUndo({ label: kept ? t.entities.keptClear(e.value) : t.entities.protectedAgain(e.value),
                run: async () => { await api.keep(pid, e.id, !kept); refresh(); } });
    } catch (err) { setError(errorText(err)); }
  }
  return (
    <>
      <Title>{t.entities.title}</Title>
      <p className="text-ink-2 mb-6">{t.entities.intro}</p>
      <div className="flex gap-2 mb-4 flex-wrap">
        {categories.map((c) => (
          <button key={c} onClick={() => setCategory(c)}
            className={`rounded-full px-3 py-1 text-[14px] border ${c === category ? "border-ink bg-ink text-surface" : "border-rule-strong"}`}>
            {label(t.category, c)} {entities.filter((e) => e.category === c && !e.merged_into_id).length}
          </button>
        ))}
      </div>
      <table className="w-full text-[14px]">
        <thead className="text-left text-ink-3">
          <tr className="border-b border-rule"><th className="py-2 font-normal">{t.entities.value}</th><th className="font-normal">{t.entities.token}</th><th className="font-normal">{t.entities.files}</th><th /></tr>
        </thead>
        <tbody>
          {shown.map((e) => (
            <tr key={e.id} className="border-b border-rule">
              <td className="py-2.5">{e.value}{e.partial && <span className="ml-2 text-review text-[13px]">{t.entities.partial}</span>}</td>
              <td><Mono>{e.status === "keep" ? t.entities.inClear : e.used_pseudonym}</Mono></td>
              <td>{e.documents}</td>
              <td className="text-right">
                <button className="text-accent font-medium" onClick={() => toggleKeep(e)}>
                  {e.status === "keep" ? t.entities.protectAgain : t.entities.mayStayClear}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {entities.length === 0 && <p className="text-ink-3">{t.entities.empty}</p>}
      <ErrorLine error={error} />
      <UndoBar undo={undo} onDone={clearUndo} />
    </>
  );
}
