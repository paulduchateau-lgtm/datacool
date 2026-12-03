import { useCallback, useEffect, useRef, useState } from "react";
import { api, waitJob, type Doc } from "../api";
import { go } from "../App";
import { useI18n } from "../i18n";
import { DropZone } from "./DropZone";

// Main screen (decision of Paul, 1 Dec. 2026): originals on the left, the
// protected version of each file on the right, downloaded one by one in the
// file's own format. Review screens stay one click away.

const FORMAT: Record<string, string> = {
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "DOCX",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "XLSX",
  "text/plain": "TXT", "text/markdown": "MD", "text/csv": "CSV", "application/json": "JSON",
  "application/pdf": "PDF", "image/png": "PNG", "image/jpeg": "JPG", "image/tiff": "TIFF",
};
const BUSY = new Set(["imported", "processing", "detected"]);

type Out = { state: "idle" | "working" | "done" | "error"; replaced?: number; message?: string };

export function Workspace({ pid, ensureProject }: { pid: string | null; ensureProject: () => Promise<string> }) {
  const { t, errorText } = useI18n();
  const w = t.workspace;
  const [docs, setDocs] = useState<Doc[]>([]);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [outs, setOuts] = useState<Record<string, Out>>({});
  const project = useRef(pid);
  project.current = pid;

  const refresh = useCallback(async (id = project.current) => {
    if (id) setDocs(await api.documents(id));
  }, []);
  useEffect(() => { refresh().catch((e) => setError(errorText(e))); }, [pid, refresh]);
  const working = docs.some((d) => BUSY.has(d.status));
  useEffect(() => {
    if (!working || busy) return;
    const timer = window.setInterval(() => { refresh().catch(() => undefined); }, 1000);
    return () => window.clearInterval(timer);
  }, [working, busy, refresh]);

  async function add(files: File[]) {
    if (!files.length) return;
    setError(null);
    try {
      const id = project.current ?? (await ensureProject());
      for (const [n, f] of files.entries()) {
        setBusy(t.batch.importing(n + 1, files.length));
        await api.upload(id, f);
        await refresh(id);
      }
      setBusy(t.batch.autoProcessing);
      const job = await waitJob((await api.process(id)).job_id, (j) => {
        setBusy(t.batch.autoProcessingProgress(j.progress));
        refresh(id).catch(() => undefined);
      });
      if (job.status !== "succeeded") setError(t.batch.interrupted(job.error_code ?? job.status));
      await refresh(id);
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(null);
    }
  }

  async function download(doc: Doc) {
    const id = project.current;
    if (!id) return;
    setOuts((o) => ({ ...o, [doc.id]: { state: "working" } }));
    try {
      const exp = await api.protectDocument(id, doc.id);
      const entry = exp.report.documents.find((d) => d.document_id === doc.id);
      if (!exp.file_count) {
        setOuts((o) => ({ ...o, [doc.id]: { state: "error", message: w.heldBack } }));
        await refresh(id);
        return;
      }
      const { blob, name } = await api.exportFile(id, exp.id);
      const url = URL.createObjectURL(blob);
      // "(protégé)" in the name: the file never replaces the original in Downloads.
      const dot = name.lastIndexOf(".");
      const saved = dot > 0 ? w.protectedName(name.slice(0, dot), name.slice(dot + 1)) : name;
      Object.assign(document.createElement("a"), { href: url, download: saved }).click();
      URL.revokeObjectURL(url);
      const strategies = (entry as unknown as { strategies?: Record<string, number> })?.strategies ?? {};
      const replaced = Object.entries(strategies).filter(([k]) => k !== "keep").reduce((n, [, v]) => n + v, 0);
      setOuts((o) => ({ ...o, [doc.id]: { state: "done", replaced } }));
    } catch (e) {
      setOuts((o) => ({ ...o, [doc.id]: { state: "error", message: errorText(e) } }));
    }
  }

  const visible = docs.filter((d) => d.status !== "rejected");
  return (
    <section>
      <div className="grid grid-cols-[minmax(0,1fr)_32px_minmax(0,1fr)] gap-x-3 items-end mb-3 text-[13px] font-medium uppercase tracking-[0.06em] text-ink-3">
        <span>{w.original}</span><span />
        <span>{w.protectedVersion}</span>
      </div>

      {visible.length === 0 ? (
        <div className="grid grid-cols-[minmax(0,1fr)_32px_minmax(0,1fr)] gap-x-3 items-stretch">
          <DropZone onFiles={add} busy={busy} />
          <Arrow />
          <div className="rounded-md border border-rule bg-surface-2 flex items-center justify-center px-6 py-14 text-center text-ink-3 text-[15px]">
            {w.willAppear}
          </div>
        </div>
      ) : (
        <ul className="space-y-3">
          {visible.map((d) => (
            <li key={d.id} className="grid grid-cols-[minmax(0,1fr)_32px_minmax(0,1fr)] gap-x-3 items-stretch">
              <FileCard name={d.filename} format={FORMAT[d.mime_type ?? ""] ?? "?"} sub={label(t.docStatus, d.status)} />
              <Arrow active={d.status === "ready"} />
              <Protected doc={d} out={outs[d.id]} onDownload={() => download(d)} pid={pid} />
            </li>
          ))}
          <li className="grid grid-cols-[minmax(0,1fr)_32px_minmax(0,1fr)] gap-x-3">
            <DropZone onFiles={add} busy={busy} compact />
          </li>
        </ul>
      )}
      {error && <p className="text-block text-[14px] mt-3">{error}</p>}
    </section>
  );

  function Protected({ doc, out, onDownload, pid }: { doc: Doc; out?: Out; onDownload: () => void; pid: string | null }) {
    const format = FORMAT[doc.mime_type ?? ""] ?? "MD";  // every format comes back as itself
    if (BUSY.has(doc.status)) {
      return <Placeholder>{w.working}</Placeholder>;
    }
    if (doc.status === "exception") {
      return (
        <div className="rounded-md border border-block/40 bg-block-soft px-4 py-3 text-[14px] flex flex-col justify-center gap-1">
          <span className="font-medium text-block">{w.exception}</span>
          {pid && <button className="text-left text-accent font-medium hover:underline" onClick={() => go(pid, "problemes")}>{w.why}</button>}
        </div>
      );
    }
    return (
      <div className="rounded-md border border-ok/40 bg-ok-soft px-4 py-3 flex items-center gap-3">
        <FormatBadge format={format} tone="ok" />
        <div className="flex-1 min-w-0">
          <div className="font-medium truncate">{w.protectedName(stem(doc.filename), format.toLowerCase())}</div>
          <div className="text-[13px] text-ink-2">
            {out?.state === "done" ? w.replaced(out.replaced ?? 0) : out?.state === "error" ? <span className="text-block">{out.message}</span> : w.ready}
          </div>
        </div>
        <button onClick={onDownload} disabled={out?.state === "working"}
          className="shrink-0 rounded-md bg-ink text-surface px-3.5 py-2 text-[14px] font-medium hover:bg-ink/90 disabled:opacity-50">
          {out?.state === "working" ? w.preparing : w.download}
        </button>
      </div>
    );
  }
}

