import crypto from "node:crypto";

const task = await taskSpace("guide-vlm-tokentest");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/my/settings/token", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4500);

const tokens = await page.evaluate(() => {
  const els = [...document.querySelectorAll("input[type=password],input")].filter((e) => {
    const v = e.value || "";
    return v.startsWith("ms-") && v.length > 20;
  });
  return els.map((e) => e.value);
});
console.log("FOUND=" + tokens.length);

for (let i = 0; i < tokens.length; i++) {
  const t = tokens[i];
  const fp = crypto.createHash("sha256").update(t).digest("hex").slice(0, 12);
  const models = await page.evaluate(async (tok) => {
    const r = await fetch("https://api-inference.modelscope.cn/v1/models", {
      headers: { Authorization: "Bearer " + tok },
    });
    return { status: r.status, body: (await r.text()).slice(0, 120) };
  }, t);
  const chat = await page.evaluate(async (tok) => {
    const r = await fetch("https://api-inference.modelscope.cn/v1/chat/completions", {
      method: "POST",
      headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
      body: JSON.stringify({
        model: "Qwen/Qwen3.5-27B",
        messages: [{ role: "user", content: "回答一个字：好" }],
        max_tokens: 16,
      }),
    });
    return { status: r.status, body: (await r.text()).slice(0, 160) };
  }, t);
  console.log(
    "#" + i + " sha256:" + fp + " len=" + t.length + " models=" + models.status + " chat=" + chat.status,
  );
  console.log("   modelsBody=" + models.body.replace(/\s+/g, " "));
  console.log("   chatBody=" + chat.body.replace(/\s+/g, " "));
}

await task.finish({ keep: [] });
