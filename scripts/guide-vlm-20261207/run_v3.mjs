import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 第三轮：让模型输出结构化 JSON（场景类型 + 危险 + 方向），
// 再由规则层做自洽性校验。等价于用"结构化输出"代替外部检测器。
import fs from "node:fs";
import path from "node:path";

const OUT = `${__ROOT}/outputs/guide-vlm-20261207`;
const MODEL = "Qwen/Qwen3.5-35B-A3B";
const API = "https://api-inference.modelscope.cn/v1/chat/completions";

const PROMPT = [
  "你在分析一张照片，供视障导盲使用。只输出 JSON，不要任何解释或代码块标记。",
  "字段：",
  '  "scene": "street" 或 "not_street"（只有真实户外通行场景才算 street）',
  '  "objects": 你确实看到的物体列表，用中文名词，最多 6 个',
  '  "hazard": 最要紧的危险，没有就填 "none"',
  '  "action": 建议动作，没有就填 "none"',
  '  "confidence": "high" 或 "low"',
  "规则：objects 里不许出现你没看见的东西；scene 为 not_street 时 hazard 和 action 都填 none。",
].join("\n");

const task = await taskSpace("guide-vlm-v3");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/my/settings/token", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4500);
const token = await page.evaluate(() => {
  const el = [...document.querySelectorAll("input")].find((e) => (e.value || "").startsWith("ms-"));
  return el ? el.value : "";
});
if (!token) throw new Error("token not found");

// 换到一个没有站点脚本干扰的空白页再发请求
const api = await task.newPage();
await api.goto("about:blank");

async function ask(dataUrl) {
  return api.evaluate(
    async ({ tok, model, api, dataUrl, prompt }) => {
      const t0 = Date.now();
      const res = await fetch(api, {
        method: "POST",
        headers: { Authorization: "Bearer " + tok, "Content-Type": "application/json" },
        body: JSON.stringify({
          model,
          messages: [
            {
              role: "user",
              content: [
                { type: "image_url", image_url: { url: dataUrl } },
                { type: "text", text: prompt },
              ],
            },
          ],
          max_tokens: 300,
          temperature: 0.1,
        }),
      });
      const txt = await res.text();
      let msg = "";
      try {
        msg = JSON.parse(txt).choices?.[0]?.message?.content || "";
      } catch {
        msg = txt.slice(0, 150);
      }
      return { status: res.status, ms: Date.now() - t0, raw: String(msg).trim() };
    },
    { tok: token, model: MODEL, api: API, dataUrl, prompt: PROMPT },
  );
}

const files = fs.readdirSync(OUT).filter((f) => f.endsWith(".jpg")).sort();
const rows = [];
for (const f of files) {
  const id = f.replace(/\.jpg$/, "");
  const dataUrl = "data:image/jpeg;base64," + fs.readFileSync(path.join(OUT, f)).toString("base64");
  let out = await ask(dataUrl);
  for (let i = 0; i < 3 && out.status !== 200; i++) {
    await new Promise((r) => setTimeout(r, 7000 * (i + 1)));
    out = await ask(dataUrl);
  }
  let parsed = null;
  try {
    const cleaned = out.raw.replace(/^```(?:json)?/i, "").replace(/```$/, "").trim();
    parsed = JSON.parse(cleaned);
  } catch {
    parsed = null;
  }
  rows.push({ id, status: out.status, ms: out.ms, raw: out.raw, parsed });
  console.log(
    id + " | " + out.status + " | " + (parsed ? JSON.stringify(parsed) : "PARSE_FAIL " + out.raw.slice(0, 80)),
  );
  fs.writeFileSync(path.join(OUT, "results_v3.json"), JSON.stringify(rows, null, 2), "utf8");
  await new Promise((r) => setTimeout(r, 3000));
}

console.log("TOTAL=" + rows.length);
await task.finish({ keep: [] });
