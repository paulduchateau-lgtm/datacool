/** Renders the PNG icons from the brand SVGs (Paper « Chill llm » > 07 — Data cooler). Run: node scripts/icons.mjs */
import { readFileSync } from "node:fs";
import { chromium } from "playwright";
const browser = await chromium.launch({ channel: "chromium" });
for (const size of [16, 32, 48, 128]) {
  // A fresh page per size, the SVG as an <img> at its exact pixel size.
  const page = await browser.newPage({ viewport: { width: size, height: size }, deviceScaleFactor: 1 });
  const data = Buffer.from(readFileSync(`static/icons/icon-${size}.svg`)).toString("base64");
  await page.setContent(`<html><body style="margin:0;background:transparent"><img src="data:image/svg+xml;base64,${data}" width="${size}" height="${size}" style="display:block"></body></html>`);
  await page.waitForFunction(() => document.querySelector("img").complete);
  await page.screenshot({ path: `static/icons/icon-${size}.png`, omitBackground: true });
  await page.close();
}
await browser.close();
console.log("icônes générées");
