/**
 * Offscreen document: hosts the GLiNER worker for the service worker (which cannot use WebGPU or
 * keep 2 GB of model in memory between wake-ups). Answers only messages addressed to it.
 */
const worker = new Worker(new URL("ner-worker.js", location.href), { type: "module" });
let next = 1;
const waiting = new Map<number, (r: unknown) => void>();
worker.onmessage = ({ data }) => {
  waiting.get(data.id)?.(data);
  waiting.delete(data.id);
};

function call(m: { type: "load" } | { type: "analyze"; text: string }) {
  const id = next++;
  return new Promise((resolve) => {
    waiting.set(id, resolve);
    worker.postMessage({ id, ...m });
  });
}

chrome.runtime.onMessage.addListener((m: { target?: string; type: string; text?: string }, sender, reply) => {
  if (m.target !== "offscreen" || sender.id !== chrome.runtime.id) return false;
  if (m.type === "ner:load") void call({ type: "load" }).then(reply);
  else if (m.type === "ner:analyze") void call({ type: "analyze", text: m.text ?? "" }).then(reply);
  else return false;
  return true;
});
