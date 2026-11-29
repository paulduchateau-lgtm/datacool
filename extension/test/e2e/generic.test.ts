/**
 * Any site (here a plain page on localhost, which the dev build covers without an adapter):
 * "Protéger" button on the field being typed in, keyboard shortcut, review in the panel,
 * the user sends with the site's own button, the answer is read back from the selection.
 */
import { createServer, type Server } from "node:http";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { resolve } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { chromium, type BrowserContext, type Page, type Worker } from "playwright";

const DIST = resolve(import.meta.dirname, "../../dist");
const PAGE = readFileSync(resolve(import.meta.dirname, "generic.html"));
let server: Server;
let url: string;
let ctx: BrowserContext;
let sw: Worker;
let extId: string;
let page: Page;
let panel: Page;

beforeAll(async () => {
  server = createServer((_q, r) => r.writeHead(200, { "content-type": "text/html; charset=utf-8" }).end(PAGE));
  await new Promise<void>((r) => server.listen(0, "localhost", r));
  url = `http://localhost:${(server.address() as { port: number }).port}/`;
  ctx = await chromium.launchPersistentContext(mkdtempSync(resolve(tmpdir(), "datacool-generic-")), {
    channel: "chromium",
    headless: true,
    locale: "fr-FR",
    args: [`--disable-extensions-except=${DIST}`, `--load-extension=${DIST}`],
  });
  sw = ctx.serviceWorkers()[0] ?? (await ctx.waitForEvent("serviceworker"));
  extId = new URL(sw.url()).host;
  const setup = await ctx.newPage();
  await setup.goto(`chrome-extension://${extId}/panel.html`);
  await setup.fill("#setup-pass", "phrase secrète du banc");
  await setup.fill("#setup-pass2", "phrase secrète du banc");
  await setup.click("#setup-go");
  await setup.waitForSelector("#ready:not([hidden])", { timeout: 15_000 });
  await setup.evaluate(() => chrome.runtime.sendMessage({ type: "panel:set-dictionary", terms: [{ category: "PER", term: "Hélène Marchetti" }, { category: "ORG", term: "Nova Industrie" }] }));
  for (const p of ctx.pages()) if (p.url().includes("options.html")) await p.close();
  await setup.close();
  page = await ctx.newPage();
  await page.goto(url);
  await page.waitForTimeout(400);
  const tabId = await sw.evaluate(async (u) => (await chrome.tabs.query({ url: `${u}*` })).at(-1)!.id!, url);
  panel = await ctx.newPage();
  await panel.goto(`chrome-extension://${extId}/panel.html?tab=${tabId}`);
  await page.bringToFront();
}, 60_000);

afterAll(async () => {
  await ctx?.close();
  server?.close();
});

describe("datacool on any input field", () => {
  it("a button follows the text field; protecting it after review puts the codes in the field; the site's own button sends", async () => {
    await page.click("#notes");
    await page.keyboard.type("Point avec Hélène Marchetti chez Nova Industrie, mardi.");
    expect(await page.evaluate(() => !!document.querySelector("datacool-field"))).toBe(true);
    const box = (await page.locator("#notes").boundingBox())!;
    await page.mouse.click(box.x + box.width - 40, box.y + box.height - 16); // the button sits in the field's bottom right corner
    await panel.waitForSelector("#review:not([hidden])");
    expect(await panel.locator("#r-dest").innerText()).toContain("champ de saisie");
    expect(await page.locator("#notes").inputValue()).toContain("Hélène"); // nothing replaced before approval
    await panel.click("#r-send");
    await page.waitForFunction(() => !(document.getElementById("notes") as HTMLTextAreaElement).value.includes("Hélène"));
    const v = await page.locator("#notes").inputValue();
    expect(v).toMatch(/^Point avec \[\[PER_5[0-9A-F]{5}\]\] chez \[\[ORG_5[0-9A-F]{5}\]\], mardi\.$/);
    expect(await page.evaluate(() => (window as unknown as { sent: string[] }).sent)).toEqual([]); // datacool does not send
    await page.click("#save");
    expect((await page.evaluate(() => (window as unknown as { sent: string[] }).sent))[0]).toBe(v);
  });

  it("the keyboard shortcut protects a rich editor", async () => {
    await page.click("#rich");
    await page.keyboard.type("Relancer Hélène Marchetti.");
    await sw.evaluate(async (u) => {
      const [tab] = await chrome.tabs.query({ url: `${u}*` });
      await chrome.tabs.sendMessage(tab!.id!, { type: "page:protect-active" }); // what the shortcut sends
    }, url);
    await panel.waitForSelector("#review:not([hidden])");
    await panel.click("#r-send");
    await page.waitForFunction(() => !document.getElementById("rich")!.textContent!.includes("Hélène"));
    expect(await page.locator("#rich").innerText()).toMatch(/^Relancer \[\[PER_5[0-9A-F]{5}\]\]\.$/);
  });

  it("an answer selected in the page is read in clear in the panel", async () => {
    await page.evaluate(() => {
      const r = document.createRange();
      r.selectNodeContents(document.getElementById("answer")!);
      getSelection()!.removeAllRanges();
      getSelection()!.addRange(r);
    });
    await panel.click("#a-selection");
    await panel.waitForFunction(() => document.getElementById("a-text")!.textContent!.includes("Hélène Marchetti"));
    expect(await panel.locator("#a-text").innerText()).toBe("Compte rendu : Point avec Hélène Marchetti chez Nova Industrie, mardi.");
  });

  it("password fields get no button", async () => {
    await page.click("#pw");
    await page.waitForTimeout(300);
    const shown = await page.evaluate(() => {
      const el = document.getElementById("pw")!.getBoundingClientRect();
      const hit = document.elementFromPoint(el.right - 20, el.bottom - 12);
      return hit?.tagName.toLowerCase();
    });
    expect(shown).not.toBe("datacool-field");
  });

  it("on a site the extension cannot reach yet, the panel says to click the datacool icon (not 'browser page')", async () => {
    const port = (server.address() as { port: number }).port;
    const other = await ctx.newPage();
    await other.goto(`http://site.localhost:${port}/`); // *.localhost is not in the dev build's sites
    const tabId = await sw.evaluate(async () => (await chrome.tabs.query({})).find((t) => t.url === undefined || t.url.includes("site.localhost"))?.id ?? -1);
    const p2 = await ctx.newPage();
    await p2.goto(`chrome-extension://${extId}/panel.html?tab=${tabId}`);
    await p2.waitForSelector("#site:not([hidden])");
    expect(await p2.locator("#site-text").innerText()).toContain("cliquez sur l'icône datacool");
    expect(await p2.locator("#site-toggle").isHidden()).toBe(true);
    await p2.close();
    await other.close();
  });
});

