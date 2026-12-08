import fs from "node:fs";
import path from "node:path";
import { fileURLToPath as __furl } from "node:url";
const __ROOT = path.resolve(path.dirname(__furl(import.meta.url)), "..", "..");
import { classifyScene } from "./rule_layer.mjs";

const OUT = path.join(__ROOT, "outputs", "guide-vlm-20261207");
const results = JSON.parse(fs.readFileSync(path.join(OUT, "results_stress.json"), "utf8"));
const labels = JSON.parse(fs.readFileSync(path.join(OUT, "labels_final.json"), "utf8"));

const rows = [];
for (const r of results) {
  const truth = labels[r.id];
  if (!truth || String(r.id).startsWith("_")) continue;
  const p = r.parsed; if (!p || !Array.isArray(p.objects)) continue;
  const sc = classifyScene(p);
  if (sc.scene !== truth) {
    rows.push({
      id: r.id, truth, rule_scene: sc.scene, model_scene: p.scene,
      reason: sc.reason, override: !!sc.override, model_conf: p.confidence || "",
      objects: p.objects,
    });
  }
}
fs.writeFileSync(path.join(OUT, "rulecheck_data.json"), JSON.stringify({ count: rows.length, rows }, null, 2), "utf8");
console.log("rule vs truth 不一致: " + rows.length);
rows.forEach(x => console.log("  " + x.id + "  真值=" + x.truth + " 规则=" + x.rule_scene + " 模型=" + x.model_scene + " 依据=" + x.reason));
