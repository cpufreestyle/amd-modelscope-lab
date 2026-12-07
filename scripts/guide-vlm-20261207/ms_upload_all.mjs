import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 一步完成上传：打开 -> 添加文件 -> 上传文件 -> 选文件 -> 填信息 -> 提交
import fs from "node:fs";
import path from "node:path";

const SRC = `${__ROOT}/outputs/guide-vlm-20261207`;
const REPO = "Michaelqiu/blind-guide-vlm-eval";

const files = fs
  .readdirSync(SRC)
  .filter((f) => !/\.png$/.test(f) && fs.statSync(path.join(SRC, f)).isFile())
  .map((f) => path.join(SRC, f));

const task = await taskSpace("guide-vlm-uploadall");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets/" + REPO + "/files", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4500);

async function clickText(text, last = false) {
  const pos = await page.evaluate(
    ({ t, last }) => {
      const all = [...document.querySelectorAll("*")].filter(
        (e) => e.getClientRects().length && (e.textContent || "").trim() === t && e.children.length === 0,
      );
      const el = last ? all[all.length - 1] : all[0];
      if (!el) return null;
      const r = el.getBoundingClientRect();
      return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
    },
    { t: text, last },
  );
  if (!pos) return null;
  await page.mouse.click(pos.x, pos.y);
  return pos;
}

console.log("ADD=" + JSON.stringify(await clickText("添加文件")));
await page.waitForTimeout(1200);
console.log("ITEM=" + JSON.stringify(await clickText("上传文件")));
await page.waitForTimeout(2200);

await page.evaluate(() => {
  const list = [...document.querySelectorAll("input[type=file]")];
  const multi = list.find((e) => e.multiple) || list[0];
  multi?.setAttribute("data-up", "1");
});
await page.setInputFiles('input[data-up="1"]', files);
console.log("SET=" + files.length);
await page.waitForTimeout(5000);

const ta = await page.evaluate(() => {
  const el = [...document.querySelectorAll("textarea")].filter((e) => e.getClientRects().length)[0];
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2), val: el.value };
});
console.log("TA=" + JSON.stringify(ta));
if (ta) {
  await page.mouse.click(ta.x, ta.y);
  await page.keyboard.press("Control+A");
  await page.keyboard.type("add three-round evaluation results", { delay: 3 });
}
await page.waitForTimeout(600);

const submit = await page.evaluate(() => {
  const all = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .map((e) => {
      const r = e.getBoundingClientRect();
      return { t: (e.textContent || "").replace(/\s/g, ""), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
    })
    .filter((b) => b.t === "上传文件");
  return all[all.length - 1] || null;
});
console.log("SUBMIT=" + JSON.stringify(submit));
if (submit) {
  await page.mouse.click(submit.x, submit.y);
  await page.waitForTimeout(15000);
}
console.log("AFTER=" + (await page.url()));
const rows = await page.evaluate(() =>
  [...document.querySelectorAll("td")].map((e) => (e.textContent || "").trim()).filter((t) => /\.(jpg|md|json)$/.test(t)),
);
console.log("FILES_ON_PAGE=" + JSON.stringify(rows));
await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-final.png` });
await task.finish({ keep: [] });
