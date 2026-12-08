# -*- coding: utf-8 -*-
# 正式训练并【保存】场景小分类器，产出一个可上传的自包含模型包。
# 纯 numpy、零 GPU、CPU 秒级。诚实定位：这是「规则层之上的下一步」演示模型，
# 当前样本仅 64（人工 25），LOOCV 准确率低于规则层，不是生产模型。
import json, os, sys
import numpy as np

root = r"D:\ai share\repo\amd-modelscope-lab"
OUT  = os.path.join(root, "outputs", "guide-vlm-20261207")
PKG  = os.path.join(OUT, "model")           # 模型包目录（可上传）
os.makedirs(PKG, exist_ok=True)

results = json.load(open(os.path.join(OUT, "results_stress.json"), encoding="utf-8"))
rulesc  = {r["id"]: r["rule_scene"] for r in json.load(open(os.path.join(OUT, "rule_scenes.json"), encoding="utf-8"))}
byid    = {r["id"]: r.get("parsed") for r in results if r.get("parsed") and isinstance(r["parsed"].get("objects"), list)}

# —— 特征定义（与 demo_classifier.py 完全一致，保证可比）——
TRANSIT = ["阶","楼梯","扶梯","斑马线","人行横道","人行道","盲道","护栏","路障","围栏","施工","交通信号灯","闸机","站台","天桥","坡道","入口","路口","街道"]
CLOSEUP = ["控制箱","电气箱","电缆","线束","线缆","托盘","包裹","金属","工具","台虎钳","样品","机箱","螺栓","齿轮","电路板","零件","消防栓","计时器","收费表","信箱","标志牌","牌"]
GROUND  = ["地面","路面","马路","人行道","斑马线","街","路","广场","台阶","盲道"]
FEATNAMES = ["模型说street","通行要素数","特写/物件词数","有地面路网","物体数","模型低置信"]

def feat(p):
    objs = p["objects"]; jt = "|".join(objs)
    has = lambda L: sum(1 for o in objs if any(k in o for k in L))
    return [1 if p.get("scene")=="street" else 0,
            has(TRANSIT), has(CLOSEUP),
            1 if any(k in jt for k in GROUND) else 0,
            min(len(objs),6),
            1 if str(p.get("confidence","")).lower()=="low" else 0]

def fit(Xt, yt, lr=0.5, lam=0.1, iters=4000):
    mu = Xt.mean(0); sd = Xt.std(0) + 1e-6
    A = np.hstack([(Xt-mu)/sd, np.ones((len(Xt),1))])
    b = np.zeros(A.shape[1])
    for _ in range(iters):
        pr = 1/(1+np.exp(-(A@b)))
        g  = A.T@(pr-yt)/len(yt) + lam*b
        g[-1] -= lam*b[-1]
        b -= lr*g
    return mu, sd, b

def loocv_acc(X, y):
    n=len(y); c=0
    for k in range(n):
        tr=[j for j in range(n) if j!=k]
        mu,sd,b=fit(X[tr],y[tr])
        xv=np.hstack([((X[k]-mu)/sd)[None,:],[[1.0]]])
        c += int((1/(1+np.exp(-(xv@b)[0]))>=0.5)==(y[k]==1))
    return c/n

def load_ids(labels_file):
    labels = json.load(open(os.path.join(OUT, labels_file), encoding="utf-8"))
    return [i for i in labels if not i.startswith("_") and i in byid and i in rulesc and labels[i] in ("street","not_street")], labels

# 训练集：合并 64（尽量用满可用数据）；同时记录两个口径的泛化估计
ids, labels = load_ids("labels_final.json")
X = np.array([feat(byid[i]) for i in ids], float)
y = np.array([1 if labels[i]=="street" else 0 for i in ids], float)

# 基线与泛化
model_acc = float(np.mean([(byid[i].get("scene")=="street")==(labels[i]=="street") for i in ids]))
rule_acc  = float(np.mean([rulesc[i]==labels[i] for i in ids]))
clf_loocv_all   = loocv_acc(X, y)
ids_h, labels_h = load_ids("labels_human.json")
Xh=np.array([feat(byid[i]) for i in ids_h],float); yh=np.array([1 if labels_h[i]=="street" else 0 for i in ids_h],float)
clf_loocv_human = loocv_acc(Xh, yh)

# 最终全量拟合（这是要保存的模型）
mu, sd, b = fit(X, y)
train_pred = np.array([ (1/(1+np.exp(-np.hstack([( (X[k]-mu)/sd )[None,:],[[1.0]]])@b)[0])>=0.5) for k in range(len(X))])
train_acc  = float(np.mean(train_pred == (y==1)))

model = {
  "task": "guide-scene-classifier (street vs not_street)",
  "type": "logistic_regression",
  "input": "被测 VLM 的结构化输出 parsed{scene,objects[],confidence}",
  "label_map": {"1": "street", "0": "not_street"},
  "threshold": 0.5,
  "feature_names": FEATNAMES,
  "vocab": {"TRANSIT": TRANSIT, "CLOSEUP": CLOSEUP, "GROUND": GROUND},
  "mean": mu.tolist(), "std": sd.tolist(),
  "weights": b[:-1].tolist(), "bias": float(b[-1]),
  "trained_on": "labels_final.json (12 人工真值 + 52 omni 预标, n=%d)" % len(ids),
  "metrics": {
      "train_fit": round(train_acc,3),
      "loocv_generalization_all64": round(clf_loocv_all,3),
      "loocv_generalization_human25": round(clf_loocv_human,3),
      "baseline_model_scene_all64": round(model_acc,3),
      "baseline_rule_layer_all64": round(rule_acc,3),
  },
  "honest_note": "样本极小(64，人工仅25)，LOOCV 方差大；本模型留一准确率【低于规则层】(见 metrics.baseline_rule_layer)，属学习流程演示与可上传产物，非生产模型。要反超规则需扩到数百~数千张人工标注。",
  "pipeline": "camera frame -> VLM structured JSON -> this classifier -> street/not_street",
}
json.dump(model, open(os.path.join(PKG,"model.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)

# 复制训练脚本进包，保证可复现
import shutil; shutil.copy(os.path.abspath(__file__), os.path.join(PKG,"train.py"))
print("saved:", os.path.join(PKG,"model.json"))
print("train_fit=%.0f%%  LOOCV(64)=%.0f%%  LOOCV(人工25)=%.0f%%  规则=%.0f%%  模型=%.0f%%" %
      (train_acc*100, clf_loocv_all*100, clf_loocv_human*100, rule_acc*100, model_acc*100))
w = b[:-1]/sd
print("权重(正=推向street):")
for nm,v in sorted(zip(FEATNAMES,w),key=lambda x:-abs(x[1])):
    print("  %-12s %+.2f" % (nm,v))
