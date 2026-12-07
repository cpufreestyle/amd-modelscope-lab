import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-dsform");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);

// 打开头像菜单
await page.mouse.click(1321, 30);
await page.waitForTimeout(1500);

const candidates = await page.evaluate(() => {
  const out = [];
  for (const el of document.querySelectorAll("*")) {
    if (!el.getClientRects().length) continue;
    if ((el.textContent || "").trim() !== "创建数据集") continue;
    const r = el.getBoundingClientRect();
    out.push({ tag: el.tagName, cls: (el.className || "").toString().slice(0, 30), x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2), w: Math.round(r.width) });
  }
  return out.slice(0, 6);
});
console.log("CANDIDATES=" + JSON.stringify(candidates));
const target = candidates[candidates.length - 1];
if (!target) {
  await task.finish({ keep: [] });
  process.exit(0);
}
await page.mouse.click(target.x, target.y);
await page.waitForTimeout(4500);
console.log("URL=" + (await page.url()));

const form = await page.evaluate(() => ({
  text: document.body.innerText.split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 30),
  inputs: [...document.querySelectorAll("input,textarea,select")]
    .filter((e) => e.getClientRects().length)
    .map((e, i) => {
      e.setAttribute("data-f", String(i));
      return { i, tag: e.tagName, type: e.type, ph: e.placeholder, val: (e.value || "").slice(0, 24) };
    }),
}));
console.log(JSON.stringify(form, null, 1));
await page.screenshot({
  path: `${__ROOT}/outputs/guide-vlm-20261207/ms-ds-form.png`,
});
await task.finish({ keep: [] });
