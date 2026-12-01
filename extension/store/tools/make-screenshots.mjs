/**
 * Chrome Web Store screenshots (1280×800), in French and English, from the real extension running
 * in Chromium on two neutral local pages (tools/chat.html, tools/crm.html). Fictitious data only.
 *
 *   npm run build   (release build in dist/)
 *   DATACOOL_GLINER_FP16=/path/to/model_fp16.onnx node store/tools/make-screenshots.mjs
 *
 * The release build is copied to a temporary folder and its manifest is widened to the two local
 * pages, as the dev build does. Two strings are changed in that copy: the label the panel shows for
 * the local pages (the dev build says "Banc de test"; on a real site the panel shows the site's
 * name), and the chat page is counted with Claude, ChatGPT and Gemini, so the panel shows it the
 * way it shows those three sites.
 * Output: store/screenshots/<lang>/0N-*.png.
 */
import { createServer } from "node:http";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { resolve } from "node:path";
import { chromium } from "playwright";

const HERE = import.meta.dirname;
const DIST = resolve(HERE, "../../dist");
const OUT = resolve(HERE, "../screenshots");
const MODEL = process.env.DATACOOL_GLINER_FP16;
if (!MODEL || !existsSync(MODEL)) throw new Error("DATACOOL_GLINER_FP16 must point to model_fp16.onnx");

// ---- Extension copy that also runs on the two local pages ----
const ext = mkdtempSync(resolve(tmpdir(), "datacool-store-ext-"));
cpSync(DIST, ext, { recursive: true });
const manifest = JSON.parse(readFileSync(`${ext}/manifest.json`, "utf8"));
// The CRM page is served as suivi-clients.localhost (Chromium sends *.localhost to this machine).
// Its access is granted as if the user had clicked "Turn on for this site".
const CRM_HOST = "suivi-clients.localhost";
manifest.host_permissions.push("http://127.0.0.1/*", `http://${CRM_HOST}/*`, `https://${CRM_HOST}/*`);
manifest.content_scripts[0].matches.push("http://127.0.0.1/*", `http://${CRM_HOST}/*`);
writeFileSync(`${ext}/manifest.json`, JSON.stringify(manifest, null, 2));
const panelJs = readFileSync(`${ext}/panel.js`, "utf8");
const relabelled = panelJs.replace(/"127\.0\.0\.1":\s*"Banc de test"/, '"127.0.0.1":"Assistant"');
if (relabelled === panelJs) throw new Error("panel.js: local page labels not found");
writeFileSync(`${ext}/panel.js`, relabelled);
// The chat page stands in for Claude, ChatGPT or Gemini: the panel treats it as one of them (no
// "Turn on for this site" box), as it does on the real sites.
const bgJs = readFileSync(`${ext}/background.js`, "utf8");
const builtin = bgJs.replace('["claude.ai", "chatgpt.com", "gemini.google.com"]', '["claude.ai", "chatgpt.com", "gemini.google.com", "127.0.0.1"]');
if (builtin === bgJs) throw new Error("background.js: built-in site list not found");
writeFileSync(`${ext}/background.js`, builtin);

