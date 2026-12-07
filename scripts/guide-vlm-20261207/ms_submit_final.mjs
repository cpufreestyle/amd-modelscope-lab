import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-upfinal");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets/Michaelqiu/blind-guide-vlm-eval/files", {
  waitUntil: "domcontentloaded",
});
await page.waitForTimeout(5000);

await page.mouse.click(1169, 318);
await page.waitForTimeout(1200);
await page.mouse.click(1170, 357);
await page.waitForTimeout(2500);

const inputs = await page.evaluate(() =>
  [...document.querySelectorAll("input[type=file]")].map((e, i) => {
    e.setAttribute("data-up", String(i));
    return { i, multiple: e.multiple };
  }),
);
const idx = inputs.find((x) => x.multiple)?.i ?? 0;
const fs = await import("node:fs");
const path = await import("node:path");
const SRC = `${__ROOT}/outputs/guide-vlm-20261207`;
const files = fs
  .readdirSync(SRC)
  .filter((f) => !/\.png$/.test(f) && fs.statSync(path.join(SRC, f)).isFile())
  .map((f) => path.join(SRC, f));
await page.setInputFiles(`input[data-up="${idx}"]`, files);
await page.waitForTimeout(6000);

const ta = await page.evaluate(() => {
  const el = [...document.querySelectorAll("textarea")].filter((e) => e.getClientRects().length)[0];
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
await page.mouse.click(ta.x, ta.y);
await page.keyboard.press("Control+A");
await page.keyboard.type("add three-round eval results", { delay: 3 });
await page.waitForTimeout(500);

// 弹窗底部按钮：取 y 最大的"上传文件"
const btn = await page.evaluate(() => {
  const all = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .map((e) => {
      const r = e.getBoundingClientRect();
      return { t: (e.textContent || "").replace(/\s/g, ""), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
    })
    .filter((b) => b.t === "上传文件");
  all.sort((a, b) => b.y - a.y);
  return all[0] || null;
});
console.log("BTN=" + JSON.stringify(btn));
if (!btn) {
  await task.finish({ keep: [] });
  process.exit(0);
}
await page.mouse.click(btn.x, btn.y);
await page.waitForTimeout(20000);

console.log("AFTER=" + (await page.url()));
const names = await page.evaluate(() =>
  [...document.querySelectorAll("td")].map((e) => (e.textContent || "").trim()).filter((t) => /\.(jpg|md|json)$/.test(t)),
);
console.log("ON_PAGE=" + JSON.stringify(names));
await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-final3.png` });
await task.finish({ keep: [] });
