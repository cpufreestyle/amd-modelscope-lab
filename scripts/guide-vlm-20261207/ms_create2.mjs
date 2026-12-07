import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-create2");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets/create", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4500);

const form = await page.evaluate(() => ({
  text: document.body.innerText.split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 35),
  fields: [...document.querySelectorAll("input,textarea,select")].map((e, i) => {
    const r = e.getBoundingClientRect();
    return {
      i,
      tag: e.tagName,
      type: e.type,
      ph: e.placeholder,
      val: (e.value || "").slice(0, 20),
      y: Math.round(r.y),
    };
  }),
}));
console.log(JSON.stringify(form, null, 1));
await page.screenshot({
  path: `${__ROOT}/outputs/guide-vlm-20261207/ms-create2.png`,
});
await task.finish({ keep: [] });
