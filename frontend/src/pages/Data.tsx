import { useCallback, useEffect, useState } from "react";
import { api, waitJob, type Column, type Doc, type JoinSuggestion, type Preview } from "../api";
import { Button, Card, ErrorLine, Mono, Title } from "../components/ui";
import { CATEGORY, STRUCTURED_MIME, TRANSFORMATION } from "../labels";

// Screen 06: structured data (Excel, CSV, JSON). Grid + rule per column + joins.
const OPTIONS = ["keep", "token", "fake", "range", "round", "scale", "shift", "generalize", "delete"];
const SCOPES = [["column", "Cette feuille"], ["document", "Ce fichier"], ["project", "Tout le projet"]] as const;

export function Data({ pid }: { pid: string }) {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [doc, setDoc] = useState<string | null>(null);
  const [cols, setCols] = useState<Column[]>([]);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [joins, setJoins] = useState<JoinSuggestion[]>([]);
  const [selected, setSelected] = useState<Column | null>(null);
  const [view, setView] = useState<"original" | "protected">("protected");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.documents(pid).then((d) => {
      const structured = d.filter((x) => STRUCTURED_MIME.includes(x.mime_type ?? "") && x.status === "ready");
      setDocs(structured);
      setDoc((cur) => cur ?? structured[0]?.id ?? null);
    }).catch((e) => setError(e.message));
  }, [pid]);
  const refresh = useCallback(async () => {
    if (!doc) return;
    const [c, p, j] = await Promise.all([api.columns(pid, doc), api.preview(pid, doc), api.joinSuggestions(pid)]);
    setCols(c); setPreview(p); setJoins(j);
    setSelected((cur) => c.find((x) => x.column_id === cur?.column_id) ?? null);
  }, [pid, doc]);
  useEffect(() => { refresh().catch((e) => setError(e.message)); }, [refresh]);

  async function run(fn: () => Promise<unknown>) {
    setBusy(true); setError(null);
    try { await fn(); await waitJob((await api.process(pid)).job_id); await refresh(); }
    catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }

  if (docs.length === 0) return (<><Title>Données</Title><p className="text-ink-2">Aucun fichier Excel, CSV ou JSON traité dans ce projet.</p></>);
  const sheet = preview?.sheets[0];
  const byHeader = new Map(cols.map((c) => [c.header, c]));
  return (
    <div className="flex gap-8 items-start -mr-16">
      <div className="flex-1 min-w-0">
        <Title>Données</Title>
        <div className="flex gap-3 items-center mb-4 flex-wrap">
          <select value={doc ?? ""} onChange={(e) => setDoc(e.target.value)} className="rounded-md border border-rule-strong px-3 py-2 bg-surface">
            {docs.map((d) => <option key={d.id} value={d.id}>{d.filename}</option>)}
          </select>
          <div className="flex rounded-md border border-rule overflow-hidden text-[14px]">
            {(["original", "protected"] as const).map((v) => (
              <button key={v} onClick={() => setView(v)} className={`px-3 py-1.5 ${view === v ? "bg-surface-3 font-medium" : ""}`}>
                {v === "original" ? "Original" : "Aperçu protégé"}</button>))}
          </div>
        </div>
        {sheet ? (
          <div className="overflow-x-auto rounded-md border border-rule">
            <table className="text-[13px] whitespace-nowrap">
              <thead><tr className="bg-surface-2">
                {sheet.headers.map((h) => { const c = byHeader.get(h); return (
                  <th key={h} onClick={() => c && setSelected(c)} className={`text-left px-3 py-2 cursor-pointer border-r border-rule ${selected?.header === h ? "bg-accent-soft" : ""}`}>
                    <div className="font-medium">{h}</div>
                    <Mono>{c ? `${c.category ?? "—"}, ${TRANSFORMATION[c.transformation] ?? c.transformation}` : ""}</Mono>
                  </th>); })}
              </tr></thead>
              <tbody>{sheet.rows.map((r, i) => (
                <tr key={i} className="border-t border-rule">{r[view].map((v, j) => <td key={j} className="px-3 py-1.5 border-r border-rule">{v}</td>)}</tr>))}
              </tbody>
            </table>
          </div>
        ) : (
          <Card>{cols.map((c) => (
            <button key={c.column_id} onClick={() => setSelected(c)} className="w-full text-left px-4 py-2.5 hover:bg-surface-2 flex gap-4">
              <Mono>{c.header}</Mono><span className="text-ink-3">{c.category ?? "—"}, {TRANSFORMATION[c.transformation]}</span>
            </button>))}</Card>
        )}
        {joins.length > 0 && (
          <section className="mt-8">
            <h2 className="font-semibold mb-2">Jointures entre fichiers</h2>
            <Card>{joins.map((g, i) => (
              <div key={i} className="px-4 py-3 text-[14px] flex items-center gap-4">
                <span className={`size-2 shrink-0 ${g.consistent ? "bg-ok" : "bg-block"}`} />
                <span className="flex-1">{g.members.map((m) => `${m.filename} › ${m.header}`).join(" = ")}
                  <span className="text-ink-3"> ({g.shared_values} valeurs communes{g.consistent ? ", même transformation" : ", transformations différentes : jointure cassée"})</span></span>
                {!g.consistent && <Button disabled={busy} onClick={() => run(() => api.createGroup(pid,
                  g.members.map((m) => ({ document_id: m.document_id, column_id: m.column_id })),
                  g.members.find((m) => m.category)?.category ?? "REF", g.members[0].transformation))}>Aligner</Button>}
              </div>))}</Card>
          </section>
        )}
        <ErrorLine error={error} />
      </div>
      {selected && <RulePanel key={selected.column_id} column={selected} busy={busy}
        onApply={(body) => run(() => api.setColumnRule(pid, doc!, selected.column_id, body))} />}
    </div>
  );
}

