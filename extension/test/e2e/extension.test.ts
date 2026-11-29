/**
 * The built extension (dev build) loaded in Chromium, on a local page that imitates a chat site.
 * Checks what actually "leaves" (window.sent on the bench), not only what the UI shows.
 * Fictitious data only. Run: npm run e2e
 */
import { createServer, type Server } from "node:http";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { tmpdir } from "node:os";
import { mkdtempSync } from "node:fs";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { chromium, type BrowserContext, type Page, type Worker } from "playwright";

const DIST = resolve(import.meta.dirname, "../../dist");
const BENCH = readFileSync(resolve(import.meta.dirname, "bench.html"));
const PASS = "phrase secrète du banc";
const MESSAGE = "Point avec Hélène Marchetti (Nova Industrie) : budget 48 000 €, helene@nova.example.";

let server: Server;
let url: string;
let ctx: BrowserContext;
let sw: Worker;
let extId: string;

const sent = (p: Page) => p.evaluate(() => (window as unknown as { sent: string[] }).sent);

async function bench() {
  const p = await ctx.newPage();
  await p.goto(url);
  await p.waitForTimeout(300); // content script ready
  return p;
}

async function panelFor(p: Page) {
  const tabId = await sw.evaluate(async (u) => (await chrome.tabs.query({ url: `${u}*` })).at(-1)!.id!, url);
  const panel = await ctx.newPage();
  await panel.goto(`chrome-extension://${extId}/panel.html?tab=${tabId}`);
  await panel.bringToFront();
  await p.bringToFront();
  return panel;
}

async function type(p: Page, text: string) {
  await p.click("#composer");
  await p.keyboard.type(text);
}

const message = (panel: Page, m: unknown) => panel.evaluate((x) => chrome.runtime.sendMessage(x), m);

beforeAll(async () => {
  server = createServer((_req, res) => res.writeHead(200, { "content-type": "text/html; charset=utf-8" }).end(BENCH));
  await new Promise<void>((r) => server.listen(0, "127.0.0.1", r));
  url = `http://127.0.0.1:${(server.address() as { port: number }).port}/`;
  ctx = await chromium.launchPersistentContext(mkdtempSync(resolve(tmpdir(), "datacool-e2e-")), {
    channel: "chromium",
    headless: true,
    locale: "fr-FR", // the assertions read the French interface
    args: [`--disable-extensions-except=${DIST}`, `--load-extension=${DIST}`],
  });
  sw = ctx.serviceWorkers()[0] ?? (await ctx.waitForEvent("serviceworker"));
  extId = new URL(sw.url()).host;
}, 60_000);

afterAll(async () => {
  await ctx?.close();
  server?.close();
});

