import { useEffect, useState } from "react";
import { api, type Project } from "../api";
import { go } from "../App";
import { Button, Disclaimer, ErrorLine, Title } from "../components/ui";

const POLICIES = [
  ["juridique-standard", "Juridique standard"],
  ["ressources-humaines", "Ressources humaines"],
  ["sante-renforcee", "Santé renforcée"],
  ["collectivite", "Collectivité"],
] as const;

export function Projects() {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [name, setName] = useState("");
  const [policy, setPolicy] = useState<string>(POLICIES[0][0]);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api.projects().then(setProjects).catch((e) => setError(e.message));
  }, []);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    try {
      const p = await api.createProject(name.trim(), policy);
      go(p.id);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <>
      <Title>Projets</Title>
      <p className="text-ink-2 mb-8">Chaque projet a son propre référentiel : les pseudonymes ne sont jamais partagés entre projets.</p>
      {projects && projects.length > 0 && (
        <ul className="rounded-md border border-rule divide-y divide-rule mb-10">
          {projects.map((p) => (
            <li key={p.id}>
              <a href={`#/p/${p.id}/lot`} className="flex items-center px-4 py-3 hover:bg-surface-2">
                <span className="flex-1 font-medium">{p.name}</span>
                <span className="text-ink-3 text-[14px]">{p.document_count} fichier{p.document_count > 1 ? "s" : ""}</span>
              </a>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={create} className="max-w-[480px] space-y-3">
        <h2 className="font-semibold">Nouveau projet</h2>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Nom du projet" required maxLength={200}
          className="w-full rounded-md border border-rule-strong px-3 py-2.5" />
        <label className="block text-[14px] text-ink-2">
          Politique de départ
          <select value={policy} onChange={(e) => setPolicy(e.target.value)} className="mt-1 w-full rounded-md border border-rule-strong px-3 py-2.5 bg-surface">
            {POLICIES.map(([slug, label]) => <option key={slug} value={slug}>{label}</option>)}
          </select>
        </label>
        <Button variant="primary" disabled={!name.trim()}>Créer le projet</Button>
        <ErrorLine error={error} />
      </form>
      <Disclaimer />
    </>
  );
}
