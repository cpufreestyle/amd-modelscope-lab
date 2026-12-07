import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 先只传 README.md，验证单个文件上传流程
import fs from "node:fs";

const SRC = `${__ROOT}/outputs/guide-vlm-20261207`;

const task = await taskSpace("guide-vlm-single");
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
console.log("INPUTS=" + JSON.stringify(inputs));
await page.setInputFiles('input[data-up="0"]', SRC + "/README.md");
await page.waitForTimeout(4000);

const state = await page.evaluate(() => {
  const dlg = [...document.querySelectorAll("[role=dialog],.antd5-modal")].find((e) => e.getClientRects().length);
  const btns = [...(dlg || document).querySelectorAll("button")]
    .filter((e) => e.getClientRects().length)
    .map((e) => {
      const r = e.getBoundingClientRect();
      return {
        t: (e.textContent || "").replace(/\s/g, ""),
        cls: (e.className || "").toString().slice(0, 40),
        x: Math.round(r.x + r.width / 2),
        y: Math.round(r.y + r.height / 2),
        disabled: e.disabled,
      };
    });
  return {
    dlgText: (dlg?.innerText || "").split("\n").map((s) => s.trim()).filter(Boolean).slice(-12),
    btns,
  };
});
console.log(JSON.stringify(state, null, 1));

// 填提交信息
const ta = await page.evaluate(() => {
  const el = [...document.querySelectorAll("textarea")].filter((e) => e.getClientRects().length)[0];
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2) };
});
if (ta) {
  await page.mouse.click(ta.x, ta.y);
  await page.keyboard.press("Control+A");
  await page.keyboard.type("add readme", { delay: 3 });
}
await page.waitForTimeout(600);

// 用主按钮 class 定位（antd primary）
const primary = await page.evaluate(() => {
  const dlg = [...document.querySelectorAll("[role=dialog],.antd5-modal")].find((e) => e.getClientRects().length);
  const btns = [...(dlg || document).querySelectorAll("button")]
    .filter((e) => e.getClientRects().length && /primary/.test((e.className || "").toString()))
    .map((e) => {
      const r = e.getBoundingClientRect();
      return { t: (e.textContent || "").replace(/\s/g, ""), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2), disabled: e.disabled };
    });
  return btns;
});
console.log("PRIMARY=" + JSON.stringify(primary));

const target = primary.find((b) => b.t === "上传文件" && !b.disabled) || primary.find((b) => !b.disabled);
if (target) {
  await page.mouse.click(target.x, target.y);
  await page.waitForTimeout(15000);
  console.log("AFTER=" + (await page.url()));
}

const files = await page.evaluate(async () => {
  const r = await fetch(
    "https://modelscope.cn/api/v1/datasets/Michaelqiu/blind-guide-vlm-eval/repo/files?Revision=master&Root=",
    { credentials: "include" },
  );
  const j = await r.json();
  return (j.Data?.Files || []).map((f) => f.Name);
});
console.log("FILES=" + JSON.stringify(files));
await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-single.png` });
await task.finish({ keep: [] });
