import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
import fs from "node:fs";
import path from "node:path";

const SRC = `${__ROOT}/outputs/guide-vlm-20261207`;
const files = fs
  .readdirSync(SRC)
  .filter((f) => !/\.png$/.test(f) && fs.statSync(path.join(SRC, f)).isFile())
  .map((f) => path.join(SRC, f));

const task = await taskSpace("guide-vlm-upfinal");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets/Michaelqiu/blind-guide-vlm-eval/files", {
  waitUntil: "domcontentloaded",
});
await page.waitForTimeout(5000);

// 坐标取自截图：添加文件 (1169,318)
await page.mouse.click(1169, 318);
await page.waitForTimeout(1200);
// 下拉第一项：上传文件 (1170,357)
await page.mouse.click(1170, 357);
await page.waitForTimeout(2500);

const inputs = await page.evaluate(() =>
  [...document.querySelectorAll("input[type=file]")].map((e, i) => {
    e.setAttribute("data-up", String(i));
    return { i, multiple: e.multiple };
  }),
);
console.log("INPUTS=" + JSON.stringify(inputs));
const idx = inputs.find((x) => x.multiple)?.i ?? 0;
await page.setInputFiles(`input[data-up="${idx}"]`, files);
console.log("SET=" + files.length);
await page.waitForTimeout(6000);

// 上传位置默认根目录；填提交信息
const ta = await page.evaluate(() => {
  const el = [...document.querySelectorAll("textarea")].filter((e) => e.getClientRects().length)[0];
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
console.log("TA=" + JSON.stringify(ta));
if (ta) {
  await page.mouse.click(ta.x, ta.y);
  await page.keyboard.press("Control+A");
  await page.keyboard.type("add three-round eval results", { delay: 3 });
}
await page.waitForTimeout(800);

const btn = await page.evaluate(() => {
  const all = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .map((e) => {
      const r = e.getBoundingClientRect();
      return { t: (e.textContent || "").replace(/\s/g, ""), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
    })
    .filter((b) => b.t === "上传文件");
  return all[all.length - 1] || null;
});
console.log("BTN=" + JSON.stringify(btn));
if (btn) {
  await page.mouse.click(btn.x, btn.y);
  await page.waitForTimeout(18000);
}
console.log("AFTER=" + (await page.url()));
const names = await page.evaluate(() =>
  [...document.querySelectorAll("td")].map((e) => (e.textContent || "").trim()).filter((t) => /\.(jpg|md|json)$/.test(t)),
);
console.log("ON_PAGE=" + JSON.stringify(names));
await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-final2.png` });
await task.finish({ keep: [] });
