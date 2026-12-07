import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
const task = await taskSpace("guide-vlm-tokennew");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/my/settings/token", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);

await page.click('text="新建访问令牌"');
await page.waitForTimeout(2500);

const dlg = await page.evaluate(() => {
  const root =
    [...document.querySelectorAll("[role=dialog],.ant-modal,.antd5-modal")].find((e) => e.getClientRects().length) ||
    document.body;
  return {
    text: (root.innerText || "").split("\n").map((s) => s.trim()).filter(Boolean).slice(0, 20),
    inputs: [...root.querySelectorAll("input,textarea")]
      .filter((e) => e.getClientRects().length)
      .map((e, i) => {
        e.setAttribute("data-tok-field", String(i));
        return { i, type: e.type, placeholder: e.placeholder, value: (e.value || "").slice(0, 6) };
      }),
  };
});
console.log(JSON.stringify(dlg, null, 1));
await page.screenshot({
  path: `${__ROOT}/outputs/guide-vlm-20261207/token-new-dialog.png`,
});
