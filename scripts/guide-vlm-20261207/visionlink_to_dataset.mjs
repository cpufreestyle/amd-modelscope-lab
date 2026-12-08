import fs from "node:fs";
import path from "node:path";
import { fileURLToPath as __furl } from "node:url";
const __ROOT = path.resolve(path.dirname(__furl(import.meta.url)), "..", "..");

// 读 VisionLink SessionTelemetry 导出的 JSONL，转成本数据集可用的标签 + 清单。
// 用法: node visionlink_to_dataset.mjs <telemetry.jsonl>
// 产出(outputs/guide-vlm-20261207/): labels.auto.json / labels.review.json / visionlink_manifest.json
import { classifyScene } from "./rule_layer.mjs";

const OUT = path.join(__ROOT, "outputs", "guide-vlm-20261207");
const file = process.argv[2];
if (!file || !fs.existsSync(file)) {
  console.log("用法: node visionlink_to_dataset.mjs <telemetry.jsonl>");
  console.log("JSONL 每行一个事件（见 visionlink-integration.md §3）：");
  console.log('  {"ts":..,"session":..,"mode":1,"engine":"stepfun","image_sha256":..,"image_path":..,"model_output":"..","parsed":{scene,objects,hazard,action},"feedback":"agree|reject|null","user_ref":..}');
  process.exit(0);
}

// mode 1(障碍物)/3(场景) 才产 scene 标签；2/4 跳过
const SCENE_MODES = new Set([1, 3]);
const seen = new Set();
const auto = {};      // feedback=agree → 自动定稿
const review = {};    // reject / 无反馈 / 缺 parsed → 进复核
const manifest = [];
let n = 0, agree = 0, reject = 0, none = 0, dup = 0, noScene = 0;

for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
  if (!line.trim()) continue;
  let e; try { e = JSON.parse(line); } catch { continue; }
  n++;
  if (!SCENE_MODES.has(e.mode)) continue;
  const key = e.image_sha256 || e.image_path;
  if (key && seen.has(key)) { dup++; continue; }
  if (key) seen.add(key);

  const p = e.parsed || {};
  const modelScene = p.scene && (p.scene === "street" || p.scene === "not_street") ? p.scene : null;
  const ruleScene = (p.objects) ? classifyScene(p).scene : null;

  manifest.push({
    id: "vl_" + (e.image_sha256 || key || n).slice(0, 12),
    ts: e.ts, session: e.session, mode: e.mode, engine: e.engine,
    image_sha256: e.image_sha256, local_path: e.image_path,
    model_scene: modelScene, rule_scene: ruleScene, feedback: e.feedback || null,
    model_output: (e.model_output || "").slice(0, 120),
    license: "self-collected (Rokid VisionLink)",
  });

  if (!modelScene && !ruleScene) { noScene++; continue; }
  const best = modelScene || ruleScene; // 有结构化就用模型 scene，规则作后备
  if (e.feedback === "agree") { auto[idOf(e, n)] = best; agree++; }
  else if (e.feedback === "reject") { review[idOf(e, n)] = ""; reject++; }  // 值留空，人工填
  else { review[idOf(e, n)] = best; none++; } // 无反馈：预填但标待核
}

function idOf(e, i) { return "vl_" + (e.image_sha256 || e.session || "x").slice(0, 12) + "_" + i; }

const wrap = (o, note) => ({ _note: note, ...o });
fs.writeFileSync(path.join(OUT, "labels.auto.json"), JSON.stringify(wrap(auto, "VisionLink feedback=agree 自动定稿；可直接并入 labels"), null, 2), "utf8");
fs.writeFileSync(path.join(OUT, "labels.review.json"), JSON.stringify(wrap(review, "VisionLink 待复核（reject 值空需填；无反馈预填需抽校）→ 用 labels_review.html"), null, 2), "utf8");
fs.writeFileSync(path.join(OUT, "visionlink_manifest.json"), JSON.stringify({ generated: new Date().toISOString(), events: n, rows: manifest }, null, 2), "utf8");

console.log("读入事件=" + n + "  去重跳过=" + dup + "  无scene信号=" + noScene);
console.log("自动定稿(agree)=" + agree + "   待复核(reject)=" + reject + "   无反馈(预填待校)=" + none);
console.log("→ labels.auto.json / labels.review.json / visionlink_manifest.json");
