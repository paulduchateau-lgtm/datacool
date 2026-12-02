import { useEffect, useState } from "react";
import { api, type Project } from "../api";
import { go } from "../App";
import { DropZone } from "../components/DropZone";
import { Button, Disclaimer, ErrorLine, Title } from "../components/ui";
import { importAndProcess } from "../importing";
import { useI18n } from "../i18n";

// Policy slugs sent to the API; their wording is in the dictionaries.
const POLICIES = ["juridique-standard", "ressources-humaines", "sante-renforcee", "collectivite"] as const;

// Home: drop documents straight away (they go to the default project
// "Mes documents"); a separate project is optional, to keep a case apart.
export function Projects() {
  const { t, lang, errorText } = useI18n();
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [name, setName] = useState("");
  const [policy, setPolicy] = useState<string>(POLICIES[0]);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.projects().then(setProjects).catch((e) => setError(errorText(e)));
  }, []);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    try {
      const p = await api.createProject(name.trim(), policy);
      go(p.id);
    } catch (err) {
      setError(errorText(err));
    }
  }

  async function drop(files: File[]) {
    if (!files.length) return;
    setError(null);
    try {
      const p = await api.defaultProject(t.projects.defaultName, lang === "fr" ? "fr" : "en");
      const problem = await importAndProcess(p.id, files, t, setBusy);
      if (problem) { setError(problem); setBusy(null); return; }
      go(p.id, "lot");
    } catch (err) {
      setError(errorText(err));
      setBusy(null);
    }
  }

  const sorted = projects ? [...projects].sort((a, b) => Number(b.is_default) - Number(a.is_default)) : [];
  const defaultProject = sorted.find((p) => p.is_default);
  return (
    <>
      <Title>{t.projects.dropTitle}</Title>
      <p className="text-ink-2 mb-6">{t.projects.dropIntro(defaultProject?.name ?? t.projects.defaultName)}</p>
      <DropZone onFiles={drop} busy={busy} />
      <ErrorLine error={error} />

      {sorted.length > 0 && (
        <>
          <h2 className="font-semibold mt-12 mb-3">{t.projects.title}</h2>
          <ul className="rounded-md border border-rule divide-y divide-rule">
            {sorted.map((p) => (
              <li key={p.id}>
                <a href={`#/p/${p.id}/lot`} className="flex items-center px-4 py-3 hover:bg-surface-2">
                  <span className="flex-1 font-medium">{p.name}</span>
                  <span className="text-ink-3 text-[14px]">{t.projects.files(p.document_count)}</span>
                </a>
              </li>
            ))}
          </ul>
        </>
      )}

      <form onSubmit={create} className="max-w-[480px] space-y-3 mt-12">
        <h2 className="font-semibold">{t.projects.newProject}</h2>
        <p className="text-[14px] text-ink-2">{t.projects.newProjectHint}</p>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder={t.projects.namePlaceholder} required maxLength={200}
          className="w-full rounded-md border border-rule-strong px-3 py-2.5" />
        <label className="block text-[14px] text-ink-2">
          {t.projects.startPolicy}
          <select value={policy} onChange={(e) => setPolicy(e.target.value)} className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2.5 bg-surface">
            {POLICIES.map((slug) => <option key={slug} value={slug}>{t.policy[slug]}</option>)}
          </select>
        </label>
        <Button variant="secondary" disabled={!name.trim()}>{t.projects.create}</Button>
      </form>
      <Disclaimer />
    </>
  );
}
