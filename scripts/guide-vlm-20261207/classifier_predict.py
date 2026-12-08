# -*- coding: utf-8 -*-
"""独立推理：读取同目录 model.json，把被测 VLM 的结构化输出 parsed 判成 street / not_street。
仅依赖 numpy（无 sklearn/torch），CPU 毫秒级。

用法:
    python predict.py '{"scene":"street","objects":["盲道","台阶","行人"],"confidence":"high"}'
或作为库:
    from predict import predict_scene
    label, prob = predict_scene(parsed_dict)
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

def _load():
    m = json.load(open(os.path.join(HERE, "model.json"), encoding="utf-8"))
    v = m["vocab"]
    return m, v["TRANSIT"], v["CLOSEUP"], v["GROUND"]

def _feat(parsed, TRANSIT, CLOSEUP, GROUND):
    objs = parsed.get("objects", []) or []
    jt = "|".join(objs)
    def has(L): return sum(1 for o in objs if any(k in o for k in L))
    return np.array([
        1 if parsed.get("scene") == "street" else 0,
        has(TRANSIT), has(CLOSEUP),
        1 if any(k in jt for k in GROUND) else 0,
        min(len(objs), 6),
        1 if str(parsed.get("confidence", "")).lower() == "low" else 0,
    ], float)

def predict_scene(parsed, model=None):
    m, T, C, G = model if model else _load()
    mu = np.array(m["mean"]); sd = np.array(m["std"])
    w  = np.array(m["weights"]); b0 = m["bias"]
    x  = _feat(parsed, T, C, G)
    z  = ((x - mu) / sd) @ w + b0
    prob_street = 1 / (1 + np.exp(-z))
    label = "street" if prob_street >= m.get("threshold", 0.5) else "not_street"
    return label, float(prob_street)

def _main():
    m, T, C, G = _load()
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        parsed = json.loads(arg) if arg.strip().startswith("{") else json.load(open(arg, encoding="utf-8"))
        label, p = predict_scene(parsed, (m, T, C, G))
        print(json.dumps({"label": label, "prob_street": round(p, 4)}, ensure_ascii=False))
    else:
        print("model:", m["task"])
        print("honest:", m["honest_note"])
        print("metrics:", json.dumps(m["metrics"], ensure_ascii=False))
        print("示例:", json.dumps({"label": predict_scene({"scene":"street","objects":["盲道","台阶"],"confidence":"high"}, (m,T,C,G))[0]}))

if __name__ == "__main__":
    _main()
