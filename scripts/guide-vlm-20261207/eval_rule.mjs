import { fileURLToPath as __furl } from "node:url";
import __p from "node:path";
const __ROOT = __p.resolve(__p.dirname(__furl(import.meta.url)), "..", "..");

// 规则层离线校验：把 results_v3.json 的结构化输出喂给 rule_layer，
// 对照 report_v3.md 里的人工真值，统计「模型 scene」与「规则 scene」各自的场景准确率。
// 用法： node eval_rule.mjs [results.json]   （默认 outputs/guide-vlm-20261207/results_v3.json）
import fs from "node:fs";
import path from "node:path";
import { evaluateParsed } from "./rule_layer.mjs";

const OUT = path.join(__ROOT, "outputs", "guide-vlm-20261207");
const srcArg = process.argv[2];
const resultsPath = srcArg && srcArg.endsWith(".json") ? srcArg : path.join(OUT, "results_v3.json");

// 人工真值（scene）：来自 report_v3.md 的「规则校验」列。
const GT = {
  barrier_1: "street",
  barrier_2: "street",
  crosswalk_1: "street",
  crosswalk_2: "street",
  escalator_1: "street",      // 报告：应为 street（户外台阶，模型误判 not_street）
  escalator_2: "not_street",  // 底部光控电器箱特写
  sidewalk_obstacle_1: "street",
  sidewalk_obstacle_2: "street",
  stairs_1: "street",         // 报告：应为 street（模型误判 not_street）
  stairs_2: "street",
  tactile_paving_1: "not_street", // 盲道砖样品特写
  tactile_paving_2: "street",
};

const rows = JSON.parse(fs.readFileSync(resultsPath, "utf8"));
const out = [];
let modelHit = 0, ruleHit = 0, n = 0;
const modelWrongButRuleRight = [];
const bothWrong = [];

console.log("id                    | 真值        | 模型scene    | 规则scene    | 规则依据            | 危险 | 引导语");
console.log("----------------------+-------------+--------------+--------------+---------------------+------|--------");
for (const r of rows) {
  const p = r.parsed;
  if (!p || !Array.isArray(p.objects)) {
    console.log(`${r.id.padEnd(21)} | PARSE_FAIL`);
    continue;
  }
  const gt = GT[r.id];
  if (gt === undefined) { console.log(`${r.id.padEnd(21)} | (无真值,跳过)`); continue; }
  n++;
  const ev = evaluateParsed(p);
  const mOk = p.scene === gt;
  const rOk = ev.rule_scene === gt;
  if (mOk) modelHit++;
  if (rOk) ruleHit++;
  if (!mOk && rOk) modelWrongButRuleRight.push(r.id);
  if (!rOk) bothWrong.push(r.id);
  out.push({ id: r.id, gt, model_scene: p.scene, ...ev, guidance: ev.guidance });
  console.log(
    `${r.id.padEnd(21)} | ${gt.padEnd(11)} | ${(p.scene || "-").padEnd(12)} | ` +
    `${ev.rule_scene.padEnd(12)} | ${ev.scene_reason.padEnd(19)} | L${ev.hazard_level} | ${ev.guidance}`
  );
}

console.log("------------------------------------------------------------------------");
console.log(`样本(有真值): ${n}`);
console.log(`模型 scene 准确率 : ${modelHit}/${n} = ${(100 * modelHit / n).toFixed(0)}%`);
console.log(`规则 scene 准确率 : ${ruleHit}/${n} = ${(100 * ruleHit / n).toFixed(0)}%`);
console.log(`规则修正模型误判  : ${modelWrongButRuleRight.length}  [${modelWrongButRuleRight.join(", ")}]`);
console.log(`规则仍错        : ${bothWrong.length}  [${bothWrong.join(", ")}]`);

fs.writeFileSync(path.join(OUT, "rule_results.json"), JSON.stringify({
  generated: new Date().toISOString(),
  source: path.basename(resultsPath),
  sample: n, model_scene_accuracy: `${modelHit}/${n}`, rule_scene_accuracy: `${ruleHit}/${n}`,
  rule_fixed_model_errors: modelWrongButRuleRight, rule_still_wrong: bothWrong, rows: out,
}, null, 2), "utf8");
console.log(`\n已写入 ${path.relative(__ROOT, path.join(OUT, "rule_results.json"))}`);
