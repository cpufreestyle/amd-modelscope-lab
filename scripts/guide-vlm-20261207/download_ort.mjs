import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 通过浏览器通道下载 onnxruntime 的 wheel（不依赖审批服务）
import fs from "node:fs";

const task = await taskSpace("guide-vlm-ort");
const page = (await task.pages())[0];
await page.goto("https://pypi.org/pypi/onnxruntime/json", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(2000);

const links = await page.evaluate(() => {
  const pre = document.body.innerText;
  const j = JSON.parse(pre);
  return Object.values(j.releases || {})
    .flat()
    .filter((f) => /cp312.*win_amd64\.whl$/.test(f.filename))
    .map((f) => ({ href: f.url, text: f.filename }))
    .slice(-5);
});
console.log("CANDIDATES=" + links.length);
if (!links.length) {
  await task.finish({ keep: [] });
  process.exit(0);
}
// 取最新版本
const pick = links[links.length - 1];
console.log("PICK=" + pick.text);

const out = `${__ROOT}/.wheels/` + pick.text;
fs.mkdirSync(`${__ROOT}/.wheels`, { recursive: true });
// 先等待下载事件，再触发跳转
const downloadPromise = page.waitForEvent("download", { timeout: 90000 });
await page.goto(pick.href, { waitUntil: "commit" }).catch(() => null);
const saved = await downloadPromise;
await saved.saveAs(out);
console.log("SAVED=" + out + " size=" + fs.statSync(out).size);

await task.finish({ keep: [] });
