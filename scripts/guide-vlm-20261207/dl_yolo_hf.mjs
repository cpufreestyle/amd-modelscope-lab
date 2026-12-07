import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 从 Hugging Face 直接读取 YOLOv8n ONNX（先停在 HF 站点，满足同源/CORS）
import fs from "node:fs";

const DIR = `${__ROOT}/.models`;
fs.mkdirSync(DIR, { recursive: true });

const task = await taskSpace("guide-vlm-hfyolo");
const page = (await task.pages())[0];
await page.goto("https://huggingface.co/Xenova/yolov8n/tree/main/onnx", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(2500);

const files = await page.evaluate(() =>
  [...document.querySelectorAll("a")].map((a) => a.getAttribute("href") || "").filter((h) => h.includes("/blob/")),
);
console.log("FILES=" + JSON.stringify(files.slice(0, 8)));

const target = "https://huggingface.co/Xenova/yolov8n/resolve/main/onnx/model.onnx";
const head = await page.evaluate(async (url) => {
  try {
    const r = await fetch(url);
    const buf = await r.arrayBuffer();
    return { status: r.status, bytes: buf.byteLength, type: r.headers.get("content-type") };
  } catch (e) {
    return { error: String(e.message).slice(0, 120) };
  }
}, target);
console.log("HEAD=" + JSON.stringify(head));

if (head.bytes > 100000) {
  const out = DIR + "/yolov8n.onnx";
  await page.fetch(target, { saveAs: out });
  console.log("SAVED=" + fs.statSync(out).size);
}

await task.finish({ keep: [] });