function label(map: Record<string, string>, code: string): string {
  return map[code] ?? code;
}

function stem(name: string): string {
  const i = name.lastIndexOf(".");
  return i > 0 ? name.slice(0, i) : name;
}

function FileCard({ name, format, sub }: { name: string; format: string; sub: string }) {
  return (
    <div className="rounded-md border border-rule bg-surface px-4 py-3 flex items-center gap-3 min-w-0">
      <FormatBadge format={format} />
      <div className="min-w-0">
        <div className="font-medium truncate">{name}</div>
        <div className="text-[13px] text-ink-3">{sub}</div>
      </div>
    </div>
  );
}

function FormatBadge({ format, tone }: { format: string; tone?: "ok" }) {
  return (
    <span className={`shrink-0 inline-flex h-10 w-9 items-end justify-center rounded-[5px] pb-1 text-[10px] font-semibold tracking-wide
      ${tone === "ok" ? "bg-ok text-surface" : "bg-surface-3 text-ink-2"}`}>{format}</span>
  );
}

function Arrow({ active = true }: { active?: boolean }) {
  return (
    <div className={`flex items-center justify-center text-[20px] ${active ? "text-ok" : "text-rule-strong"}`} aria-hidden="true">→</div>
  );
}

function Placeholder({ children }: { children: string }) {
  return (
    <div className="rounded-md border border-dashed border-rule-strong px-4 py-3 flex items-center gap-2 text-[14px] text-ink-3">
      <span className="size-2 rounded-full bg-ink-3 animate-pulse" />{children}
    </div>
  );
}