function RulePanel({ column, busy, onApply }: { column: Column; busy: boolean;
  onApply: (b: { category: string | null; role: string | null; transformation: string; params: Record<string, unknown>; scope: string }) => void }) {
  const [t, setT] = useState(column.transformation);
  const [category, setCategory] = useState(column.category);
  const [scope, setScope] = useState("column");
  const [param, setParam] = useState("");
  const params = t === "round" && param ? { step: Number(param) } : t === "scale" && param ? { factor: Number(param) }
    : t === "generalize" && param ? { granularity: param } : {};
  return (
    <aside className="w-[340px] shrink-0 border-l border-rule pl-6 sticky top-0 text-[14px] space-y-4">
      <div><div className="text-ink-3">Colonne</div><div className="font-semibold">{column.header}</div>
        <div className="text-ink-3">{column.cells} cellules, {column.distinct} valeurs distinctes</div></div>
      <label className="block">Catégorie
        <select value={category ?? ""} onChange={(e) => setCategory(e.target.value || null)} className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2 bg-surface">
          <option value="">Non sensible / détection dans le texte</option>
          {Object.entries(CATEGORY).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select></label>
      <label className="block">Que faire de cette colonne ?
        <select value={t} onChange={(e) => setT(e.target.value)} className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2 bg-surface">
          {OPTIONS.map((o) => <option key={o} value={o}>{TRANSFORMATION[o]}</option>)}
        </select></label>
      {["round", "scale", "generalize"].includes(t) && (
        <input value={param} onChange={(e) => setParam(e.target.value)} className="w-full rounded-md border border-rule-strong px-3 py-2"
          placeholder={t === "round" ? "Pas d'arrondi (ex. 1000)" : t === "scale" ? "Facteur (vide : secret, propre à la colonne)" : "month ou year"} />)}
      {column.impact && t === column.transformation && <p className="text-ink-3">{column.impact}</p>}
      <div><div className="mb-1">Portée de la règle</div>
        <div className="flex rounded-md bg-surface-2 p-1">{SCOPES.map(([k, label]) => (
          <button key={k} onClick={() => setScope(k)} className={`flex-1 rounded px-2 py-1.5 ${scope === k ? "bg-surface shadow-sm" : ""}`}>{label}</button>))}</div></div>
      <div className="text-ink-3">{column.samples.slice(0, 3).map((s, i) => <div key={i}><Mono>{s.original}</Mono> → <Mono>{s.protected}</Mono></div>)}</div>
      <Button variant="primary" disabled={busy} onClick={() => onApply({ category, role: category ? null : column.role, transformation: t, params, scope })}>
        {busy ? "Application…" : "Appliquer la règle"}</Button>
    </aside>
  );
}
