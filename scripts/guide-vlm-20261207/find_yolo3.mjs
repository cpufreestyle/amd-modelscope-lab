const task = await taskSpace("guide-vlm-findyolo3");
const page = (await task.pages())[0];
await page.goto("https://www.jsdelivr.com/", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(1500);

const urls = [
  "https://cdn.jsdelivr.net/npm/@tensorflow-models/coco-ssd@2.2.3/dist/coco-ssd.min.js",
  "https://cdn.jsdelivr.net/gh/onnx/models@main/validated/vision/object_detection_segmentation/ssd/model/ssd-10.onnx",
  "https://cdn.jsdelivr.net/gh/onnx/models@main/validated/vision/object_detection_segmentation/tiny-yolov3/model/tiny-yolov3-11.onnx",
  "https://cdn.jsdelivr.net/gh/onnx/models@main/validated/vision/object_detection_segmentation/yolov3/model/yolov3-10.onnx",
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
  console.log(u.split("/").slice(-1)[0] + " | " + JSON.stringify(r));
}

await task.finish({ keep: [] });
