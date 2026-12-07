import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 用 jsDelivr 的 GitHub 镜像拉 yolov8n.onnx（支持跨域，可直接读字节）
import fs from "node:fs";

const DIR = `${__ROOT}/.models`;
fs.mkdirSync(DIR, { recursive: true });

const task = await taskSpace("guide-vlm-yolo2");
const page = (await task.pages())[0];
await page.goto("https://www.jsdelivr.com/", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(1500);

const urls = [
  "https://cdn.jsdelivr.net/gh/ultralytics/assets@main/weights/yolov8n.onnx",
  "https://cdn.jsdelivr.net/npm/@tensorflow-models/coco-ssd/package.json",
];

for (const u of urls) {
  const head = await page.evaluate(async (url) => {
    try {
      const r = await fetch(url, { method: "GET" });
      return { status: r.status, type: r.headers.get("content-type"), len: r.headers.get("content-length") };
    } catch (e) {
      return { error: String(e.message).slice(0, 80) };
    }
  }, u);
  console.log(u.slice(0, 70) + " | " + JSON.stringify(head));
}

await task.finish({ keep: [] });
