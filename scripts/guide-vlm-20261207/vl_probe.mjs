import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
import fs from "node:fs";

const task = await taskSpace("guide-vlm-vlprobe");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/my/settings/token", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4500);

const token = await page.evaluate(() => {
  const el = [...document.querySelectorAll("input")].find((e) => (e.value || "").startsWith("ms-"));
  return el ? el.value : "";
});

const img = `${__ROOT}/outputs/guide-vlm-20261207/stairs_1.jpg`;
const b64 = fs.readFileSync(img).toString("base64");
const dataUrl = "data:image/jpeg;base64," + b64;

const CANDIDATES = [
  "Qwen/Qwen3.5-27B",
  "Qwen/Qwen3.5-35B-A3B",
  "Qwen/Qwen3.8-27B",
  "ZhipuAI/GLM-5.2",
  "ZhipuAI/GLM-4.7-Flash",
  "stepfun-ai/Step-3.7-Flash",
  "deepseek-ai/DeepSeek-V4-Pro",
  "MiniMax/MiniMax-M3",
];

for (const model of CANDIDATES) {
  const r = await page.evaluate(
    async ({ tok, model, dataUrl }) => {
      const res = await fetch("https://api-inference.modelscope.cn/v1/chat/completions", {
        method: "POST",
        headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
        body: JSON.stringify({
          model,
          messages: [
            {
              role: "user",
              content: [
                { type: "image_url", image_url: { url: dataUrl } },
                { type: "text", text: "这张图里有什么？一句话回答。" },
              ],
            },
          ],
          max_tokens: 80,
        }),
      });
      const t = await res.text();
      let msg = "";
      try {
        msg = JSON.parse(t).choices?.[0]?.message?.content || "";
      } catch {
        msg = t.slice(0, 100);
      }
      return { status: res.status, msg: String(msg).slice(0, 120) };
    },
    { tok: token, model, dataUrl },
  );
  console.log(model + " | " + r.status + " | " + r.msg.replace(/\s+/g, " "));
}

await task.finish({ keep: [] });
