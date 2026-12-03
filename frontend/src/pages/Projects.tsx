import { useEffect, useState } from "react";
import { api, type Project } from "../api";
import { go } from "../App";
import { Button, Disclaimer, ErrorLine, Title } from "../components/ui";
import { Workspace } from "../components/Workspace";
import { useI18n } from "../i18n";

// Policy slugs sent to the API; their wording is in the dictionaries.
const POLICIES = ["juridique-standard", "ressources-humaines", "sante-renforcee", "collectivite"] as const;

// Home: the two-column workspace of the default project "Mes documents"
// (created on the first drop). Other projects are optional, to keep a case apart.
export function Projects() {
  const { t, lang, errorText } = useI18n();
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [name, setName] = useState("");
  const [policy, setPolicy] = useState<string>(POLICIES[0]);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.projects().then(setProjects).catch((e) => setError(errorText(e)));
  }, []);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    try {
      const p = await api.createProject(name.trim(), policy);
      go(p.id, "fichiers");
    } catch (err) {
      setError(errorText(err));
    }
  }

  async function ensureDefault(): Promise<string> {
    const p = await api.defaultProject(t.projects.defaultName, lang === "fr" ? "fr" : "en");
    setProjects((list) => (list && !list.some((x) => x.id === p.id) ? [p, ...list] : list));
    return p.id;
  }

  if (!projects) return <ErrorLine error={error} />;
  const mine = projects.find((p) => p.is_default) ?? null;
  const others = projects.filter((p) => !p.is_default);
  return (
    <>
      <Title>{t.projects.dropTitle}</Title>
      <p className="text-ink-2 mb-8 max-w-[680px]">{t.projects.dropIntro(mine?.name ?? t.projects.defaultName)}</p>
      <Workspace pid={mine?.id ?? null} ensureProject={ensureDefault} />
      {mine && (
        <p className="mt-4 text-[14px] text-ink-2">
          <button className="text-accent font-medium hover:underline" onClick={() => go(mine.id, "lot")}>{t.workspace.review}</button>
        </p>
      )}
      <ErrorLine error={error} />

      {others.length > 0 && (
        <>
          <h2 className="font-semibold mt-14 mb-3">{t.projects.otherProjects}</h2>
          <ul className="rounded-md border border-rule divide-y divide-rule">
            {others.map((p) => (
              <li key={p.id}>
                <a href={`#/p/${p.id}/fichiers`} className="flex items-center px-4 py-3 hover:bg-surface-2">
                  <span className="flex-1 font-medium">{p.name}</span>
                  <span className="text-ink-3 text-[14px]">{t.projects.files(p.document_count)}</span>
                </a>
              </li>
            ))}
          </ul>
        </>
      )}

      <details className="mt-12 max-w-[480px]">
        <summary className="font-semibold cursor-pointer">{t.projects.newProject}</summary>
        <form onSubmit={create} className="space-y-3 mt-3">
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
      </details>
      <Disclaimer />
    </>
  );
}
