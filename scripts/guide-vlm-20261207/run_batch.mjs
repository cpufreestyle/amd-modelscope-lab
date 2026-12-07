import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");
// 第 0 档验证：用现成视觉模型，对公开授权的导盲场景照片生成中文引导语。
// 图片来自 Wikimedia Commons（自由许可），不下载任何受限素材。
import fs from "node:fs";
import path from "node:path";

const OUT = `${__ROOT}/outputs/guide-vlm-20261207`;
fs.mkdirSync(OUT, { recursive: true });

const task = await taskSpace("guide-vlm-batch");
const page = (await task.pages())[0];
await page.goto("https://modelscope.cn/my/settings/token", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(3500);

const token = await page.evaluate(() => {
  const cands = [...document.querySelectorAll("input,textarea")].filter((el) => {
    const v = el.value || "";
    return v.startsWith("ms-") && v.length > 20;
  });
  if (cands.length) return cands[0].value;
  const m = (document.body.innerText || "").match(/ms-[A-Za-z0-9-]{20,}/);
  return m ? m[0] : "";
});
if (!token) throw new Error("token not found");

// 第二个页面停在维基共享资源，避免跨域限制
const media = await task.newPage();
await media.goto("https://commons.wikimedia.org/wiki/Main_Page", { waitUntil: "domcontentloaded" });
await media.waitForTimeout(2000);

const MODEL = "Qwen/Qwen3.5-35B-A3B";
const API = "https://api-inference.modelscope.cn/v1/chat/completions";

const QUERIES = [
  ["tactile_paving", "tactile paving blind"],
  ["stairs", "stairs steps outdoor"],
  ["crosswalk", "pedestrian crossing street"],
  ["sidewalk_obstacle", "bicycle parked sidewalk"],
  ["barrier", "construction barrier sidewalk"],
  ["escalator", "escalator indoor station"],
];

async function commonsImages(term, limit = 2) {
  return media.evaluate(
    async ({ term, limit }) => {
      const url =
        "https://commons.wikimedia.org/w/api.php?action=query&format=json&origin=*" +
        "&generator=search&gsrnamespace=6&gsrlimit=" + limit +
        "&gsrsearch=" + encodeURIComponent(term) +
        "&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=900";
      const r = await fetch(url);
      if (!r.ok) return [];
      const j = await r.json();
      const pages = Object.values(j.query?.pages || {});
      return pages
        .map((p) => ({
          title: p.title,
          thumb: p.imageinfo?.[0]?.thumburl,
          license: p.imageinfo?.[0]?.extmetadata?.LicenseShortName?.value || "unknown",
        }))
        .filter((x) => x.thumb && /\.(jpg|jpeg|png)$/i.test(x.title));
    },
    { term, limit },
  );
}

async function askVision(dataUrl, prompt, token) {
  return page.evaluate(
    async ({ dataUrl, prompt, token, model, api }) => {
      const t0 = Date.now();
      const call = () =>
        fetch(api, {
          method: "POST",
          headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" },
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
            temperature: 0.2,
          }),
        });
      const res = await call();
      const txt = await res.text();
      let answer = "";
      if (res.ok) {
        try {
          answer = JSON.parse(txt).choices?.[0]?.message?.content || "";
        } catch {
          answer = "PARSE_FAIL";
        }
      } else {
        answer = "HTTP " + res.status + " " + txt.slice(0, 160);
      }
      return { ms: Date.now() - t0, answer: String(answer).trim(), status: res.status };
    },
    { dataUrl, prompt, token, model: MODEL, api: API },
  );
}

const PROMPT =
  "你是视障人士的导盲助手。看这张照片，用一句中文告诉他前方情况和该怎么走。" +
  "要求：先说要紧的危险，再给方向或动作；20-40 字；只输出这一句，不要解释，不要描述风景。";

const rows = [];
for (const [key, term] of QUERIES) {
  const imgs = await commonsImages(term, 2);
  for (let i = 0; i < imgs.length; i++) {
    const img = imgs[i];
    const id = key + "_" + (i + 1);
    const file = path.join(OUT, id + ".jpg");
    try {
      await media.fetch(img.thumb, { saveAs: file });
      const buf = fs.readFileSync(file);
      const dataUrl = "data:image/jpeg;base64," + buf.toString("base64");
      const out = await askVision(dataUrl, PROMPT, token);
      rows.push({
        id,
        term,
        title: img.title,
        license: img.license,
        ms: out.ms,
        status: out.status,
        answer: out.answer,
      });
      for (let attempt = 0; attempt < 4 && (out.status === 429 || out.status === 401); attempt++) {
        await new Promise((r) => setTimeout(r, 10000 * (attempt + 1)));
        const retry = await askVision(dataUrl, PROMPT, token);
        Object.assign(out, retry);
        console.log(id + " retry" + (attempt + 1) + " | " + retry.status + " | " + retry.answer.slice(0, 100));
        if (retry.status === 200) break;
      }
      Object.assign(rows[rows.length - 1], { ms: out.ms, status: out.status, answer: out.answer });
      console.log(id + " | " + out.status + " | " + out.ms + "ms | " + out.answer.slice(0, 140));
      await new Promise((r) => setTimeout(r, 4000));
    } catch (e) {
      rows.push({ id, term, title: img.title, license: img.license, error: String(e.message).slice(0, 120) });
      console.log(id + " | ERROR " + e.message.slice(0, 100));
    }
  }
}

fs.writeFileSync(path.join(OUT, "results.json"), JSON.stringify(rows, null, 2), "utf8");
console.log("SAVED " + path.join(OUT, "results.json") + " rows=" + rows.length);

await task.finish({ keep: [] });
