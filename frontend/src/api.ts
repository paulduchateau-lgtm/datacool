// Thin client for the Datacool API v1. Every write carries the anti-CSRF header.

import { messages } from "./i18n";

export const API = "/api/v1";

export class ApiError extends Error {
  constructor(public code: string, message: string) {
    super(message);
  }
}

export type Project = { id: string; name: string; description: string | null; document_count: number; is_default: boolean };
export type Doc = { id: string; filename: string; mime_type: string | null; status: string; rejection_reason: string | null; duplicate_of: string | null };
export type Summary = {
  documents: { total: number; ready: number; exception: number; in_progress: number; rejected: number; excluded: number };
  problems: { count: number; documents: number };
  notes: Record<string, { documents: number; count: number }>;
  entities: Record<string, number>;
  identities: { ambiguous: number; suggested: number };
  kept_in_clear: string[];
  detection: { ner_required: boolean; ner_model: string; ner_available: boolean | null; ner_reason: string | null; degraded: boolean };
  last_export: { id: string; created_at: string; file_count: number; validation_status: string } | null;
};
export type Issue = { id: string; document_id: string; code: string; severity: string; details: Record<string, unknown>; actions: string[] };
export type Suggestion = { id: string; candidate_id: string; reason: string; candidate_value: string | null };
export type Entity = {
  id: string; category: string; value: string; pseudonym: string; used_pseudonym: string; occurrences: number;
  documents: number; status: string; partial: boolean; merged_into_id: string | null; suggestions: Suggestion[];
};
export type ExportCheck = { code: string; severity: string; category?: string; count?: number };
export type Export = {
  id: string; created_at: string; format: string; file_count: number; validation_status: string; mapping_version: number;
  report: { documents: { document_id: string; included: boolean; checks: ExportCheck[]; kept: Record<string, number> }[] };
};
export type RestoreIssue = { code: string; start: number; end: number; token: string | null; suggestion: string | null };
export type Column = {
  column_id: string; sheet: string | null; header: string; types: Record<string, number>; cells: number; distinct: number;
  category: string | null; role: string | null; transformation: string; params: Record<string, unknown>;
  scope: string; group_id: string | null; impact: string | null; samples: { original: string; protected: string }[];
};
export type Preview = { kind: string; sheets: { name: string; headers: string[]; rows: { original: string[]; protected: string[] }[] }[] };
export type JoinSuggestion = {
  consistent: boolean; shared_values: number;
  members: { document_id: string; filename: string; column_id: string; header: string; category: string | null; transformation: string }[];
};
export type ModelInstall = { name: string; state: string; received: number; total: number; error: string | null; source_host: string };
export type Job = { id: string; status: string; progress: number; current_step: string | null; error_code: string | null };

// Server mode only: the API token, kept for this tab (never in localStorage).
function token(): string | null {
  try { return sessionStorage.getItem("datacool.token"); } catch { return null; }
}

async function call<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const headers = new Headers(init.headers);
  const t = token();
  if (t) headers.set("Authorization", `Bearer ${t}`);
  if (init.method && init.method !== "GET") headers.set("X-Datacool-Request", "1");
  if (init.body && typeof init.body === "string") headers.set("Content-Type", "application/json");
  const res = await fetch(`${API}${path}`, { ...init, headers, credentials: "same-origin" });
  if (res.status === 401 && retry) {
    const given = window.prompt(messages().api.tokenPrompt);
    if (given) {
      try { sessionStorage.setItem("datacool.token", given.trim()); } catch { /* tab without storage */ }
      return call<T>(path, init, false);
    }
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    // API v1 error envelope: {"error": {"code", "message", "details"}}.
    throw new ApiError(body.error?.code ?? "unknown", body.error?.message ?? messages().api.httpError(res.status));
  }
  if (res.status === 204) return undefined as T;
  return res.headers.get("content-type")?.includes("json") ? res.json() : (res.blob() as Promise<T>);
}

// A downloaded file with the name the server gives it (Content-Disposition).
export async function fetchFile(path: string): Promise<{ blob: Blob; name: string }> {
  const headers = new Headers();
  const t = token();
  if (t) headers.set("Authorization", `Bearer ${t}`);
  const res = await fetch(`${API}${path}`, { headers, credentials: "same-origin" });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(body.error?.code ?? "unknown", body.error?.message ?? messages().api.httpError(res.status));
  }
  const name = /filename="([^"]+)"/.exec(res.headers.get("content-disposition") ?? "")?.[1] ?? "datacool";
  return { blob: await res.blob(), name };
}

const post = <T>(path: string, body?: unknown) => call<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });

