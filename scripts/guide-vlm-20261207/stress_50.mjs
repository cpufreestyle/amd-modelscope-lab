import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");

// 50 张（或任意条数）压测脚手架。两种模式：
//
//  1) 离线评分（现在就能跑，不联网）：
//       node stress_50.mjs --score <results.json> <labels.json>
//     读取「模型结构化输出 results」+「人工真值 labels」，套用规则层，
//     统计 模型scene 与 规则scene 的场景准确率、延迟分布、以及规则对模型误判的修正数。
//
//  2) 实时推理（需要魔搭 SDK token，走无浏览器通道）：
//       set MS_TOKEN=ms-xxxx            # 或 export，切勿写进文件
//       node stress_50.mjs --live --dir <imgsDir> --labels <labels.json> --out <results.json>
//     对 <imgsDir> 下每张 *.jpg 调 ModelScope API-Inference，产出 results.json，
//     然后自动做离线评分。<imgsDir> 与 labels 的 scene 真值需人工准备（见 labels.example.json）。
import fs from "node:fs";
import path from "node:path";
import { evaluateParsed } from "./rule_layer.mjs";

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

const argv = process.argv.slice(2);
const getFlag = (name) => { const i = argv.indexOf(name); return i >= 0 ? argv[i + 1] : null; };
const has = (name) => argv.includes(name);

function loadLabels(p) {
  const raw = JSON.parse(fs.readFileSync(p, "utf8"));
  if (Array.isArray(raw)) return Object.fromEntries(raw.map((x) => [x.id, x.scene]));
  const m = {}; for (const [k, v] of Object.entries(raw)) if (!k.startsWith("_")) m[k] = v; return m;
}

function score(results, labels, title) {
  let n = 0, modelHit = 0, ruleHit = 0, fixed = [], stillWrong = [], parseFail = 0, noLabel = 0;
  const lat = [];
  const detail = [];
  for (const r of results) {
    const gt = labels[r.id];
    if (!r.parsed || !Array.isArray(r.parsed.objects)) { parseFail++; continue; }
    if (gt === undefined) { noLabel++; continue; }
    if (typeof r.ms === "number") lat.push(r.ms);
    n++;
    const ev = evaluateParsed(r.parsed);
    const mOk = r.parsed.scene === gt, rOk = ev.rule_scene === gt;
    if (mOk) modelHit++; if (rOk) ruleHit++;
    if (!mOk && rOk) fixed.push(r.id);
    if (!rOk) stillWrong.push({ id: r.id, gt, rule: ev.rule_scene });
    detail.push({ id: r.id, gt, model_scene: r.parsed.scene, rule_scene: ev.rule_scene, ok: rOk });
  }
  const pct = (a, b) => (b ? ((100 * a) / b).toFixed(0) + "%" : "n/a");
  const q = (arr, p) => { if (!arr.length) return "n/a"; const s = [...arr].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.floor(p * s.length))] + "ms"; };
  console.log(`\n===== ${title} =====`);
  console.log(`有真值样本: ${n}  (无标签 ${noLabel} / 解析失败 ${parseFail})`);
  console.log(`模型 scene 准确率: ${modelHit}/${n} = ${pct(modelHit, n)}`);
  console.log(`规则 scene 准确率: ${ruleHit}/${n} = ${pct(ruleHit, n)}`);
  console.log(`规则修正模型误判: ${fixed.length}  ${fixed.join(", ") || "-"}`);
  console.log(`规则仍错      : ${stillWrong.length}  ${stillWrong.map((x) => x.id + "(gt=" + x.gt + ",rule=" + x.rule + ")").join(", ") || "-"}`);
  console.log(`延迟 p50/p90/max: ${q(lat, 0.5)} / ${q(lat, 0.9)} / ${q(lat, 1)}`);
  return { n, modelHit, ruleHit, fixed, stillWrong, parseFail, noLabel, detail };
}

async function liveInfer(dir, outPath) {
  const token = process.env.MS_TOKEN || "";
  if (!token.startsWith("ms-")) throw new Error("未设置 MS_TOKEN（需以 ms- 开头的魔搭 SDK token）；请勿把 token 写进文件。");
  const files = fs.readdirSync(dir).filter((f) => f.endsWith(".jpg")).sort();
  console.log(`实时推理 ${files.length} 张 -> ${outPath}`);
  const rows = [];
  for (const f of files) {
    const id = f.replace(/\.jpg$/, "");
    const dataUrl = "data:image/jpeg;base64," + fs.readFileSync(path.join(dir, f)).toString("base64");
    let rec = { id, status: 0, ms: 0, raw: "" };
    for (let attempt = 0; attempt < 4; attempt++) {
      const t0 = Date.now();
      try {
        const res = await fetch(API, {
          method: "POST",
          headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" },
          body: JSON.stringify({ model: MODEL, messages: [{ role: "user", content: [{ type: "image_url", image_url: { url: dataUrl } }, { type: "text", text: PROMPT }] }], max_tokens: 300, temperature: 0.1 }),
        });
        const txt = await res.text();
        let msg = ""; try { msg = JSON.parse(txt).choices?.[0]?.message?.content || txt.slice(0, 150); } catch { msg = txt.slice(0, 150); }
        rec = { id, status: res.status, ms: Date.now() - t0, raw: String(msg).trim() };
        if (res.status === 200) break;
      } catch (e) { rec = { id, status: -1, ms: Date.now() - t0, raw: "NETERR " + e.message }; }
      await new Promise((r) => setTimeout(r, 6000 * (attempt + 1)));
    }
    try { const c = rec.raw.replace(/^```(?:json)?/i, "").replace(/```$/, "").trim(); rec.parsed = JSON.parse(c); } catch { rec.parsed = null; }
    rows.push(rec);
    fs.writeFileSync(outPath, JSON.stringify(rows, null, 2), "utf8");
    console.log(`${id} | ${rec.status} | ${rec.ms}ms | ${rec.parsed ? rec.parsed.scene + "/" + (rec.parsed.objects || []).length + "obj" : "PARSE_FAIL"}`);
    await new Promise((r) => setTimeout(r, 2500));
  }
  return rows;
}

// ---- 分发 ----
const OUTDIR = path.join(__ROOT, "outputs", "guide-vlm-20261207");
if (has("--score")) {
  const i = argv.indexOf("--score");
  const resultsPath = argv[i + 1], labelsPath = argv[i + 2];
  const results = JSON.parse(fs.readFileSync(resultsPath, "utf8"));
  const labels = loadLabels(labelsPath);
  score(results, labels, "规则层压测评分 (" + path.basename(resultsPath) + ")");
} else if (has("--live")) {
  const dir = getFlag("--dir") || OUTDIR;
  const labelsPath = getFlag("--labels");
  const outPath = getFlag("--out") || path.join(OUTDIR, "results_stress.json");
  (async () => {
    const results = await liveInfer(dir, outPath);
    if (labelsPath) score(results, loadLabels(labelsPath), "实时推理后评分");
    else console.log("\n(未给 --labels，跳过评分；补齐人工 scene 真值后再 --score)");
  })().catch((e) => { console.error("LIVE 失败: " + e.message); process.exit(1); });
} else {
  console.log(
    "导盲 VLM 压测脚手架\n" +
    "  离线评分: node stress_50.mjs --score <results.json> <labels.json>\n" +
    "  实时推理: set MS_TOKEN=ms-... && node stress_50.mjs --live --dir <imgs> --labels <labels.json>\n" +
    "  标签格式见 labels.example.json（id -> street|not_street）"
  );
}
