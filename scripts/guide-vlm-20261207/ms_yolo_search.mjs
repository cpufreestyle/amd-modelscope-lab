// 在魔搭搜索可用的 YOLO 检测模型
const task = await taskSpace("guide-vlm-msyolo");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/models?search=yolov8", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);

const links = await page.evaluate(() =>
  [...document.querySelectorAll("a")]
    .map((a) => a.getAttribute("href") || "")
    .filter((h) => /^\/models\/[^/]+\/[^/?]+$/.test(h))
    .slice(0, 20),
);
console.log("LINKS=" + JSON.stringify(links, null, 1));

await task.finish({ keep: [] });
