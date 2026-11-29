/**
 * The GLiNER model of the extension: gliner_multi-v2.1 (Apache-2.0, urchade), ONNX FP16 export by
 * onnx-community, pinned to a revision and a SHA-256. INT8 is not offered: it detects nothing
 * (docs/BENCHMARK.md). Stored in the extension's private file system (OPFS), never in the site's.
 *
 * The only network access of the extension: downloading these weights, on an explicit click, from
 * Hugging Face. No user data is sent. Importing the file from disk avoids even that.
 */
export const MODEL = {
  repo: "onnx-community/gliner_multi-v2.1",
  revision: "6ddaeb9413b0e71ad8457da1aab378a165b24058",
  file: "onnx/model_fp16.onnx",
  size: 579_717_643,
  sha256: "9cec3c771bfa7e886e029cd013326b13ad7d18f58fac33824f43c106fbdfe920",
  /** Same labels and threshold as Datacool Studio (docs/BENCHMARK.md). */
  labels: { person: "PER", organization: "ORG", project: "PRJ" } as const,
  threshold: 0.5,
};

export const MODEL_URL = `https://huggingface.co/${MODEL.repo}/resolve/${MODEL.revision}/${MODEL.file}`;
const NAME = "gliner_multi-v2.1-fp16.onnx";
const PARTIAL = `${NAME}.partial`;

const dir = () => navigator.storage.getDirectory();

export async function modelFile(): Promise<File | null> {
  try {
    const f = await (await (await dir()).getFileHandle(NAME)).getFile();
    return f.size === MODEL.size ? f : null;
  } catch {
    return null;
  }
}

export async function deleteModel() {
  const d = await dir();
  for (const n of [NAME, PARTIAL]) await d.removeEntry(n).catch(() => {});
}

const hex = (b: ArrayBuffer) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");

/**
 * Writes the weights from a stream into a temporary file, checks size and SHA-256, then moves it
 * in place. A file that does not match is deleted: nothing unverified is ever loaded.
 */
export async function installModel(stream: ReadableStream<Uint8Array>, onProgress: (bytes: number) => void): Promise<"ok" | "size_mismatch" | "hash_mismatch"> {
  const d = await dir();
  await d.removeEntry(PARTIAL).catch(() => {});
  const handle = await d.getFileHandle(PARTIAL, { create: true });
  const out = await handle.createWritable();
  let n = 0;
  const reader = stream.getReader();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      n += value.byteLength;
      if (n > MODEL.size) break;
      await out.write(value as Uint8Array<ArrayBuffer>);
      onProgress(n);
    }
  } finally {
    await out.close();
  }
  const file = await handle.getFile();
  if (file.size !== MODEL.size) {
    await d.removeEntry(PARTIAL);
    return "size_mismatch";
  }
  // Web Crypto has no streaming digest: the file is read once in memory (580 Mo), on a desktop.
  const digest = hex(await crypto.subtle.digest("SHA-256", await file.arrayBuffer()));
  if (digest !== MODEL.sha256) {
    await d.removeEntry(PARTIAL);
    return "hash_mismatch";
  }
  // OPFS move (Chrome ≥ 110), absent from TypeScript's DOM types.
  await (handle as unknown as { move(name: string): Promise<void> }).move(NAME);
  return "ok";
}
