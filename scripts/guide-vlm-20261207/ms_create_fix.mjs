import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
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

// 选中"公开数据集"（radio value=5）
await page.evaluate(() => {
  const r = [...document.querySelectorAll("input[type=radio]")].find((e) => e.value === "5");
  if (r) {
    r.click();
    r.dispatchEvent(new Event("change", { bubbles: true }));
  }
});
await page.waitForTimeout(800);

const state = await page.evaluate(() => ({
  publicChecked: [...document.querySelectorAll("input[type=radio]")]
    .filter((e) => e.checked)
    .map((e) => e.value),
  name: document.querySelectorAll("input")[1]?.value,
}));
console.log("STATE=" + JSON.stringify(state));

// 找到真正的"创 建"按钮并滚到可见处
const btn = await page.evaluate(() => {
  const el = [...document.querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .find((e) => (e.textContent || "").replace(/\s/g, "") === "创建");
  if (!el) return null;
  el.scrollIntoView({ block: "center" });
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2), text: el.textContent.trim() };
});
console.log("BTN=" + JSON.stringify(btn));

if (btn) {
  await page.waitForTimeout(500);
  const btn2 = await page.evaluate(() => {
    const el = [...document.querySelectorAll("button")]
      .filter((e) => e.getClientRects().length)
      .find((e) => (e.textContent || "").replace(/\s/g, "") === "创建");
    const r = el.getBoundingClientRect();
    return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
  });
  await page.mouse.click(btn2.x, btn2.y);
  await page.waitForTimeout(8000);
  console.log("AFTER=" + (await page.url()));
  const txt = await page.evaluate(() => document.body.innerText.split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 8));
  console.log("TEXT=" + JSON.stringify(txt));
  await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-created2.png` });
}

await task.finish({ keep: [] });
