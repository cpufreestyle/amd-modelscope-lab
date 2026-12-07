import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 从 Hugging Face 下载 YOLOv8n 的 ONNX 模型
import fs from "node:fs";

const DIR = `${__ROOT}/.models`;
fs.mkdirSync(DIR, { recursive: true });

const task = await taskSpace("guide-vlm-yolo");
const page = (await task.pages())[0];

const TARGETS = [
  ["https://huggingface.co/Xenova/yolov8n/resolve/main/onnx/model.onnx", "yolov8n.onnx"],
  ["https://huggingface.co/Xenova/yolov8n/resolve/main/config.json", "yolov8n_config.json"],
];

for (const [url, name] of TARGETS) {
  const out = DIR + "/" + name;
  if (fs.existsSync(out) && fs.statSync(out).size > 1000) {
    console.log(name + " | exists " + fs.statSync(out).size);
    continue;
  }
  try {
    const dl = page.waitForEvent("download", { timeout: 120000 });
    await page.goto(url, { waitUntil: "commit" }).catch(() => null);
    const got = await dl;
    await got.saveAs(out);
    console.log(name + " | " + fs.statSync(out).size);
  } catch (e) {
    console.log(name + " | FAIL " + e.message.slice(0, 100));
  }
}

await task.finish({ keep: [] });
