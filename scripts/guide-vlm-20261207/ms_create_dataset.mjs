import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-mscreate");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);

const btns = await page.evaluate(() =>
  [...document.querySelectorAll("button,a,span")]
    .filter((e) => e.getClientRects().length && /创建|新建|上传/.test(e.textContent || ""))
    .map((e) => ({ tag: e.tagName, text: (e.textContent || "").trim().slice(0, 20) }))
    .slice(0, 12),
);
console.log("BUTTONS=" + JSON.stringify(btns));

const pos = await page.evaluate(() => {
  const el = [...document.querySelectorAll("button,a,span")].find(
    (e) => e.getClientRects().length && /^(创建数据集|新建数据集)$/.test((e.textContent || "").trim()),
  );
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { x: r.x + r.width / 2, y: r.y + r.height / 2, text: el.textContent.trim() };
});
console.log("POS=" + JSON.stringify(pos));

if (pos) {
  await page.mouse.click(pos.x, pos.y);
  await page.waitForTimeout(3000);
  const form = await page.evaluate(() => {
    const root =
      [...document.querySelectorAll("[role=dialog],.ant-modal,.antd5-modal")].find((e) => e.getClientRects().length) ||
      document.body;
    return {
      text: (root.innerText || "").split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 25),
      inputs: [...root.querySelectorAll("input,textarea")]
        .filter((e) => e.getClientRects().length)
        .map((e, i) => {
          e.setAttribute("data-ds", String(i));
          return { i, type: e.type, ph: e.placeholder, val: (e.value || "").slice(0, 20) };
        }),
    };
  });
  console.log("FORM=" + JSON.stringify(form, null, 1));
  await page.screenshot({
    path: `${__ROOT}/outputs/guide-vlm-20261207/ms-create-ds.png`,
  });
}

await task.finish({ keep: [] });
