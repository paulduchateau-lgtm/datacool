import { api, type Export } from "./api";

// Folder remembered per project (convenience only: a missing value falls back to the default).
const KEY = (pid: string) => `cloak.export-folder.${pid}`;

export function folderName(pid: string): string {
  try {
    return localStorage.getItem(KEY(pid)) || "Projet";
  } catch {
    return "Projet";
  }
}

export function setFolderName(pid: string, name: string) {
  try {
    localStorage.setItem(KEY(pid), name);
  } catch {
    /* storage unavailable: keep the default */
  }
}

export const exportFolder = (pid: string) => `~/Cloak/Exports/${folderName(pid)}`;

let mode: string | null = null;
async function isMac(): Promise<boolean> {
  if (mode === null) mode = (await fetch("/api/health").then((r) => r.json())).mode;
  return mode === "mac";
}

export async function runDirectExport(pid: string, format = "md"): Promise<Export> {
  const destination = (await isMac()) ? folderName(pid) : null;
  return api.createExport(pid, { format, destination });
}
