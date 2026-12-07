import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-upload");
const page = (await task.pages())[0];
console.log("URL=" + (await page.url()));

const btn = await page.evaluate(() => {
  const el = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .find((e) => (e.textContent || "").replace(/\s/g, "") === "上传文件");
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
console.log("BTN=" + JSON.stringify(btn));
if (btn) {
  await page.mouse.click(btn.x, btn.y);
  await page.waitForTimeout(12000);
}
console.log("AFTER=" + (await page.url()));
const txt = await page.evaluate(() => document.body.innerText.split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 20));
console.log("TEXT=" + JSON.stringify(txt));
await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-uploaded.png` });
await task.finish({ keep: [] });