// ---- Local pages ----
const pages = { "/chat": readFileSync(`${HERE}/chat.html`), "/crm": readFileSync(`${HERE}/crm.html`) };
const server = createServer((req, res) => {
  const body = pages[new URL(req.url, "http://x").pathname];
  res.writeHead(body ? 200 : 404, { "content-type": "text/html; charset=utf-8" }).end(body ?? "");
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const port = server.address().port;
const CHAT = `http://127.0.0.1:${port}/chat`;
const CRM = `http://${CRM_HOST}:${port}/crm`;

const ctx = await chromium.launchPersistentContext(mkdtempSync(resolve(tmpdir(), "datacool-store-")), {
  channel: "chromium",
  headless: true,
  deviceScaleFactor: 2,
  args: [`--disable-extensions-except=${ext}`, `--load-extension=${ext}`, "--enable-unsafe-webgpu"],
});
const sw = ctx.serviceWorkers()[0] ?? (await ctx.waitForEvent("serviceworker"));
const extId = new URL(sw.url()).host;
const panelUrl = (q = "") => `chrome-extension://${extId}/panel.html${q}`;
const send = (page, m) => page.evaluate((x) => chrome.runtime.sendMessage(x), m);

// ---- Vault, dictionary, model ----
const setup = await ctx.newPage();
await setup.goto(panelUrl());
await setup.fill("#setup-pass", "phrase de démonstration fictive");
await setup.fill("#setup-pass2", "phrase de démonstration fictive");
await setup.click("#setup-go");
await setup.waitForSelector("#ready:not([hidden])", { timeout: 20_000 });
// Creating the vault opens the settings on "Name detection"; open them if that tab is not there.
await setup.waitForTimeout(1500);
for (const p of ctx.pages()) if (p.url().includes("options.html")) await p.close();
const options = await ctx.newPage();
await options.goto(`chrome-extension://${extId}/options.html#ner`);
await options.waitForSelector("#ner-section");
await options.setInputFiles("#ner-file", MODEL);
for (let i = 0; i < 240; i++) {
  const st = await send(setup, { type: "panel:status" });
  if (st.ner?.installed && st.ner?.enabled) break;
  await setup.waitForTimeout(1000);
}
await options.close();
await send(setup, { type: "panel:set-dictionary", terms: [{ category: "PER", term: "Claire Martin" }, { category: "ORG", term: "Nova Industrie" }, { category: "PRJ", term: "Horizon" }] });
const ner = await send(setup, { type: "panel:ner-load" });
console.log("modèle :", ner.ok ? ner.backend : "indisponible");

const TEXT = {
  fr: {
    chat: "Prépare un mail pour Claire Martin (Nova Industrie) : le budget du projet Horizon est validé. Elle est joignable au 06 39 98 12 34 ou à claire.martin@nova-industrie.example.",
    crm: "Rendez-vous avec Claire Martin et Julien Moreau chez Nova Industrie. Le projet Horizon démarre en avril ; Julien envoie le planning à j.moreau@nova-industrie.example.",
  },
  en: {
    chat: "Draft an e-mail to Claire Martin (Nova Industrie): the Horizon project budget is approved. She can be reached on 06 39 98 12 34 or at claire.martin@nova-industrie.example.",
    crm: "Meeting with Claire Martin and Julien Moreau at Nova Industrie. The Horizon project starts in April; Julien will send the schedule to j.moreau@nova-industrie.example.",
  },
};

async function tabOf(url) {
  return sw.evaluate(async (u) => (await chrome.tabs.query({ url: `${u}*` })).at(-1).id, url);
}

/** Site page on the left (880 px), panel on the right (400 px), as Chrome shows a side panel. */
async function compose(file, site, panel) {
  const a = (await site.screenshot()).toString("base64");
  const b = (await panel.screenshot()).toString("base64");
  const shot = await ctx.newPage();
  await shot.setViewportSize({ width: 1280, height: 800 });
  await shot.setContent(`<body style="margin:0;display:flex;width:1280px;height:800px;overflow:hidden;background:#fff">
    <img src="data:image/png;base64,${a}" style="width:879px;height:800px;display:block">
    <div style="width:1px;background:#c9cfcb"></div>
    <img src="data:image/png;base64,${b}" style="width:400px;height:800px;display:block"></body>`);
  await shot.screenshot({ path: file, scale: "css" });
  await shot.close();
}

for (const lang of ["fr", "en"]) {
  const dir = `${OUT}/${lang}`;
  mkdirSync(dir, { recursive: true });
  const settings = await send(setup, { type: "panel:settings" });
  await send(setup, { type: "panel:set-settings", settings: { ...settings, lang, llmNote: false, customSites: [CRM_HOST] } });

  // 1. Review before sending, 2. the answer with the real names.
  const chat = await ctx.newPage();
  await chat.setViewportSize({ width: 880, height: 800 });
  await chat.goto(`${CHAT}?lang=${lang}`);
  await chat.waitForTimeout(500);
  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 400, height: 800 });
  await panel.goto(panelUrl(`?tab=${await tabOf(CHAT)}`));
  await panel.waitForSelector("#ready:not([hidden])");
  await chat.bringToFront();
  await chat.click("#composer");
  await chat.keyboard.insertText(TEXT[lang].chat);
  await chat.keyboard.press("Enter");
  await panel.waitForSelector("#review:not([hidden])", { timeout: 60_000 });
  await chat.waitForTimeout(400);
  await compose(`${dir}/01-review.png`, chat, panel);

  await panel.click("#r-send");
  await chat.waitForFunction(() => window.sent.length === 1);
  await chat.waitForTimeout(1500);
  await panel.waitForFunction(() => document.getElementById("a-text").textContent.includes("Claire Martin"), null, { timeout: 15_000 });
  await panel.evaluate(() => scrollTo(0, document.body.scrollHeight));
  await compose(`${dir}/02-answer.png`, chat, panel);
  await chat.close();
  await panel.close();

  // 3. Any other site turned on: the "Protect" button on a field.
  const crm = await ctx.newPage();
  await crm.setViewportSize({ width: 880, height: 800 });
  await crm.goto(`${CRM}?lang=${lang}`);
  await crm.waitForTimeout(500);
  const panel2 = await ctx.newPage();
  await panel2.setViewportSize({ width: 400, height: 800 });
  await panel2.goto(panelUrl(`?tab=${await tabOf(CRM)}`));
  await panel2.waitForSelector("#ready:not([hidden])");
  await crm.bringToFront();
  await crm.click("#notes");
  await crm.keyboard.insertText(TEXT[lang].crm);
  await crm.waitForTimeout(300);
  const box = await crm.locator("#notes").boundingBox();
  await crm.mouse.click(box.x + box.width - 40, box.y + box.height - 16);
  await panel2.waitForSelector("#review:not([hidden])", { timeout: 60_000 });
  await crm.click("#notes"); // keep the field focused so the button stays in view
  await crm.waitForTimeout(300);
  await compose(`${dir}/03-any-site.png`, crm, panel2);
  await panel2.click("#r-cancel");
  await crm.close();
  await panel2.close();

  // 4. Settings: name detection and dictionary.
  const opt = await ctx.newPage();
  await opt.setViewportSize({ width: 1280, height: 800 });
  await opt.goto(`chrome-extension://${extId}/options.html#ner`);
  await opt.waitForSelector("#ner-section");
  await opt.waitForTimeout(800);
  await opt.evaluate(() => scrollBy(0, -60));
  await opt.waitForTimeout(200);
  await opt.screenshot({ path: `${dir}/04-settings.png`, scale: "css" });
  await opt.close();
  console.log(lang, "ok");
}

await ctx.close();
server.close();
