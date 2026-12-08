# -*- coding: utf-8 -*-
# 「规则判错」复核页：列出 rule_scene != truth 的图，让你看图定最终 scene，导出只含这些 id。
import json, base64, io, os
from PIL import Image

root = r"D:\ai share\repo\amd-modelscope-lab"
out_dir = os.path.join(root, "outputs", "guide-vlm-20261207")
data = json.load(open(os.path.join(out_dir, "rulecheck_data.json"), encoding="utf-8"))
rows = data["rows"]

def b64(name, w=260, q=64):
    im = Image.open(os.path.join(out_dir, name)).convert("RGB")
    if im.width > w: im = im.resize((w, int(im.height*w/im.width)))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")

def say(v): return "能走" if v == "street" else "不是路"

cards = []
for c in rows:
    cards.append({
        "id": c["id"], "thumb": "data:image/jpeg;base64," + b64(c["id"] + ".jpg"),
        "truth": c["truth"], "truth_say": say(c["truth"]),
        "rule": c["rule_scene"], "rule_say": say(c["rule_scene"]),
        "model": c["model_scene"], "model_say": say(c["model_scene"]),
        "reason": c["reason"], "objects": "、".join(c["objects"]),
        "note": "真值=你/omni之前定的" if not c["id"].startswith(("escalator_1","stairs_1")) else "真值=人工定稿",
    })
payload = json.dumps(cards, ensure_ascii=False)

html = """<!doctype html><html lang="zh"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>规则判错复核</title>
<style>
:root{--bg:#f6f7f9;--panel:#fff;--line:#e4e8ee;--ink:#1f2733;--mut:#6b7787;--warn:#d98a3c;--street:#2f9e6b;--ns:#c8703f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;padding:20px}
.wrap{max-width:1080px;margin:0 auto}h1{font-size:22px;margin:0 0 6px}
.lead{background:#eef6ff;border:1px solid #bcd8ff;border-radius:12px;padding:12px 14px;color:#245;margin-bottom:14px}
.bar{position:sticky;top:0;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin-bottom:12px;display:flex;gap:14px;align-items:center;z-index:5}
.btn{border:1px solid var(--line);background:#f0f4f8;border-radius:8px;padding:7px 14px;cursor:pointer;font-weight:700}
.btn.exp{background:var(--street);color:#fff;border-color:var(--street)}
.count{color:var(--mut);margin-right:auto}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}
.item{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--warn);border-radius:14px;padding:12px}
img.t{width:100%;height:180px;object-fit:cover;border-radius:10px;border:1px solid var(--line)}
.id{font-weight:700;margin:8px 0 4px}
.line{font-size:13.5px;margin:3px 0;color:var(--mut)}
.line b{color:var(--ink)}
.tag{font-size:12.5px;padding:2px 8px;border-radius:20px;background:#eef2f6;color:var(--mut);margin-right:6px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:8px;overflow:hidden;margin-top:8px}
.seg label{padding:7px 16px;cursor:pointer;font-weight:700;color:var(--mut);background:#f4f6f9;border-right:1px solid var(--line)}
.seg label:last-child{border-right:none}
.seg label.selS{background:rgba(47,158,107,.16);color:#1f7a52}
.seg label.selN{background:rgba(200,112,63,.16);color:#9a4f24}
textarea{width:100%;height:240px;font:13px/1.5 monospace;border:1px solid #cfd8e3;border-radius:8px;padding:10px}
#outwrap{display:none;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px;margin-bottom:12px}
</style></head><body><div class="wrap">
<h1>规则判错复核 · 共 <span id="N"></span> 张</h1>
<div class="lead">这些图是 <b>规则层的结论 和 当前真值 不一致</b> 的地方。有的可能规则错、有的可能当初真值(omni)错。请<b>以图为准</b>点选真实 scene；导出后我据此重算，并判断规则要不要改。默认选中“当前真值”。</div>
<div class="bar"><span class="count">已改 <b id="done">0</b>/<span id="N3"></span></span><button class="btn exp" id="exp">导出 / 显示 JSON</button></div>
<div id="outwrap"><div style="color:#1f7a52;font-weight:700;margin-bottom:6px">↓ 复制整段贴给我（已自动全选）</div><textarea id="out" readonly></textarea></div>
<div class="grid" id="g"></div>
<script>
const CARDS=__PAYLOAD__;
let edits={}; try{edits=JSON.parse(localStorage.getItem("vlm_rulecheck")||"{}")}catch(e){}
document.getElementById("N").textContent=CARDS.length; document.getElementById("N3").textContent=CARDS.length;
const g=document.getElementById("g");
function val(c){return edits[c.id]!==undefined?edits[c.id]:c.truth;}
CARDS.forEach((c,i)=>{
  const el=document.createElement("div");el.className="item";el.dataset.i=i;
  el.innerHTML=`<img class="t" src="${c.thumb}"/><div class="id">${c.id}</div>
   <div><span class="tag">当前真值: ${c.truth}</span><span class="tag">规则判: ${c.rule}</span><span class="tag">模型判: ${c.model}</span></div>
   <div class="line">规则依据：<b>${c.reason}</b></div>
   <div class="line">AI看到的objects：<b>${c.objects}</b></div>
   <div class="seg"><label data-id="${c.id}" data-v="street">能走</label><label data-id="${c.id}" data-v="not_street">不是路</label></div>`;
  g.appendChild(el);
});
function paint(){g.querySelectorAll(".item").forEach(it=>{const c=CARDS[+it.dataset.i];const v=val(c);it.querySelectorAll(".seg label").forEach(lb=>lb.className=lb.dataset.v===v?(v==="street"?"selS":"selN"):"");});let d=Object.keys(edits).length;document.getElementById("done").textContent=d;}
g.querySelectorAll(".seg label").forEach(lb=>lb.onclick=()=>{edits[lb.dataset.id]=lb.dataset.v;try{localStorage.setItem("vlm_rulecheck",JSON.stringify(edits))}catch(e){};paint();});
document.getElementById("exp").onclick=()=>{const out={"_note":"规则判错项·人工以图定稿"};CARDS.forEach(c=>out[c.id]=val(c));const t=JSON.stringify(out,null,2);const box=document.getElementById("out"),w=document.getElementById("outwrap");w.style.display="block";box.value=t;box.focus();box.setSelectionRange(0,t.length);try{const b=new Blob([t],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(b);a.download="rulecheck.labels.json";a.click();}catch(e){}try{if(navigator.clipboard)navigator.clipboard.writeText(t);}catch(e){}w.scrollIntoView({behavior:"smooth"});};
paint();
</script></body></html>"""
html = html.replace("__PAYLOAD__", payload)
open(os.path.join(out_dir, "rulecheck_review.html"), "w", encoding="utf-8").write(html)
print("rulecheck_review.html rows=" + str(len(rows)) + " bytes=" + str(len(html.encode("utf-8"))))