export const api = {
  projects: () => call<Project[]>("/projects"),
  createProject: (name: string, policy: string) => post<Project>("/projects", { name, policy }),
  // "Mes documents": created on first use, then returned as is.
  defaultProject: (name: string, language: string) => post<Project>("/projects/default", { name, language }),
  project: (id: string) => call<Project>(`/projects/${id}`),
  documents: (pid: string) => call<Doc[]>(`/projects/${pid}/documents`),
  upload: (pid: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return call<Doc>(`/projects/${pid}/documents`, { method: "POST", body: form });
  },
  process: (pid: string) => post<{ job_id: string }>(`/projects/${pid}/process`),
  job: (id: string) => call<Job>(`/jobs/${id}`),
  summary: (pid: string) => call<Summary>(`/projects/${pid}/summary`),
  issues: (pid: string) => call<Issue[]>(`/projects/${pid}/issues`),
  resolve: (pid: string, issueId: string, action: string) => post<void>(`/projects/${pid}/issues/${issueId}/resolve`, { action }),
  entities: (pid: string) => call<Entity[]>(`/projects/${pid}/entities`),
  merge: (pid: string, id: string, target: string) => post<void>(`/projects/${pid}/entities/${id}/merge`, { target_id: target }),
  rejectSuggestion: (pid: string, id: string) => post<void>(`/projects/${pid}/suggestions/${id}/reject`),
  unmerge: (pid: string, id: string) => post<void>(`/projects/${pid}/entities/${id}/unmerge`),
  reopenSuggestion: (pid: string, id: string) => post<void>(`/projects/${pid}/suggestions/${id}/reopen`),
  reopenIssue: (pid: string, id: string) => post<void>(`/projects/${pid}/issues/${id}/reopen`),
  keep: (pid: string, id: string, kept: boolean) => post<void>(`/projects/${pid}/entities/${id}/keep`, { kept }),
  exports: (pid: string) => call<Export[]>(`/projects/${pid}/exports`),
  createExport: (pid: string, body: { format: string; destination?: string | null }) => post<Export>(`/projects/${pid}/exports`, body),
  health: () => call<{ mode: string; version: string; ner: { model: string; available: boolean; reason: string | null } }>("/health"),
  // Detection model of the Mac application (ADR 0024).
  modelStatus: (name: string) => call<ModelInstall>(`/models/${name}`),
  modelDownload: (name: string) => post<ModelInstall>(`/models/${name}/download`),
  modelCancel: (name: string) => post<ModelInstall>(`/models/${name}/cancel`),
  modelImport: (name: string, file: File) =>
    call<ModelInstall>(`/models/${name}/import`, { method: "POST", body: file, headers: { "Content-Type": "application/octet-stream" } }),
  // One document, in its own format (DOCX stays DOCX...), then the file itself.
  protectDocument: (pid: string, did: string) => post<Export>(`/projects/${pid}/exports`, { format: "original", document_ids: [did] }),
  exportFile: (pid: string, eid: string) => fetchFile(`/projects/${pid}/exports/${eid}/file`),
  download: (pid: string, eid: string) => call<Blob>(`/projects/${pid}/exports/${eid}/download`),
  auditChain: () => call<{ intact: boolean; events: number }>("/audit/verify"),
  columns: (pid: string, did: string) => call<Column[]>(`/projects/${pid}/documents/${did}/columns`),
  preview: (pid: string, did: string) => call<Preview>(`/projects/${pid}/documents/${did}/preview`),
  setColumnRule: (pid: string, did: string, cid: string, body: { category: string | null; role: string | null; transformation: string; params: Record<string, unknown>; scope: string }) =>
    call<{ documents_to_process: number }>(`/projects/${pid}/documents/${did}/columns/${cid}`, { method: "PUT", body: JSON.stringify(body) }),
  joinSuggestions: (pid: string) => call<JoinSuggestion[]>(`/projects/${pid}/column-groups/suggestions`),
  createGroup: (pid: string, members: { document_id: string; column_id: string }[], category: string, transformation: string) =>
    post<{ group_id: string }>(`/projects/${pid}/column-groups`, { members, category, transformation }),
  restore: (pid: string, exportId: string, text: string, acceptAltered = false) =>
    post<{ text: string; replaced: number; issues: RestoreIssue[] }>(`/projects/${pid}/restore`,
      { text, export_id: exportId, accept_altered: acceptAltered }),
};

export async function waitJob(id: string, onProgress?: (j: Job) => void): Promise<Job> {
  for (;;) {
    const job = await api.job(id);
    onProgress?.(job);
    if (["succeeded", "failed", "cancelled", "interrupted"].includes(job.status)) return job;
    await new Promise((r) => setTimeout(r, 400));
  }
}
