const task = await taskSpace("guide-vlm-hfapi");
const page = (await task.pages())[0];
await page.goto("https://huggingface.co/", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(1500);

for (const repo of ["Xenova/yolov8n", "onnx-community/yolov8n", "Ultralytics/YOLOv8"]) {
  const r = await page.evaluate(async (r) => {
    try {
      const res = await fetch("https://huggingface.co/api/models/" + r);
      if (!res.ok) return { status: res.status };
      const j = await res.json();
      return { status: res.status, gated: j.gated, files: (j.siblings || []).map((s) => s.rfilename).slice(0, 20) };
    } catch (e) {
      return { error: String(e.message).slice(0, 60) };
    }
  }, repo);
  console.log(repo + " | " + JSON.stringify(r));
}

await task.finish({ keep: [] });
