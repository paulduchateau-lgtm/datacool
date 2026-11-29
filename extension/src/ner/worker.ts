/**
 * GLiNER in a dedicated worker of the offscreen document (extension origin). WebGPU when the
 * device has it, WASM otherwise. The tokenizer files ship with the extension; the weights come
 * from the private file system. transformers.js is forbidden to fetch anything remote.
 */
import { env } from "@xenova/transformers";
import { Gliner, WhitespaceTokenSplitter } from "gliner";
import { MODEL, modelFile } from "./model.js";

env.allowRemoteModels = false;
env.allowLocalModels = true;
env.localModelPath = new URL("/models/", self.location.href).href;

// GLiNER.js splits words with an ASCII \w: accented names were cut ("Hélène" → "H", "lène").
WhitespaceTokenSplitter.prototype.call = function* (text: string) {
  const re = /[\p{L}\p{N}_]+(?:[-_'’][\p{L}\p{N}_]+)*|\S/gu;
  for (let m = re.exec(text); m; m = re.exec(text)) yield [m[0], m.index, re.lastIndex] as [string, number, number];
} as never;

declare const __DEV__: boolean;
type In = { id: number; type: "load" } | { id: number; type: "analyze"; text: string };
type Raw = { spanText: string; start: number; end: number; label: string; score: number };

let gliner: Gliner | null = null;
let backend = "";
let loading: Promise<{ backend: string }> | null = null;

/** One load at a time: WebGPU refuses two sessions being created together. */
function load() {
  loading ??= create().catch((e) => {
    loading = null;
    throw e;
  });
  return loading;
}

async function create() {
  if (gliner) return { backend };
  const file = await modelFile();
  if (!file) throw new Error("model_missing");
  const bytes = new Uint8Array(await file.arrayBuffer());
  const gpu = !!(navigator as Navigator & { gpu?: unknown }).gpu && !!(await (navigator as unknown as { gpu: { requestAdapter(): Promise<unknown> } }).gpu.requestAdapter().catch(() => null));
  backend = gpu ? "webgpu" : "wasm";
  const g = new Gliner({
    tokenizerPath: "gliner",
    onnxSettings: { modelPath: bytes, executionProvider: backend as "webgpu" | "wasm", wasmPaths: new URL("/ort/", self.location.href).href, multiThread: false, maxThreads: 1 },
    transformersSettings: { allowLocalModels: true, useBrowserCache: false },
    maxWidth: 12,
  });
  await g.initialize();
  gliner = g;
  return { backend };
}

async function analyze(text: string) {
  await load();
  const labels = Object.keys(MODEL.labels);
  const res = (await gliner!.inference_with_chunking({ texts: [text], entities: labels, threshold: MODEL.threshold, flatNer: true })) as Raw[][];
  return (res[0] ?? []).map((e) => ({ start: e.start, end: e.end, label: e.label, score: e.score }));
}

self.onmessage = async ({ data }: MessageEvent<In>) => {
  try {
    const result = data.type === "load" ? await load() : await analyze(data.text);
    self.postMessage({ id: data.id, ok: true, result });
  } catch (e) {
    // A code only: an exception text could quote the analysed text.
    // Dev build only (local bench): the error detail, to diagnose the runtime. Never in the release build.
    const detail = __DEV__ ? String((e as Error)?.stack ?? e).slice(0, 600) : undefined;
    self.postMessage({ id: data.id, ok: false, code: e instanceof Error && e.message === "model_missing" ? "model_missing" : "ner_failed", detail });
  }
};
