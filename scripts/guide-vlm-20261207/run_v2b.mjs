import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 续跑：只处理尚未完成的图片，并合并进 results_v2.json。
import fs from "node:fs";
import path from "node:path";

const OUT = `${__ROOT}/outputs/guide-vlm-20261207`;
const MODEL = "Qwen/Qwen3.5-35B-A3B";
const API = "https://api-inference.modelscope.cn/v1/chat/completions";

const PROMPT = [
  "你是视障人士的导盲助手，正在看一张照片。",
  "规则：",
  "1. 只说你确实能看到的物体和地面情况，不要根据常识推测画面里没有的东西。",
  "2. 如果画面不像真实的第一视角街景（例如产品特写、室内设备、摆拍），直接说“这张不是街景，无法给出导盲建议”。",
  "3. 如果拿不准，就说“看不清”，不要编造。",
  "4. 是街景时，先用一句报最要紧的危险，再给方向或动作。",
  "5. 总共不超过 45 字，只输出这段话。",
].join("\n");

const TARGETS = ["sidewalk_obstacle_2", "stairs_1", "stairs_2", "tactile_paving_1", "tactile_paving_2"];

const task = await taskSpace("guide-vlm-v2b");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/my/settings/token", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4500);
const token = await page.evaluate(() => {
  const el = [...document.querySelectorAll("input")].find((e) => (e.value || "").startsWith("ms-"));
  return el ? el.value : "";
});
if (!token) throw new Error("token not found");

async function ask(dataUrl) {
  return page.evaluate(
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
          max_tokens: 200,
          temperature: 0.1,
        }),
      });
      const txt = await res.text();
      let msg = "";
      try {
        msg = JSON.parse(txt).choices?.[0]?.message?.content || "";
      } catch {
        msg = txt.slice(0, 120);
      }
      return { status: res.status, ms: Date.now() - t0, msg: String(msg).trim() };
    },
    { tok: token, model: MODEL, api: API, dataUrl, prompt: PROMPT },
  );
}

const file = path.join(OUT, "results_v2.json");
const rows = fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) : [];
const done = new Set(rows.map((r) => r.id));

for (const id of TARGETS) {
  if (done.has(id)) {
    console.log(id + " | skip");
    continue;
  }
  const img = path.join(OUT, id + ".jpg");
  if (!fs.existsSync(img)) {
    console.log(id + " | missing image");
    continue;
  }
  const dataUrl = "data:image/jpeg;base64," + fs.readFileSync(img).toString("base64");
  let out = await ask(dataUrl);
  for (let i = 0; i < 3 && out.status !== 200; i++) {
    await new Promise((r) => setTimeout(r, 8000 * (i + 1)));
    out = await ask(dataUrl);
  }
  rows.push({ id, ...out });
  console.log(id + " | " + out.status + " | " + out.ms + "ms | " + out.msg.replace(/\s+/g, " ").slice(0, 150));
  fs.writeFileSync(file, JSON.stringify(rows, null, 2), "utf8");
  await new Promise((r) => setTimeout(r, 3500));
}

console.log("TOTAL rows=" + rows.length);
await task.finish({ keep: [] });
