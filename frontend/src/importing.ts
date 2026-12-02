// Upload files into a project, then run the automatic processing (parcours par lot, L1).
// Shared by the project page and the home page drop zone ("Mes documents").

import { api, waitJob } from "./api";
import type { Messages } from "./i18n";

export async function importAndProcess(pid: string, files: File[], t: Messages, setBusy: (s: string) => void): Promise<string | null> {
  for (const [n, f] of files.entries()) {
    setBusy(t.batch.importing(n + 1, files.length));
    await api.upload(pid, f);
  }
  setBusy(t.batch.autoProcessing);
  const job = await waitJob((await api.process(pid)).job_id, (j) => setBusy(t.batch.autoProcessingProgress(j.progress)));
  return job.status === "succeeded" ? null : t.batch.interrupted(job.error_code ?? job.status);
}
