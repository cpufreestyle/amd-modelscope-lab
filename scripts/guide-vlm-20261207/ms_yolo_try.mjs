// 直接试几个已知的魔搭 YOLO 仓库，看有没有 onnx 权重
const task = await taskSpace("guide-vlm-msyolo2");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(1500);

const REPOS = [
  "AI-ModelScope/yolov8",
  "AI-ModelScope/YOLOv8",
  "damo/cv_yolov8_object_detection",
  "iic/cv_yolov8_object_detection",
  "Xenova/yolov8n",
  "onnx-community/yolov8n",
];

for (const repo of REPOS) {
  const r = await page.evaluate(async (r) => {
    try {
      const res = await fetch(
        "https://modelscope.cn/api/v1/models/" + r + "/repo/files?Revision=master&Root=",
        { credentials: "include" },
      );
      const t = await res.text();
      return { status: res.status, body: t.slice(0, 200) };
    } catch (e) {
      return { error: String(e.message).slice(0, 60) };
    }
  }, repo);
  console.log(repo + " | " + JSON.stringify(r));
}

await task.finish({ keep: [] });
