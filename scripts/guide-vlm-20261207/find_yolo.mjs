// 找一个能通过 jsDelivr 跨域读取的 YOLOv8n ONNX
const task = await taskSpace("guide-vlm-findyolo");
const page = (await task.pages())[0];
await page.goto("https://www.jsdelivr.com/", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(1500);

const urls = [
  "https://cdn.jsdelivr.net/npm/@xenova/transformers@2.17.2/src/models.js",
  "https://cdn.jsdelivr.net/gh/onnx/models@main/validated/vision/object_detection_segmentation/yolov4/model/yolov4.onnx",
  "https://cdn.jsdelivr.net/gh/onnx/models/vision/object_detection_segmentation/yolov4/model/yolov4.onnx",
  "https://cdn.jsdelivr.net/npm/onnxruntime-web@1.17.0/dist/ort-wasm-simd-threaded.wasm",
];

for (const u of urls) {
  const r = await page.evaluate(async (url) => {
    try {
      const res = await fetch(url, { method: "HEAD" });
      return { status: res.status, len: res.headers.get("content-length") };
    } catch (e) {
      return { error: String(e.message).slice(0, 60) };
    }
  }, u);
  console.log(u.slice(0, 80) + " | " + JSON.stringify(r));
}

await task.finish({ keep: [] });
