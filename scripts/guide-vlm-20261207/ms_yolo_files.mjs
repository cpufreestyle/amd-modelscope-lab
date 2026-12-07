const task = await taskSpace("guide-vlm-msfiles");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/models/AI-ModelScope/yolov8/files", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(3500);

const tree = await page.evaluate(async () => {
  const r = await fetch(
    "https://modelscope.cn/api/v1/models/AI-ModelScope/yolov8/repo/files?Revision=master&Root=",
    { credentials: "include" },
  );
  const j = await r.json();
  return (j.Data?.Files || []).map((f) => ({ name: f.Name, size: f.Size, type: f.Type }));
});
console.log(JSON.stringify(tree, null, 1));

await task.finish({ keep: [] });
