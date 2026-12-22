// ui-replicator capture runner (Playwright). Invoked by capture.py; do not call directly unless you know the args.
// node capture.mjs <config.json>
// config: { base, outDir, variants:[{id,src,width,height,platform}], actions:[{variant,name,steps:[...] }], shell:true }
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const cfg = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const require = createRequire(path.join(cfg.runtimeDir, "package.json"));
const { chromium } = require("playwright");

const MOBILE = { ios: { width: 390, height: 844, dpr: 3 }, android: { width: 412, height: 915, dpr: 2.625 } };

async function launch() {
  try { return await chromium.launch(); } catch (e) {
    try { return await chromium.launch({ channel: "chrome" }); } catch (e2) { throw e; }
  }
}

const browser = await launch();
const consoleLog = {};
fs.mkdirSync(cfg.outDir, { recursive: true });

async function open(id, url, vp, isMobile) {
  const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, deviceScaleFactor: vp.dpr || 1, hasTouch: !!isMobile, isMobile: !!isMobile });
  const page = await ctx.newPage();
  const errs = (consoleLog[id] = consoleLog[id] || []);
  page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") errs.push(`[${m.type()}] ${m.text()}`.slice(0, 400)); });
  page.on("pageerror", (e) => errs.push(`[pageerror] ${String(e).slice(0, 400)}`));
  page.on("requestfailed", (r) => errs.push(`[requestfailed] ${r.url()} ${r.failure()?.errorText || ""}`.slice(0, 300)));
  await page.goto(url, { waitUntil: "load", timeout: 30000 }).catch((e) => errs.push(`[goto] ${e.message}`));
  await page.waitForTimeout(cfg.settleMs ?? 1200);
  return { ctx, page };
}

for (const v of cfg.variants) {
  const mob = MOBILE[v.platform];
  const vp = mob ? mob : { width: v.width || 1280, height: v.height || 800 };
  const url = new URL(v.src, cfg.base + "/").href;
  const { ctx, page } = await open(v.id, url, vp, !!mob);
  await page.screenshot({ path: path.join(cfg.outDir, `${v.id}.png`), fullPage: false });
  const unhandled = await page.evaluate(() => window.__UI_MOCK_UNHANDLED__ || []).catch(() => []);
  if (unhandled.length) consoleLog[v.id].push(`[mock-unhandled] ${unhandled.join(", ")}`);
  for (const sc of v.scenarios || []) {
    const u = new URL(url); u.searchParams.set("scenario", sc);
    await page.goto(u.href, { waitUntil: "load" }).catch(() => {});
    await page.waitForTimeout(cfg.settleMs ?? 1200);
    await page.screenshot({ path: path.join(cfg.outDir, `${v.id}--${sc}.png`) });
  }
  // scripted interaction states (hover / click / keys) for this variant
  for (const a of (cfg.actions || []).filter((x) => x.variant === v.id)) {
    await page.goto(url, { waitUntil: "load" }).catch(() => {});
    await page.waitForTimeout(cfg.settleMs ?? 1200);
    try {
      for (const s of a.steps) {
        if (s.hover) await page.hover(s.hover, { timeout: 4000 });
        if (s.click) await page.click(s.click, { timeout: 4000 });
        if (s.rightClick) await page.click(s.rightClick, { button: "right", timeout: 4000 });
        if (s.dblclick) await page.dblclick(s.dblclick, { timeout: 4000 });
        if (s.focus) await page.focus(s.focus, { timeout: 4000 });
        if (s.press) await page.keyboard.press(s.press);
        if (s.type) await page.keyboard.type(s.type);
        if (s.mouse) await page.mouse.move(s.mouse[0], s.mouse[1]);
        if (s.wait) await page.waitForTimeout(s.wait);
        if (s.eval) await page.evaluate(s.eval);
      }
      await page.waitForTimeout(400);
      await page.screenshot({ path: path.join(cfg.outDir, `${v.id}--${a.name}.png`) });
    } catch (e) {
      consoleLog[v.id].push(`[action ${a.name}] ${e.message.split("\n")[0]}`);
    }
  }
  await ctx.close();
}

if (cfg.shell) {
  for (const v of cfg.variants) {
    const { ctx, page } = await open(`shell:${v.id}`, `${cfg.base}/index.html?v=${encodeURIComponent(v.id)}`, { width: 1440, height: 960 });
    await page.screenshot({ path: path.join(cfg.outDir, `shell--${v.id}.png`) });
    await ctx.close();
  }
}

await browser.close();
fs.writeFileSync(path.join(cfg.outDir, "console.json"), JSON.stringify(consoleLog, null, 2));
const bad = Object.entries(consoleLog).filter(([, l]) => l.some((x) => /^\[(error|pageerror|goto)/.test(x)));
console.log(`[ok] screenshots -> ${cfg.outDir}; variants with errors: ${bad.map(([k]) => k).join(", ") || "none"}`);
