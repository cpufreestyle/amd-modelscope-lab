import fs from "node:fs";
import path from "node:path";
import { fileURLToPath as __furl } from "node:url";
const __ROOT = path.resolve(path.dirname(__furl(import.meta.url)), "..", "..");
import { classifyScene } from "./rule_layer.mjs";
const OUT = path.join(__ROOT, "outputs", "guide-vlm-20261207");
const results = JSON.parse(fs.readFileSync(path.join(OUT, "results_stress.json"), "utf8"));
const arr = Array.isArray(results) ? results : [results];
const out = arr.filter(r => r.parsed && Array.isArray(r.parsed.objects))
  .map(r => ({ id: r.id, rule_scene: classifyScene(r.parsed).scene, model_scene: r.parsed.scene }));
fs.writeFileSync(path.join(OUT, "rule_scenes.json"), JSON.stringify(out, null, 2), "utf8");
console.log("rule_scenes.json rows=" + out.length);
