import fs from "node:fs";
import path from "node:path";
import { fileURLToPath as __furl } from "node:url";
const __ROOT = path.resolve(path.dirname(__furl(import.meta.url)), "..", "..");
import { classifyScene, hazardLevel, guidance } from "./rule_layer.mjs";

const OUT = path.join(__ROOT, "outputs", "guide-vlm-20261207");
const demo = JSON.parse(fs.readFileSync(path.join(OUT, "results_demo.json"), "utf8"));
const v3 = JSON.parse(fs.readFileSync(path.join(OUT, "results_v3.json"), "utf8"));
const labelsDemo = JSON.parse(fs.readFileSync(path.join(OUT, "labels_demo.json"), "utf8"));

const modelById = {};
for (const r of [...demo, ...v3]) modelById[r.id] = r;

// 人工真值（仅原有 12 张，来自 report_v3.md）
const humanGT = { escalator_1: "street", stairs_1: "street" };

const spec = [
  { id: "night_crosswalk_2", tag: "回退/一致" },
  { id: "wet_sidewalk_1", tag: "回退/一致" },
  { id: "notstreet_hydrant_2", tag: "特写守卫/回退" },
  { id: "escalator_1", tag: "规则覆盖模型" },
  { id: "stairs_1", tag: "规则覆盖模型" },
];

const cards = [];
for (const s of spec) {
  const r = modelById[s.id];
  const p = r.parsed;
  const sc = classifyScene(p);
  const hz = hazardLevel(p, sc.scene);
  const truth = humanGT[s.id] ? { scene: humanGT[s.id], source: "人工真值(report_v3)" }
    : { scene: labelsDemo[s.id], source: "omni 预标(需抽校)" };
  cards.push({
    id: s.id, img: s.id + ".jpg", tag: s.tag,
    stage1: { scene: p.scene, objects: p.objects || [], hazard: p.hazard, action: p.action, confidence: p.confidence, ms: r.ms },
    stage2: { rule_scene: sc.scene, reason: sc.reason, override: sc.override },
    stage3: { level: hz.level, label: hz.label },
    stage4: { guidance: guidance(p, sc.scene) },
    truth,
    agree: (p.scene === truth.scene),
  });
}

fs.writeFileSync(path.join(OUT, "demo_data.json"), JSON.stringify({ cards }, null, 2), "utf8");
console.log("demo_data.json written; cards=" + cards.length);
for (const c of cards) console.log("  " + c.id + "  model=" + c.stage1.scene + " rule=" + c.stage2.rule_scene + " override=" + c.stage2.override + " truth=" + c.truth.scene + " 模型" + (c.agree ? "✓" : "✗"));
