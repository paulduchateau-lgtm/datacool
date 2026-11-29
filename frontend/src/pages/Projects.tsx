import { useEffect, useState } from "react";
import { api, type Project } from "../api";
import { go } from "../App";
import { Button, Disclaimer, ErrorLine, Title } from "../components/ui";
import { useI18n } from "../i18n";

// Policy slugs sent to the API; their wording is in the dictionaries.
const POLICIES = ["juridique-standard", "ressources-humaines", "sante-renforcee", "collectivite"] as const;

export function Projects() {
  const { t, errorText } = useI18n();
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
      go(p.id);
    } catch (err) {
      setError(errorText(err));
    }
  }

  return (
    <>
      <Title>{t.projects.title}</Title>
      <p className="text-ink-2 mb-8">{t.projects.intro}</p>
      {projects && projects.length > 0 && (
        <ul className="rounded-md border border-rule divide-y divide-rule mb-10">
          {projects.map((p) => (
            <li key={p.id}>
              <a href={`#/p/${p.id}/lot`} className="flex items-center px-4 py-3 hover:bg-surface-2">
                <span className="flex-1 font-medium">{p.name}</span>
                <span className="text-ink-3 text-[14px]">{t.projects.files(p.document_count)}</span>
              </a>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={create} className="max-w-[480px] space-y-3">
        <h2 className="font-semibold">{t.projects.newProject}</h2>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder={t.projects.namePlaceholder} required maxLength={200}
          className="w-full rounded-md border border-rule-strong px-3 py-2.5" />
        <label className="block text-[14px] text-ink-2">
          {t.projects.startPolicy}
          <select value={policy} onChange={(e) => setPolicy(e.target.value)} className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2.5 bg-surface">
            {POLICIES.map((slug) => <option key={slug} value={slug}>{t.policy[slug]}</option>)}
          </select>
        </label>
        <Button variant="primary" disabled={!name.trim()}>{t.projects.create}</Button>
        <ErrorLine error={error} />
      </form>
      <Disclaimer />
    </>
  );
}
