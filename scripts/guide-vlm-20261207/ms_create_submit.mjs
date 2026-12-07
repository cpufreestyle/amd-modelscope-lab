import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-fill");
const page = (await task.pages())[0];
console.log("URL=" + (await page.url()));

const btn = await page.evaluate(() => {
  const cands = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .map((e) => {
      const r = e.getBoundingClientRect();
      return { t: (e.textContent || "").trim(), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
    })
    .filter((b) => /创\s*建|提交|确定/.test(b.t));
  return cands;
});
console.log("BTNS=" + JSON.stringify(btn));
if (!btn.length) {
  await task.finish({ keep: [] });
  process.exit(0);
}
const target = btn.find((b) => b.t.replace(/\s/g, "") === "创建") || btn[0];
await page.mouse.click(target.x, target.y);
await page.waitForTimeout(6000);
console.log("AFTER_URL=" + (await page.url()));

const msg = await page.evaluate(() => document.body.innerText.split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 12));
console.log("PAGE=" + JSON.stringify(msg));
await page.screenshot({
  path: `${__ROOT}/outputs/guide-vlm-20261207/ms-create-done.png`,
});
await task.finish({ keep: [] });
