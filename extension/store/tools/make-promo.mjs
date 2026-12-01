/**
 * Small promo tile for the Chrome Web Store (440×280). Promo images are not localised by the store:
 * no sentence, only the logo and a fictitious name turned into a code.
 *   node store/tools/make-promo.mjs   (from extension/)
 * The wordmark in brand/logo.svg is drawn from the Relieve typeface: see CHECKLIST.md (licence).
 */
import { mkdirSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium } from "playwright";

const HERE = import.meta.dirname;
const logo = readFileSync(resolve(HERE, "../../static/brand/logo.svg")).toString("base64");
const out = resolve(HERE, "../promo");
mkdirSync(out, { recursive: true });

const html = `<body style="margin:0;width:440px;height:280px;overflow:hidden;background:#FFD23F;font-family:-apple-system,'Segoe UI',system-ui,sans-serif">
  <div style="position:absolute;inset:14px;border:3px solid #111;border-radius:18px;background:#FFD23F"></div>
  <img src="data:image/svg+xml;base64,${logo}" style="position:absolute;left:95px;top:46px;width:250px">
  <div style="position:absolute;left:0;right:0;top:158px;display:flex;justify-content:center;align-items:center;gap:12px">
    <span style="background:#fff;border:3px solid #111;border-radius:999px;padding:7px 14px;font-weight:700;font-size:17px;box-shadow:4px 4px 0 #FF8FB1">Claire Martin</span>
    <span style="font-size:24px;font-weight:700">→</span>
    <span style="background:#111;color:#fff;border:3px solid #111;border-radius:999px;padding:7px 14px;font:700 17px ui-monospace,'SF Mono',Menlo,monospace;box-shadow:4px 4px 0 #00A6D6">[[PER_5A1B2C]]</span>
  </div>
</body>`;

const browser = await chromium.launch({ channel: "chromium" });
const page = await browser.newPage({ viewport: { width: 440, height: 280 }, deviceScaleFactor: 1 });
await page.setContent(html);
await page.waitForFunction(() => document.querySelector("img").complete);
await page.screenshot({ path: `${out}/small-tile-440x280.png` });
await browser.close();
console.log("promo/small-tile-440x280.png");
