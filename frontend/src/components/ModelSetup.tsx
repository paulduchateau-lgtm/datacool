import { useCallback, useEffect, useRef, useState } from "react";
import { api, type ModelInstall } from "../api";
import { label, useI18n } from "../i18n";
import { Button } from "./ui";

const BUSY = ["downloading", "importing", "verifying"];

// Mac application only (ADR 0024): shown while the name detection model is
// missing. Download on click (the only outgoing connection of Datacool) or
// import of the same archive; both are checked by size and SHA-256.
export function ModelSetup() {
  const { t, errorText } = useI18n();
  const [model, setModel] = useState<string | null>(null);
  const [st, setSt] = useState<ModelInstall | null>(null);
  const [error, setError] = useState<string | null>(null);
  const file = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.health().then((h) => {
      if (h.mode === "mac" && h.ner.reason === "model_not_installed") setModel(h.ner.model);
    }).catch(() => undefined);
  }, []);

  const refresh = useCallback(async () => {
    if (model) setSt(await api.modelStatus(model));
  }, [model]);
  useEffect(() => { refresh().catch(() => setModel(null)); }, [refresh]);

  const busy = st !== null && BUSY.includes(st.state);
  useEffect(() => {
    if (!busy) return;
    const timer = window.setInterval(() => { refresh().catch(() => undefined); }, 500);
    return () => window.clearInterval(timer);
  }, [busy, refresh]);

  if (!model || !st) return null;
  const m = t.model;

  if (st.state === "installed") {
    return (
      <div className="mb-8 rounded-md border border-rule bg-surface-2 px-5 py-4 text-[15px]">
        {m.installed} <button className="text-accent font-medium hover:underline" onClick={() => window.location.reload()}>{m.reload}</button>
      </div>
    );
  }

  async function run(action: () => Promise<ModelInstall>) {
    setError(null);
    try {
      setSt(await action());
    } catch (e) {
      setError(errorText(e));
    } finally {
      refresh().catch(() => undefined);
    }
  }

  function picked(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (f && model) {
      setSt({ ...st!, state: "importing", received: 0, error: null });
      run(() => api.modelImport(model, f));
    }
  }

  const total = st.total || 1;
  const pct = Math.min(100, Math.round((st.received / total) * 100));
  return (
    <section className="mb-10 rounded-md border border-rule-strong px-5 py-5 text-[15px]" aria-live="polite">
      <h2 className="font-semibold text-[17px] mb-2">{m.title}</h2>
      <p className="text-ink-2 mb-2">{m.why}</p>
      <p className="text-ink-2 mb-4">{m.how(t.common.num(Math.round(st.total / 1e8) / 10), st.source_host)}</p>

      {busy ? (
        <div className="space-y-2">
          <div className="h-2 rounded-full bg-surface-3 overflow-hidden" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
            <div className="h-full bg-ink transition-[width]" style={{ width: `${st.state === "verifying" ? 100 : pct}%` }} />
          </div>
          <div className="flex items-center gap-4 text-[14px] text-ink-2">
            <span className="flex-1">{st.state === "verifying" ? m.verifying : m.progress(st.state === "importing", t.common.percent(pct / 100))}</span>
            {st.state === "downloading" && <Button variant="link" onClick={() => run(() => api.modelCancel(model))}>{m.cancel}</Button>}
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap items-center gap-3">
          <Button variant="primary" onClick={() => run(() => api.modelDownload(model))}>{m.download}</Button>
          <Button onClick={() => file.current?.click()}>{m.import}</Button>
          <input ref={file} type="file" accept=".tar,application/x-tar" className="hidden" onChange={picked} />
        </div>
      )}
      {st.state === "failed" && <p className="text-block text-[14px] mt-3">{m.failed(label(m.errors, st.error))}</p>}
      {error && <p className="text-block text-[14px] mt-3">{error}</p>}
      <p className="text-ink-3 text-[13px] mt-4">{m.offline}</p>
    </section>
  );
}
