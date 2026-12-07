// 查一下魔搭推理里有没有可用的检测模型
const task = await taskSpace("guide-vlm-detprobe");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/my/settings/token", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);
const token = await page.evaluate(() => {
  const el = [...document.querySelectorAll("input")].find((e) => (e.value || "").startsWith("ms-"));
  return el ? el.value : "";
});

const list = await page.evaluate(async (tok) => {
  const r = await fetch("https://api-inference.modelscope.cn/v1/models", {
    headers: { Authorization: "Bearer " + tok },
  });
  const j = await r.json();
  return (j.data || []).map((m) => m.id);
}, token);

console.log("DET_LIKE=" + JSON.stringify(list.filter((i) => /yolo|det|dino|sam|grounding|owl/i.test(i))));

// 试一下检测接口是否存在
const probe = await page.evaluate(async (tok) => {
  const r = await fetch("https://api-inference.modelscope.cn/v1/detections", {
    method: "POST",
    headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
    body: JSON.stringify({ model: "yolo", input: "test" }),
  });
  return { status: r.status, body: (await r.text()).slice(0, 200) };
}, token);
console.log("DET_ENDPOINT=" + JSON.stringify(probe));

await task.finish({ keep: [] });
