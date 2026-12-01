/**
 * Chrome Web Store icon: 128×128 PNG, the 96×96 artwork of static/icons/icon-128.svg centred
 * with 16 px of transparent padding, as the store image guidelines ask.
 *   node store/tools/make-store-icon.mjs   →  store/promo/store-icon-128.png
 */
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium } from "playwright";

const HERE = import.meta.dirname;
const svg = readFileSync(resolve(HERE, "../../static/icons/icon-128.svg"), "utf8");
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 128, height: 128 } });
await page.setContent(`<body style="margin:0;background:transparent">
  <img src="data:image/svg+xml;base64,${Buffer.from(svg).toString("base64")}"
       style="position:absolute;left:16px;top:16px;width:96px;height:96px"></body>`);
await page.screenshot({ path: resolve(HERE, "../promo/store-icon-128.png"), omitBackground: true });
await browser.close();
