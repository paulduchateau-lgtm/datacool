import { useEffect, useState, type ReactNode } from "react";
import { api, type Project, type Summary } from "../api";
import type { Route } from "../App";
import { useI18n } from "../i18n";
import { LanguageSelect } from "../i18n/LanguageSelect";
import { ModelSetup } from "./ModelSetup";
import { StatusPill } from "./StatusPill";

const SECTIONS = ["fichiers", "lot", "entites", "donnees", "export", "restauration"] as const;

export function Shell({ route, children }: { route: Route; children: ReactNode }) {
  const { t } = useI18n();
  const [project, setProject] = useState<Project | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  useEffect(() => {
    setProject(null);
    setSummary(null);
    if (!route.project) return;
    api.project(route.project).then(setProject).catch(() => setProject(null));
    api.summary(route.project).then(setSummary).catch(() => setSummary(null));
  }, [route.project, route.section]);

  const counts: Record<string, number | undefined> = {
    lot: summary?.problems.count || undefined,
    entites: summary ? summary.identities.ambiguous + summary.identities.suggested || undefined : undefined,
  };
  return (
    <div className="flex min-h-screen">
      <nav className="w-[184px] shrink-0 border-r border-rule bg-surface-2 flex flex-col px-2 py-3 text-[15px]">
        <div className="px-2 pb-4">
          <div className="size-6 rounded-[6px] bg-ink" aria-label="Datacool" />
        </div>
        <a href="#/" className={item(!route.project)}>{t.shell.projects}</a>
        {project && (
          <>
            <div className="px-2 pt-4 pb-1 text-[13px] text-ink-3 truncate">{project.name}</div>
            {SECTIONS.map((key) => (
              <a key={key} href={`#/p/${project.id}/${key}`} className={item(route.section === key || (key === "lot" && route.section === "problemes"))}>
                <span className="flex-1">{t.shell.sections[key]}</span>
                {counts[key] ? <span className="text-[13px] font-medium">{counts[key]}</span> : null}
              </a>
            ))}
          </>
        )}
      </nav>
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-[52px] border-b border-rule flex items-center px-4 gap-2 text-[14px]">
          <a href="#/" className="font-semibold">Datacool</a>
          {project && <><span className="text-rule-strong">/</span><span className="text-ink-2">{project.name}</span></>}
          <div className="ml-auto flex items-center gap-2"><LanguageSelect /><StatusPill /></div>
        </header>
        <main className="flex-1 px-16 py-12 max-w-[920px]"><ModelSetup />{children}</main>
      </div>
    </div>
  );
}

const item = (active: boolean) =>
  `flex items-center gap-2 rounded-[8px] px-2 py-1.5 ${active ? "bg-surface-3 font-medium" : "hover:bg-surface-3/60 text-ink-2"}`;
