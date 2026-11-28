import { useEffect, useState } from "react";
import { api } from "../api";

// Compact status "Local ▾": details only on click (local processing, vault, integrations).
export function StatusPill() {
  const [open, setOpen] = useState(false);
  const [health, setHealth] = useState<{ mode: string; version: string } | null>(null);
  const [chain, setChain] = useState<{ intact: boolean; events: number } | null>(null);
  useEffect(() => {
    fetch("/api/health").then((r) => r.json()).then(setHealth).catch(() => setHealth(null));
  }, []);
  useEffect(() => {
    if (open) api.auditChain().then(setChain).catch(() => setChain(null));
  }, [open]);
  const local = health?.mode === "mac";
  return (
    <div className="relative">
      <button onClick={() => setOpen(!open)} className="flex items-center gap-1.5 rounded-full border border-rule bg-surface-2 px-2.5 py-1 text-[13px]">
        <span className={`size-1.5 rounded-full ${health ? "bg-ok" : "bg-block"}`} />
        {health ? (local ? "Local" : "Serveur") : "Hors ligne"} <span className="text-ink-3">▾</span>
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-[300px] rounded-md border border-rule bg-surface p-4 text-[13px] shadow-sm z-10 space-y-3">
          <Row title="Traitement">{local ? "Sur cet ordinateur, sans appel réseau sortant" : "Sur votre serveur, sans appel réseau sortant"}</Row>
          <Row title="Coffre">{chain ? (chain.intact ? `Journal intact (${chain.events} évènements)` : "Journal altéré : vérifier") : "…"}</Row>
          <Row title="Accès externes">Aucun (intégrations non installées)</Row>
          <p className="text-ink-3">Version {health?.version}. La pseudonymisation n'est pas une anonymisation.</p>
        </div>
      )}
    </div>
  );
}

function Row({ title, children }: { title: string; children: string }) {
  return (
    <div>
      <div className="text-ink-3">{title}</div>
      <div>{children}</div>
    </div>
  );
}
