import { useEffect, useState } from "react";
import { useI18n } from "../i18n";

// "Annuler" after the fact: routine, reversible actions are never confirmed
// beforehand (UX rule); the user can undo them for a few seconds.
export type Undo = { label: string; run: () => Promise<void> } | null;

export function UndoBar({ undo, onDone }: { undo: Undo; onDone: () => void }) {
  const { t } = useI18n();
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!undo) return;
    const t = setTimeout(onDone, 10_000);
    return () => clearTimeout(t);
  }, [undo, onDone]);
  if (!undo) return null;
  return (
    <div role="status" className="fixed bottom-6 left-1/2 -translate-x-1/2 flex items-center gap-4 rounded-md bg-ink text-surface px-4 py-3 text-[14px] shadow-lg">
      <span>{undo.label}</span>
      <button className="font-semibold underline" disabled={busy}
        onClick={async () => { setBusy(true); try { await undo.run(); } finally { setBusy(false); onDone(); } }}>
        {t.ui.undo}
      </button>
    </div>
  );
}
