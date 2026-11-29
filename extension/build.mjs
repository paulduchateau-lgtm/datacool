/**
 * Builds the unpacked extension into dist/. `--dev` adds the local test bench (localhost) to the
 * sites the extension runs on; the normal build only targets Claude, ChatGPT and Gemini.
 */
import { build } from "esbuild";
import { cpSync, mkdirSync, rmSync, writeFileSync } from "node:fs";

const dev = process.argv.includes("--dev");
const out = "dist";
rmSync(out, { recursive: true, force: true });
mkdirSync(out);

const sites = ["https://claude.ai/*", "https://chatgpt.com/*", "https://gemini.google.com/*"];
const bench = ["http://localhost/*", "http://127.0.0.1/*"];
const matches = dev ? [...sites, ...bench] : sites;

const common = { bundle: true, target: "chrome116", legalComments: "none", logLevel: "warning" };
await build({ ...common, entryPoints: { background: "src/background.ts", panel: "src/panel/panel.ts", options: "src/options/options.ts" }, outdir: out, format: "esm" });
await build({ ...common, entryPoints: { content: "src/content/index.ts" }, outdir: out, format: "iife" });

for (const f of ["panel.html", "options.html", "ui.css"]) cpSync(`static/${f}`, `${out}/${f}`);
cpSync("../lite/LICENSE", `${out}/LICENSE`);

const manifest = {
  manifest_version: 3,
  name: dev ? "Datacool (dév.)" : "Datacool",
  version: "0.1.0",
  description: "Pseudonymise vos messages avant Claude, ChatGPT et Gemini, et remet les vrais noms dans un panneau local.",
  minimum_chrome_version: "116",
  permissions: ["storage", "sidePanel"],
  host_permissions: matches,
  background: { service_worker: "background.js", type: "module" },
  content_scripts: [{ matches, js: ["content.js"], run_at: "document_start" }],
  side_panel: { default_path: "panel.html" },
  options_page: "options.html",
  action: { default_title: "Datacool" },
  // No network from extension pages or the service worker, whatever the code tries.
  content_security_policy: { extension_pages: "script-src 'self'; object-src 'self'; connect-src 'none'" },
};
writeFileSync(`${out}/manifest.json`, JSON.stringify(manifest, null, 2));
console.log(`dist/ ${dev ? "(dév., banc local compris)" : ""}`);
