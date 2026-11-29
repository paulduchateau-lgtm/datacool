/**
 * The real GLiNER model in the built extension, on names that are NOT in the dictionary.
 * Needs the FP16 weights on disk: DATACOOL_GLINER_FP16=/path/to/model_fp16.onnx npm run e2e
 * (skipped otherwise). Fictitious data only.
 */
import { createServer, type Server } from "node:http";
import { existsSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { resolve } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { chromium, type BrowserContext, type Page, type Worker } from "playwright";

const MODEL = process.env.DATACOOL_GLINER_FP16 ?? "";
const DIST = resolve(import.meta.dirname, "../../dist");
const BENCH = readFileSync(resolve(import.meta.dirname, "bench.html"));
const PASS = "phrase secrète du banc";

let server: Server;
let url: string;
let ctx: BrowserContext;
let sw: Worker;
let extId: string;
const sent = (p: Page) => p.evaluate(() => (window as unknown as { sent: string[] }).sent);

describe.skipIf(!existsSync(MODEL))("name detection with the real model", () => {
  beforeAll(async () => {
    server = createServer((_q, r) => r.writeHead(200, { "content-type": "text/html; charset=utf-8" }).end(BENCH));
    await new Promise<void>((r) => server.listen(0, "127.0.0.1", r));
    url = `http://127.0.0.1:${(server.address() as { port: number }).port}/`;
    ctx = await chromium.launchPersistentContext(mkdtempSync(resolve(tmpdir(), "datacool-ner-")), {
      channel: "chromium",
      headless: true,
      locale: "fr-FR", // the assertions read the French interface
      args: [`--disable-extensions-except=${DIST}`, `--load-extension=${DIST}`, "--enable-unsafe-webgpu"],
    });
    sw = ctx.serviceWorkers()[0] ?? (await ctx.waitForEvent("serviceworker"));
    extId = new URL(sw.url()).host;
  }, 60_000);

  afterAll(async () => {
    await ctx?.close();
    server?.close();
  });

  it("installs the model from a file (size and SHA-256 checked) and turns detection on", async () => {
    const panel = await ctx.newPage();
    await panel.goto(`chrome-extension://${extId}/panel.html`);
    await panel.fill("#setup-pass", PASS);
    await panel.fill("#setup-pass2", PASS);
    await panel.click("#setup-go");
    const options = await ctx.waitForEvent("page", { predicate: (p) => p.url().includes("options.html") });
    await options.waitForSelector("#ner-section");
    await options.setInputFiles("#ner-file", MODEL);
    await options.waitForFunction(() => document.getElementById("ner-progress")!.textContent!.includes("installé"), null, { timeout: 180_000 });
    const st = (await panel.evaluate(() => chrome.runtime.sendMessage({ type: "panel:status" }))) as { ner: { enabled: boolean; installed: boolean } };
    expect(st.ner).toMatchObject({ enabled: true, installed: true });
    await options.close();
    await panel.close();
  }, 240_000);

  it("finds people and companies absent from the dictionary; nothing in clear leaves", async () => {
    const p = await ctx.newPage();
    await p.goto(url);
    await p.waitForTimeout(300);
    const tabId = await sw.evaluate(async (u) => (await chrome.tabs.query({ url: `${u}*` })).at(-1)!.id!, url);
    const panel = await ctx.newPage();
    await panel.goto(`chrome-extension://${extId}/panel.html?tab=${tabId}`);
    await p.bringToFront();
    // Dictionary is empty: everything below must come from the model.
    const text = "Bonjour Siobhan, je te transfère la réponse de Wojciech Kowalczyk sur le litige avec la Brasserie des Trois Lacs.";
    await p.click("#composer");
    await p.keyboard.type(text);
    const t0 = Date.now();
    await p.keyboard.press("Enter");
    await panel.waitForSelector("#review:not([hidden])", { timeout: 120_000 });
    const firstMs = Date.now() - t0;
    const dets = (await panel.locator("#r-dets li").allInnerTexts()).join("\n");
    console.log(`[ner] premier envoi (chargement compris) : ${firstMs} ms ; détections :\n${dets}`);
    await panel.click("#r-send");
    await p.waitForFunction(() => (window as unknown as { sent: string[] }).sent.length === 1);
    const [out] = await sent(p);
    console.log(`[ner] parti : ${out}`);
    expect(out).not.toMatch(/Kowalczyk|Wojciech/);
    expect(out).not.toMatch(/Brasserie des Trois Lacs/);
    expect(out).toMatch(/\[\[PER_5[0-9A-F]{5}\]\]/);
    const backend = await panel.evaluate(() => chrome.runtime.sendMessage({ type: "panel:ner-status" }));
    console.log(`[ner] moteur : ${JSON.stringify(backend)}`);
    await panel.close();
    await p.close();
  }, 180_000);

  it("second message: fast, model already loaded", async () => {
    const p = await ctx.newPage();
    await p.goto(url);
    await p.waitForTimeout(300);
    const tabId = await sw.evaluate(async (u) => (await chrome.tabs.query({ url: `${u}*` })).at(-1)!.id!, url);
    const panel = await ctx.newPage();
    await panel.goto(`chrome-extension://${extId}/panel.html?tab=${tabId}`);
    await p.bringToFront();
    await p.click("#composer");
    await p.keyboard.type("Rappeler Ngozi Adeyemi de Harmonia Prévoyance avant vendredi.");
    const t0 = Date.now();
    await p.keyboard.press("Enter");
    await panel.waitForSelector("#review:not([hidden])", { timeout: 30_000 });
    console.log(`[ner] second envoi : ${Date.now() - t0} ms ; ${(await panel.locator("#r-preview").innerText()).replace(/\s+/g, " ")}`);
    expect(await panel.locator("#r-preview").innerText()).not.toMatch(/Ngozi|Adeyemi/);
    await panel.click("#r-cancel");
    await panel.close();
    await p.close();
  }, 60_000);
});
