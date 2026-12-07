import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-verify");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/datasets/Michaelqiu/blind-guide-vlm-eval/files", {
  waitUntil: "domcontentloaded",
});
await page.waitForTimeout(5000);

const api = await page.evaluate(async () => {
  const r = await fetch(
    "https://modelscope.cn/api/v1/datasets/Michaelqiu/blind-guide-vlm-eval/repo/files?Revision=master&Root=",
    { credentials: "include" },
  );
  const j = await r.json();
  return (j.Data?.Files || []).map((f) => f.Name + " (" + f.Size + ")");
});
console.log("API_FILES=" + JSON.stringify(api, null, 1));

const ui = await page.evaluate(() =>
  [...document.querySelectorAll("td")].map((e) => (e.textContent || "").trim()).filter((t) => /\.(jpg|md|json)$/.test(t)),
);
console.log("UI_FILES=" + JSON.stringify(ui));
await page.screenshot({ path: `${__ROOT}/outputs/guide-vlm-20261207/ms-verify.png` });
await task.finish({ keep: [] });