describe("Datacool extension on a chat-like page", () => {
  it("blocks while the vault does not exist", async () => {
    const p = await bench();
    await type(p, MESSAGE);
    await p.keyboard.press("Enter");
    await p.waitForTimeout(300);
    expect(await sent(p)).toEqual([]);
    await p.close();
  });

  it("creates the vault from the panel and stores the dictionary", async () => {
    const panel = await ctx.newPage();
    await panel.goto(`chrome-extension://${extId}/panel.html`);
    await panel.fill("#setup-pass", PASS);
    await panel.fill("#setup-pass2", PASS);
    await panel.click("#setup-go");
    await panel.waitForSelector("#ready:not([hidden])", { timeout: 15_000 });
    const r = await message(panel, { type: "panel:set-dictionary", terms: [{ category: "PER", term: "Hélène Marchetti" }, { category: "ORG", term: "Nova Industrie" }] });
    expect(r).toMatchObject({ ok: true, terms: 2 });
    for (const pg of ctx.pages()) if (pg.url().includes("options.html")) await pg.close();
    await panel.close();
  });

  it("without the panel open, review is impossible: nothing leaves", async () => {
    const p = await bench();
    await type(p, MESSAGE);
    await p.keyboard.press("Enter");
    await p.waitForTimeout(400);
    expect(await sent(p)).toEqual([]);
    await p.close();
  });

  it("reviews in the panel, sends only the protected version, restores the answer in the panel", async () => {
    const p = await bench();
    const panel = await panelFor(p);
    await type(p, MESSAGE);
    await p.keyboard.press("Enter");
    await panel.waitForSelector("#review:not([hidden])");
    const dets = await panel.locator("#r-dets li").allInnerTexts();
    expect(dets.join("\n")).toMatch(/Hélène Marchetti/);
    expect(dets.join("\n")).toMatch(/Nova Industrie/);
    expect(await panel.locator("#r-preview").innerText()).not.toMatch(/Hélène|Nova|helene@/);
    expect(await sent(p)).toEqual([]); // nothing before approval
    await panel.click("#r-send");
    await p.waitForFunction(() => (window as unknown as { sent: string[] }).sent.length === 1);
    const [out] = await sent(p);
    expect(out).not.toMatch(/Hélène|Nova|helene@/);
    expect(out).toContain("48 000 €");
    expect(out).toMatch(/\[\[PER_5[0-9A-F]{5}\]\]/);
    // The site's own page keeps the tokens (in-page restore is off by default)…
    await p.waitForTimeout(400);
    expect(await p.locator(".answer").last().innerText()).toMatch(/\[\[PER_5/);
    // …and the panel shows the answer in clear.
    await panel.click("#a-refresh");
    await panel.waitForFunction(() => document.getElementById("a-text")!.textContent!.includes("Hélène Marchetti"));
    expect(await panel.locator("#a-text").innerText()).toBe("Bien noté. Je prépare le point avec Hélène Marchetti et Nova Industrie.");
    await panel.close();
    await p.close();
  });

  it("links variants (initials, typo) to known names: same code, shown in the panel, can be separated", async () => {
    const p = await bench();
    const panel = await panelFor(p);
    await message(panel, { type: "panel:set-dictionary", terms: [{ category: "PER", term: "Hélène Marchetti" }, { category: "ORG", term: "Nova Industrie" }, { category: "PER", term: "Jean-Michel Bernard" }] });
    await panel.reload();
    await type(p, "Point avec Jean-Michel Bernard (Nova Industrie).");
    await p.keyboard.press("Enter");
    await panel.waitForSelector("#review:not([hidden])");
    await panel.click("#r-send");
    await p.waitForFunction(() => (window as unknown as { sent: string[] }).sent.length === 1);
    await type(p, "JM relance nova industires.");
    await p.keyboard.press("Enter");
    await panel.waitForSelector("#review:not([hidden])");
    expect(await panel.locator("#r-dets").innerText()).toMatch(/JM → Jean-Michel Bernard[\s\S]*initiales/);
    expect(await panel.locator("#r-dets").innerText()).toMatch(/nova industires → Nova Industrie[\s\S]*faute de frappe/);
    const preview = await panel.locator("#r-preview").innerText();
    const [first] = await sent(p);
    const codes = (t: string) => t.match(/\[\[(PER|ORG)_[0-9A-F]{6}\]\]/g)!.sort();
    expect(codes(preview)).toEqual(codes(first!)); // same codes as the full names
    // "JM is not him": separate, the code changes.
    await panel.locator("#r-dets li", { hasText: "JM" }).getByText("séparer").click();
    await panel.waitForFunction((old) => document.getElementById("r-preview")!.textContent !== old, preview);
    const per = (t: string) => t.match(/\[\[PER_[0-9A-F]{6}\]\]/)![0];
    expect(per(await panel.locator("#r-preview").innerText())).not.toBe(per(first!));
    await panel.click("#r-cancel");
    await panel.close();
    await p.close();
  });

  it("Pierre-Antoine and PA in one message share a code; the panel forgets the previous conversation's answer", async () => {
    const p = await bench();
    const panel = await panelFor(p);
    const dict = (await message(panel, { type: "panel:dictionary" })) as { category: string; term: string }[];
    await message(panel, { type: "panel:set-dictionary", terms: [...dict, { category: "PER", term: "Pierre-Antoine" }] });
    await type(p, "Pierre-Antoine est mon associé. Je ne sais pas comment dire à PA que je suis fier.");
    await p.keyboard.press("Enter");
    await panel.waitForSelector("#review:not([hidden])");
    const codes = (await panel.locator("#r-preview").innerText()).match(/\[\[PER_[0-9A-F]{6}\]\]/g)!;
    expect(codes).toHaveLength(2);
    expect(codes[0]).toBe(codes[1]);
    await panel.click("#r-send");
    await p.waitForTimeout(500);
    await panel.click("#a-refresh");
    await panel.waitForFunction(() => document.getElementById("a-text")!.textContent!.includes("Pierre-Antoine"));
    // Another conversation (new URL, no answer yet): the old answer must not stay on screen.
    await p.goto(`${url}?conversation=2`);
    await panel.waitForFunction(() => document.getElementById("a-text")!.textContent!.includes("Aucune réponse"), null, { timeout: 8000 });
    await panel.close();
    await p.close();
  });

  it("cancel in the panel: nothing leaves", async () => {
    const p = await bench();
    const panel = await panelFor(p);
    await type(p, "Relancer Hélène Marchetti demain.");
    await p.click("#send");
    await panel.waitForSelector("#review:not([hidden])");
    await panel.click("#r-cancel");
    await p.waitForTimeout(300);
    expect(await sent(p)).toEqual([]);
    await panel.close();
    await p.close();
  });

  it("site markup changed (input box not found): Enter is held back, nothing leaves", async () => {
    const p = await bench();
    const panel = await panelFor(p);
    // Simulates a site update: the input box no longer matches the known selector.
    await type(p, MESSAGE);
    await p.evaluate(() => (document.getElementById("composer")!.id = "renamed-composer"));
    await p.keyboard.press("Enter");
    await p.waitForTimeout(800);
    expect(await sent(p)).toEqual([]);
    await panel.close();
    await p.close();
  });

  it("a message with nothing to protect goes through unchanged, without review", async () => {
    const p = await bench();
    await type(p, "Bonjour, peux-tu reformuler ce paragraphe ?");
    await p.keyboard.press("Enter");
    await p.waitForFunction(() => (window as unknown as { sent: string[] }).sent.length === 1);
    expect(await sent(p)).toEqual(["Bonjour, peux-tu reformuler ce paragraphe ?"]);
    expect(await p.evaluate(() => !!document.querySelector("datacool-notice"))).toBe(true); // the user is told
    await p.close();
  });

  it("text written in the panel reaches the site only in protected form", async () => {
    const p = await bench();
    const panel = await panelFor(p);
    await panel.fill("#c-text", "Note pour Hélène Marchetti : appeler Nova Industrie.");
    await panel.click("#c-go");
    await panel.waitForSelector("#review:not([hidden])");
    await panel.click("#r-send");
    await p.waitForFunction(() => (window as unknown as { sent: string[] }).sent.length === 1);
    // First message of the conversation with codes: the one-time explanation for the AI follows it.
    const [first] = await sent(p);
    expect(first).toMatch(/^Note pour \[\[PER_5[0-9A-F]{5}\]\] : appeler \[\[ORG_5[0-9A-F]{5}\]\]\.\s+\(Note : les éléments entre doubles crochets/);
    expect(first).not.toMatch(/Hélène|Nova/);
    // Second message in the same conversation: no note again.
    await panel.fill("#c-text", "Relancer Hélène Marchetti demain.");
    await panel.click("#c-go");
    await panel.waitForSelector("#review:not([hidden])");
    await panel.click("#r-send");
    await p.waitForFunction(() => (window as unknown as { sent: string[] }).sent.length === 2);
    expect((await sent(p))[1]).toMatch(/^Relancer \[\[PER_5[0-9A-F]{5}\]\] demain\.$/);
    await panel.close();
    await p.close();
  });

  it("without review: protected version sent directly; in-page restore when turned on", async () => {
    const p = await bench();
    const panel = await panelFor(p);
    const s = await message(panel, { type: "panel:settings" });
    await message(panel, { type: "panel:set-settings", settings: { ...(s as object), review: false, restoreInPage: true } });
    await type(p, MESSAGE);
    await p.keyboard.press("Enter");
    await p.waitForFunction(() => (window as unknown as { sent: string[] }).sent.length === 1);
    expect((await sent(p))[0]).not.toMatch(/Hélène|Nova/);
    await p.waitForFunction(() => document.querySelector(".answer")?.textContent?.includes("Hélène Marchetti"), null, { timeout: 5000 });
    await message(panel, { type: "panel:set-settings", settings: s });
    await panel.close();
    await p.close();
  });

  it("holds back a pasted or dropped file", async () => {
    const p = await bench();
    await p.click("#composer");
    const prevented = await p.evaluate(() => {
      const make = () => {
        const dt = new DataTransfer();
        dt.items.add(new File(["x"], "Protocole_cession_v3.pdf", { type: "application/pdf" }));
        return dt;
      };
      const composer = document.getElementById("composer")!;
      const paste = new ClipboardEvent("paste", { clipboardData: make(), bubbles: true, cancelable: true });
      composer.dispatchEvent(paste);
      const drop = new DragEvent("drop", { dataTransfer: make(), bubbles: true, cancelable: true });
      composer.dispatchEvent(drop);
      return [paste.defaultPrevented, drop.defaultPrevented];
    });
    expect(prevented).toEqual([true, true]);
    await p.close();
  });

  it("locked vault: blocks; unlock with a wrong passphrase fails", async () => {
    const p = await bench();
    const panel = await panelFor(p);
    await message(panel, { type: "panel:lock" });
    await type(p, MESSAGE);
    await p.keyboard.press("Enter");
    await p.waitForTimeout(400);
    expect(await sent(p)).toEqual([]);
    expect(await message(panel, { type: "panel:unlock", passphrase: "mauvaise phrase secrète" })).toMatchObject({ error: "wrong_passphrase" });
    // Typed on the keyboard, as a person does (fill() would hide a swallowed key).
    await panel.reload();
    await panel.click("#unlock-pass");
    await panel.keyboard.type(PASS);
    expect(await panel.inputValue("#unlock-pass")).toBe(PASS);
    await panel.keyboard.press("Enter");
    await panel.waitForSelector("#ready:not([hidden])");
    await panel.close();
    await p.close();
  });


  it("an English-speaking browser gets the English interface", async () => {
    const en = await chromium.launchPersistentContext(mkdtempSync(resolve(tmpdir(), "datacool-en-")), {
      channel: "chromium",
      headless: true,
      locale: "en-US",
      args: [`--disable-extensions-except=${DIST}`, `--load-extension=${DIST}`, "--lang=en-US"],
    });
    const w = en.serviceWorkers()[0] ?? (await en.waitForEvent("serviceworker"));
    const panel = await en.newPage();
    await panel.goto(`chrome-extension://${new URL(w.url()).host}/panel.html`);
    await panel.waitForSelector("#setup:not([hidden])");
    expect(await panel.locator("#setup h1").innerText()).toBe("Choose a passphrase");
    expect(await panel.locator("#setup-go").innerText()).toBe("Create the vault");
    await en.close();
  });
});

