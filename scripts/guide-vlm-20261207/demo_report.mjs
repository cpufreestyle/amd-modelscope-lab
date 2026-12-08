import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");

// demo 讲解器：把 results_demo.json 每条按「模型输出 → 规则层 → 引导语」分阶段展示，
// 可选对照 labels（scene 真值/预标）给出 模型 vs 规则 命中。
// 用法: node demo_report.mjs <results.json> [labels.json]
import fs from "node:fs";
import path from "node:path";
import { classifyScene, hazardLevel, guidance } from "./rule_layer.mjs";

const OUT = path.join(__ROOT, "outputs", "guide-vlm-20261207");
const resultsPath = process.argv[2] ? (path.isAbsolute(process.argv[2]) ? process.argv[2] : path.join(OUT, process.argv[2])) : path.join(OUT, "results_demo.json");
const labelsPath = process.argv[3] ? path.join(OUT, process.argv[3]) : null;
const labels = labelsPath ? JSON.parse(fs.readFileSync(labelsPath, "utf8")) : null;

const _parsed = JSON.parse(fs.readFileSync(resultsPath, "utf8"));
const rows = Array.isArray(_parsed) ? _parsed : [_parsed];
console.log("输入: " + path.basename(resultsPath) + "  共 " + rows.length + " 条\n");
let mHit = 0, rHit = 0, n = 0;
for (const r of rows) {
  const p = r.parsed;
  console.log("—— id: " + r.id + "  (HTTP " + r.status + ", " + r.ms + "ms)");
  if (!p) { console.log("   模型输出解析失败，跳过\n"); continue; }
  console.log("   ① 模型原始 scene : " + p.scene);
  console.log("      模型 objects   : " + (p.objects || []).join("、"));
  console.log("      模型 hazard    : " + p.hazard + " | action: " + p.action);
  const sc = classifyScene(p);
  const hz = hazardLevel(p, sc.scene);
  console.log("   ② 规则层 scene   : " + sc.scene + "  ← " + sc.reason + (sc.override ? "  (覆盖了模型)" : ""));
  console.log("      规则 危险      : L" + hz.level + " " + hz.label);
  console.log("   ③ 最终引导语     : " + guidance(p, sc.scene));
  if (labels && labels[r.id] && !r.id.startsWith("_")) {
    const gt = labels[r.id]; n++;
    const m = p.scene === gt, ro = sc.scene === gt;
    if (m) mHit++; if (ro) rHit++;
    console.log("   对照真值 " + gt + "  →  " + (m ? "模型✓" : "模型✗") + "  " + (ro ? "规则✓" : "规则✗"));
  }
  console.log("");
}
if (labels && n) {
  console.log("==================== 小集合对照（n=" + n + "）====================");
  console.log("模型 scene 命中: " + mHit + "/" + n + "   规则 scene 命中: " + rHit + "/" + n);
  console.log("(注：labels 来自 omni 预标时，这是跨模型一致性，非人工权威真值)");
}
