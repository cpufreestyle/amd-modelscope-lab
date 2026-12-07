import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 通过 hf-mirror 取 YOLOv8n ONNX（国内可直连）
import fs from "node:fs";

const DIR = `${__ROOT}/.models`;
fs.mkdirSync(DIR, { recursive: true });

const task = await taskSpace("guide-vlm-mirroryolo");
const page = (await task.pages())[0];
await page.goto("https://hf-mirror.com/", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(2000);

const URLS = [
  "https://hf-mirror.com/Xenova/yolov8n/resolve/main/onnx/model.onnx",
  "https://hf-mirror.com/onnx-community/yolov8n/resolve/main/onnx/model.onnx",
];

for (const u of URLS) {
  const probe = await page.evaluate(async (url) => {
    try {
      const r = await fetch(url, { method: "HEAD", redirect: "follow" });
      return { status: r.status, len: r.headers.get("content-length") };
    } catch (e) {
      return { error: String(e.message).slice(0, 70) };
    }
  }, u);
  console.log(u.split("/")[3] + " | " + JSON.stringify(probe));
  if (probe.status === 200 && Number(probe.len) > 100000) {
    const out = DIR + "/yolov8n.onnx";
    await page.fetch(u, { saveAs: out });
    console.log("SAVED " + fs.statSync(out).size);
    break;
  }
}

await task.finish({ keep: [] });
