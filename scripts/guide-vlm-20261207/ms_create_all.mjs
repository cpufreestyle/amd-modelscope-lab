import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 一步完成：打开创建页 -> 填表 -> 提交
const task = await taskSpace("guide-vlm-createall");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets/create", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(5000);

const NAME = "blind-guide-vlm-eval";
const CN = "导盲引导语生成验证";
const DESC =
  "盲人导盲引导语生成的三轮对照实验记录：同一批 12 张 Wikimedia Commons 图片，" +
  "用 Qwen3.5 视觉模型分别测试自由描述、强约束提示词、结构化 JSON 三种策略，" +
  "记录原始输出、人工判定与结论。这是评估数据集，不是训练得到的模型。";

async function clickField(i) {
  const pos = await page.evaluate((idx) => {
    const el = [...document.querySelectorAll("input,textarea")][idx];
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  }, i);
  if (pos) await page.mouse.click(pos.x, pos.y);
  return !!pos;
}

await clickField(1);
await page.keyboard.type(NAME, { delay: 10 });
await clickField(2);
await page.keyboard.type(CN, { delay: 10 });

const taIdx = await page.evaluate(() =>
  [...document.querySelectorAll("input,textarea")].findIndex((e) => e.tagName === "TEXTAREA"),
);
await clickField(taIdx);
await page.keyboard.type(DESC, { delay: 5 });

await page.waitForTimeout(800);
const filled = await page.evaluate(() =>
  [...document.querySelectorAll("input,textarea")].map((e) => (e.value || "").slice(0, 24)),
);
console.log("FILLED=" + JSON.stringify(filled));

const btn = await page.evaluate(() => {
  const b = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .map((e) => {
      const r = e.getBoundingClientRect();
      return { t: (e.textContent || "").replace(/\s/g, ""), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
    })
    .find((x) => x.t === "创建");
  return b || null;
});
console.log("BTN=" + JSON.stringify(btn));
if (!btn) {
  await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-no-btn.png` });
  await task.finish({ keep: [] });
  process.exit(0);
}

await page.mouse.click(btn.x, btn.y);
await page.waitForTimeout(7000);
console.log("AFTER=" + (await page.url()));
const after = await page.evaluate(() => document.body.innerText.split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 10));
console.log("TEXT=" + JSON.stringify(after));
await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-created.png` });
await task.finish({ keep: [] });
