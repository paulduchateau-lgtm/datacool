import { useRef, useState } from "react";

export function DropZone({ onFiles, busy, compact = false }: { onFiles: (f: File[]) => void; busy: string | null; compact?: boolean }) {
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); if (!busy) onFiles([...e.dataTransfer.files]); }}
      className={`rounded-md border border-dashed ${over ? "border-accent bg-accent-soft" : "border-rule-strong"} ${compact ? "px-4 py-4" : "px-6 py-14"} text-center`}
    >
      <p className={compact ? "text-[14px] text-ink-2" : "text-ink-2 mb-2"}>
        {busy ? `${busy}…` : compact ? "Déposez d'autres fichiers ici, ou " : "Déposez vos fichiers ici"}
        {!busy && (
          <button className="text-accent font-medium" onClick={() => input.current?.click()}>
            {compact ? "choisissez-les" : ""}
          </button>
        )}
      </p>
      {!compact && !busy && (
        <>
          <button className="text-accent font-medium" onClick={() => input.current?.click()}>Choisir des fichiers</button>
          <p className="text-[13px] text-ink-3 mt-4">PDF (y compris scannés), Word, texte, Markdown, images. Les fichiers restent sur cet ordinateur.</p>
        </>
      )}
      <input ref={input} type="file" multiple hidden onChange={(e) => { onFiles([...(e.target.files ?? [])]); e.target.value = ""; }} />
    </div>
  );
}
