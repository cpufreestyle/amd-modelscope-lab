import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-myds");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/my/myDatasets", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(5000);
console.log("URL=" + (await page.url()));
const info = await page.evaluate(() => ({
  head: document.body.innerText.split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 25),
  buttons: [...document.querySelectorAll("button,a,span")]
    .filter((e) => e.getClientRects().length && e.children.length === 0)
    .map((e) => (e.textContent || "").trim())
    .filter((t) => t && t.length < 12 && /创建|新建|上传|数据集/.test(t))
    .slice(0, 12),
}));
console.log(JSON.stringify(info, null, 1));
await page.screenshot({
  path: `${__ROOT}/outputs/guide-vlm-20261207/ms-myds.png`,
});
await task.finish({ keep: [] });
