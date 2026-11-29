/**
 * Builds the unpacked extension into dist/. `--dev` adds the local test bench (localhost) to the
 * sites the extension runs on; the normal build only targets Claude, ChatGPT and Gemini.
 */
import { build } from "esbuild";
import { createHash } from "node:crypto";
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";

const dev = process.argv.includes("--dev");
const out = "dist";
rmSync(out, { recursive: true, force: true });
mkdirSync(out);

const sites = ["https://claude.ai/*", "https://chatgpt.com/*", "https://gemini.google.com/*"];
const bench = ["http://localhost/*", "http://127.0.0.1/*"];
const matches = dev ? [...sites, ...bench] : sites;

const common = { bundle: true, target: "chrome116", legalComments: "none", logLevel: "warning", define: { __DEV__: dev ? "true" : "false" } };

// GLiNER.js imports onnxruntime-web 1.19.2, which hangs at start-up: every onnxruntime-web import is
// routed to 1.31.1 ("ortnew"). Node-only modules pulled in by transformers.js are stubbed.
const ort131 = {
  name: "ort131",
  setup(b) {
    b.onResolve({ filter: /^onnxruntime-web(\/.*)?$/ }, (a) => {
      const sub = a.path.replace("onnxruntime-web", "");
      return b.resolve(sub === "/webgpu" ? "ortnew/webgpu" : "ortnew", { resolveDir: a.resolveDir, kind: a.kind });
    });
  },
};
const stubs = {
  name: "stubs",
  setup(b) {
    b.onResolve({ filter: /^(fs|path|url|sharp|onnxruntime-node)$/ }, (a) => ({ path: a.path, namespace: "stub" }));
    b.onLoad({ filter: /.*/, namespace: "stub" }, () => ({ contents: "export default {};", loader: "js" }));
  },
};

// Tokenizer files of the pinned model revision, fetched once at build time and checked.
const REV = "6ddaeb9413b0e71ad8457da1aab378a165b24058";
const TOKENIZER = {
  "tokenizer.json": "914bd3c8fb7b525af9e23b60d0ec7b1248ddb2b99014efd9c02ebeb022f8cab7",
  "tokenizer_config.json": "78f866883daf7ee2bc400200a155cdbe9116ed0a6ed597ff573ea2c9862a89a6",
  "special_tokens_map.json": "9463f61e1b109a8eb4688b829260d7c6b1e6dff04c98ff7269bb89e2b92369b9",
  "added_tokens.json": "030e747c4ca7992a3ac794c6fda9919352c88ae722e85178217cd083b450078d",
  "config.json": "8aece71b73ca0fbd6dd121ad755deb736e7757d053ced523c2e4959ff446d3f5",
  "gliner_config.json": "1ef59c57fe6816a155697a5670ca8d0faf0babe13f199a2c2b5b65113399ed72",
};
const CACHE = ".cache/gliner";
mkdirSync(CACHE, { recursive: true });
for (const [f, sha] of Object.entries(TOKENIZER)) {
  const path = `${CACHE}/${f}`;
  if (!existsSync(path)) {
    const res = await fetch(`https://huggingface.co/onnx-community/gliner_multi-v2.1/resolve/${REV}/${f}`);
    if (!res.ok) throw new Error(`téléchargement de ${f} impossible (${res.status})`);
    writeFileSync(path, Buffer.from(await res.arrayBuffer()));
  }
  const got = createHash("sha256").update(readFileSync(path)).digest("hex");
  if (got !== sha) {
    rmSync(path);
    throw new Error(`${f} : empreinte inattendue, fichier supprimé`);
  }
}
await build({ ...common, entryPoints: { background: "src/background.ts", panel: "src/panel/panel.ts", options: "src/options/options.ts" }, outdir: out, format: "esm" });
await build({ ...common, entryPoints: { content: "src/content/index.ts" }, outdir: out, format: "iife" });
await build({ ...common, entryPoints: { offscreen: "src/ner/offscreen.ts" }, outdir: out, format: "esm" });
await build({ ...common, entryPoints: { "ner-worker": "src/ner/worker.ts" }, outdir: out, format: "esm", plugins: [stubs, ort131] });

