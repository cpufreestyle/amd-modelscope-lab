import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-fill");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets/create", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4500);

const NAME = "blind-guide-vlm-eval";
const CN = "导盲引导语生成验证";
const DESC =
  "盲人导盲引导语生成的三轮对照实验记录：同一批 12 张 Wikimedia Commons 图片，" +
  "用 Qwen3.5 视觉模型分别测试自由描述、强约束提示词、结构化 JSON 三种策略，" +
  "记录原始输出、人工判定与结论。这是评估数据集，不是训练得到的模型。";

async function fillAt(idx, text) {
  const pos = await page.evaluate((i) => {
    const els = [...document.querySelectorAll("input,textarea")];
    const el = els[i];
    if (!el) return null;
    const r = el.getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  }, idx);
  if (!pos) return false;
  await page.mouse.click(pos.x, pos.y);
  await page.keyboard.type(text, { delay: 8 });
  return true;
}

console.log("NAME=" + (await fillAt(1, NAME)));
console.log("CN=" + (await fillAt(2, CN)));

// 描述用 textarea
const taPos = await page.evaluate(() => {
  const el = document.querySelector("textarea");
  const r = el.getBoundingClientRect();
  return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
});
await page.mouse.click(taPos.x, taPos.y);
await page.keyboard.type(DESC, { delay: 4 });

await page.screenshot({
  path: `${__ROOT}/outputs/guide-vlm-20261207/ms-create-filled.png`,
});

const state = await page.evaluate(() =>
  [...document.querySelectorAll("input,textarea")].map((e) => ({
    type: e.type,
    val: (e.value || "").slice(0, 30),
  })),
);
console.log("STATE=" + JSON.stringify(state));
await task.finish({ keep: [] });
