# -*- coding: utf-8 -*-
# 轻量分类器 demo：从模型结构化输出造特征，训练 logistic regression，留一交叉验证(LOOCV)。
# 纯 numpy，零 GPU、秒级；目的是演示「规则天花板之上」的下一步，不是生产模型。
import json, os
import numpy as np

root = r"D:\ai share\repo\amd-modelscope-lab"
OUT = os.path.join(root, "outputs", "guide-vlm-20261207")

results = json.load(open(os.path.join(OUT, "results_stress.json"), encoding="utf-8"))
rulesc = {r["id"]: r["rule_scene"] for r in json.load(open(os.path.join(OUT, "rule_scenes.json"), encoding="utf-8"))}
byid = {r["id"]: r.get("parsed") for r in results if r.get("parsed") and isinstance(r["parsed"].get("objects"), list)}

# 特征词表（与 rule_layer 的意图一致，独立定义，避免依赖 JS）
TRANSIT = ["阶","楼梯","扶梯","斑马线","人行横道","人行道","盲道","护栏","路障","围栏","施工","交通信号灯","闸机","站台","天桥","坡道","入口","路口","街道"]
CLOSEUP = ["控制箱","电气箱","电缆","线束","线缆","托盘","包裹","金属","工具","台虎钳","样品","机箱","螺栓","齿轮","电路板","零件","消防栓","计时器","收费表","信箱","标志牌","牌"]
GROUND  = ["地面","路面","马路","人行道","斑马线","街","路","广场","台阶","盲道"]
def feat(p):
    objs = p["objects"]
    jt = "|".join(objs)
    has = lambda L: sum(1 for o in objs if any(k in o for k in L))
    return [1 if p.get("scene")=="street" else 0,
            has(TRANSIT), has(CLOSEUP),
            1 if any(k in jt for k in GROUND) else 0,
            min(len(objs),6),
            1 if str(p.get("confidence","")).lower()=="low" else 0]
FEATNAMES = ["模型说street","通行要素数","特写/物件词数","有地面路网","物体数","模型低置信"]

def run(labels_file, title):
    labels = json.load(open(os.path.join(OUT, labels_file), encoding="utf-8"))
    ids = [i for i in labels if not i.startswith("_") and i in byid and i in rulesc and labels[i] in ("street","not_street")]
    X = np.array([feat(byid[i]) for i in ids], float)
    y = np.array([1 if labels[i]=="street" else 0 for i in ids], float)
    n = len(ids)
    # baselines
    model_acc = np.mean([ (byid[i].get("scene")=="street") == (labels[i]=="street") for i in ids])
    rule_acc  = np.mean([ rulesc[i]==labels[i] for i in ids])
    # LOOCV logistic regression (标准差/均值只用训练折，防泄漏)
    def fit(Xt,yt,Xv=None):
        mu=Xt.mean(0); sd=Xt.std(0)+1e-6
        A=np.hstack([((Xt-mu)/sd), np.ones((len(Xt),1))]); b=np.zeros(A.shape[1]); lr=0.5; lam=0.1
        for _ in range(4000):
            z=A@b; pr=1/(1+np.exp(-z)); g=A.T@(pr-yt)/len(yt) + lam*b; g[-1]-=lam*b[-1]; b-=lr*g
        return (mu,sd,b)
    correct=0
    for k in range(n):
        tr=[j for j in range(n) if j!=k]
        mu,sd,b=fit(X[tr],y[tr])
        xv=np.hstack([( (X[k]-mu)/sd )[None,:], [[1.0]]])
        p=1/(1+np.exp(-(xv@b)[0]))
        correct += int((p>=0.5)==(y[k]==1))
    clf_acc = correct/n
    # 全量拟合权重（可解释）
    mu,sd,b=fit(X,y)
    w=b[:-1]/sd
    print(f"\n===== {title}  (n={n}) =====")
    print(f"  模型 scene  : {model_acc*100:.0f}%")
    print(f"  规则 scene  : {rule_acc*100:.0f}%")
    print(f"  分类器 LOOCV: {clf_acc*100:.0f}%")
    print("  学到权重(正=推向street):")
    for name,v in sorted(zip(FEATNAMES,w), key=lambda x:-abs(x[1])):
        print(f"    {name:<12} {v:+.2f}")
    return dict(n=n, model=round(model_acc,3), rule=round(rule_acc,3), clf=round(clf_acc,3))

r_human = run("labels_human.json", "人工确认真值 25 张（权威，但含选择偏差）")
r_all   = run("labels_final.json", "合并 64 张（含 omni 预标，偏乐观）")
json.dump({"human":r_human,"all":r_all}, open(os.path.join(OUT,"classifier_demo.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("\n提示：样本很小(25/64)，LOOCV 方差大，别把这个准确率当产品指标——它只演示『规则到顶后，用同样特征训练一个小分类器』的做法，且全程 CPU。")