mkdirSync(`${out}/ort`);
// ORT 1.31: WebGPU loads the "asyncify" (or "jspi") build, the WASM backend the plain one.
for (const f of ["asyncify", "jspi", ""].flatMap((v) => [`ort-wasm-simd-threaded${v ? `.${v}` : ""}.mjs`, `ort-wasm-simd-threaded${v ? `.${v}` : ""}.wasm`]))
  if (existsSync(`node_modules/ortnew/dist/${f}`)) cpSync(`node_modules/ortnew/dist/${f}`, `${out}/ort/${f}`);
cpSync(CACHE, `${out}/models/gliner`, { recursive: true });

for (const f of ["panel.html", "options.html", "offscreen.html", "ui.css"]) cpSync(`static/${f}`, `${out}/${f}`);
cpSync("static/brand", `${out}/brand`, { recursive: true });
mkdirSync(`${out}/icons`);
for (const n of [16, 32, 48, 128]) cpSync(`static/icons/icon-${n}.png`, `${out}/icons/icon-${n}.png`);
cpSync("../lite/LICENSE", `${out}/LICENSE`);

// Name and description in Chrome's extension list, in the browser's language (_locales).
const DESCRIPTIONS = {
  fr: "Pseudonymise vos messages avant Claude, ChatGPT et Gemini, et remet les vrais noms dans un panneau local.",
  en: "Pseudonymises your messages before Claude, ChatGPT and Gemini, and puts the real names back in a local panel.",
  es: "Seudonimiza tus mensajes antes de Claude, ChatGPT y Gemini, y devuelve los nombres reales en un panel local.",
  de: "Pseudonymisiert Ihre Nachrichten vor Claude, ChatGPT und Gemini und setzt die echten Namen in einem lokalen Bereich wieder ein.",
  it: "Pseudonimizza i tuoi messaggi prima di Claude, ChatGPT e Gemini, e rimette i nomi veri in un pannello locale.",
  pt: "Pseudonimiza as suas mensagens antes do Claude, do ChatGPT e do Gemini, e repõe os nomes reais num painel local.",
};
const COMMAND = {
  fr: "Protéger le champ de saisie actif",
  en: "Protect the active input field",
  es: "Proteger el campo de escritura activo",
  de: "Aktives Eingabefeld schützen",
  it: "Proteggi il campo di scrittura attivo",
  pt: "Proteger a caixa de escrita ativa",
};
for (const [lang, description] of Object.entries(DESCRIPTIONS)) {
  mkdirSync(`${out}/_locales/${lang}`, { recursive: true });
  writeFileSync(`${out}/_locales/${lang}/messages.json`, JSON.stringify({ extName: { message: dev ? "datacool (dev)" : "datacool" }, extDescription: { message: description }, cmdProtect: { message: COMMAND[lang] } }, null, 2));
}

const manifest = {
  manifest_version: 3,
  name: "__MSG_extName__",
  version: "0.2.2",
  description: "__MSG_extDescription__",
  default_locale: "fr",
  minimum_chrome_version: "116",
  permissions: ["storage", "sidePanel", "offscreen", "unlimitedStorage", "scripting", "activeTab"],
  host_permissions: matches,
  // Optional, asked one at a time: Hugging Face when the user downloads the model (given back right
  // after), and any site the user turns datacool on for from the panel (given back when turned off).
  optional_host_permissions: ["https://huggingface.co/*", "https://*.hf.co/*", "https://*/*", "http://*/*"],
  commands: { "protect-field": { suggested_key: { default: "Ctrl+Shift+E", mac: "Command+Shift+E" }, description: "__MSG_cmdProtect__" } },
  background: { service_worker: "background.js", type: "module" },
  content_scripts: [{ matches, js: ["content.js"], run_at: "document_start" }],
  side_panel: { default_path: "panel.html" },
  options_page: "options.html",
  icons: { 16: "icons/icon-16.png", 32: "icons/icon-32.png", 48: "icons/icon-48.png", 128: "icons/icon-128.png" },
  action: { default_title: "Datacool", default_icon: { 16: "icons/icon-16.png", 32: "icons/icon-32.png" } },
  // Network from extension pages: only the extension itself and, for the model download, Hugging
  // Face. WebAssembly is needed by ONNX Runtime.
  content_security_policy: { extension_pages: "script-src 'self' 'wasm-unsafe-eval'; object-src 'self'; connect-src 'self' https://huggingface.co https://*.hf.co" },
};
writeFileSync(`${out}/manifest.json`, JSON.stringify(manifest, null, 2));
console.log(`dist/ ${dev ? "(dév., banc local compris)" : ""}`);
