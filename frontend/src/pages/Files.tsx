import { useEffect, useState } from "react";
import { api, type Project } from "../api";
import { go } from "../App";
import { Disclaimer, Title } from "../components/ui";
import { Workspace } from "../components/Workspace";
import { useI18n } from "../i18n";

// A project's main screen: the two-column workspace.
export function Files({ pid }: { pid: string }) {
  const { t } = useI18n();
  const [project, setProject] = useState<Project | null>(null);
  useEffect(() => { api.project(pid).then(setProject).catch(() => setProject(null)); }, [pid]);
  return (
    <>
      <Title>{project?.name ?? t.shell.sections.fichiers}</Title>
      <p className="text-ink-2 mb-8 max-w-[680px]">{t.workspace.intro}</p>
      <Workspace pid={pid} ensureProject={async () => pid} />
      <p className="mt-4 text-[14px]">
        <button className="text-accent font-medium hover:underline" onClick={() => go(pid, "lot")}>{t.workspace.review}</button>
      </p>
      <Disclaimer />
    </>
  );
}
