import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 试几个不需要授权的 ONNX 检测模型源
import fs from "node:fs";

const DIR = `${__ROOT}/.models`;
fs.mkdirSync(DIR, { recursive: true });

const task = await taskSpace("guide-vlm-altyolo");
const page = (await task.pages())[0];
await page.goto("https://huggingface.co/", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(2000);

const CANDIDATES = [
  ["https://huggingface.co/Ultralytics/YOLOv8/resolve/main/yolov8n.onnx", "yolov8n_hf.onnx"],
  ["https://huggingface.co/keremberke/yolov8n-table-extraction/resolve/main/best.onnx", "table.onnx"],
  ["https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8n.pt", "yolov8n.pt"],
];

for (const [url, name] of CANDIDATES) {
  const probe = await page.evaluate(async (u) => {
    try {
      const r = await fetch(u, { method: "HEAD", redirect: "follow" });
      return { status: r.status, len: r.headers.get("content-length") };
    } catch (e) {
      return { error: String(e.message).slice(0, 70) };
    }
  }, url);
  console.log(name + " | " + JSON.stringify(probe));
}

await task.finish({ keep: [] });
