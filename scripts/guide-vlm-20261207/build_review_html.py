# -*- coding: utf-8 -*-
# 生成「52 张候选」的交互复核页：缩略图内嵌、可点选纠正、一键导出 labels.json。
import json, base64, io, os
from PIL import Image

root = r"D:\ai share\repo\amd-modelscope-lab"
out_dir = os.path.join(root, "outputs", "guide-vlm-20261207")
cands = json.load(open(os.path.join(out_dir, "candidates.json"), encoding="utf-8"))
cands = [c for c in cands if c.get("scene_prefill")]

def b64(name, w=220, q=60):
    im = Image.open(os.path.join(out_dir, name)).convert("RGB")
    if im.width > w:
        im = im.resize((w, int(im.height * w / im.width)))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")

cards = []
for c in cands:
    cards.append({
        "id": c["id"],
        "thumb": "data:image/jpeg;base64," + b64(c["id"] + ".jpg"),
        "prefill": c.get("scene_prefill", ""),
        "conf": c.get("prefill_confidence", ""),
        "reason": c.get("prefill_reason", ""),
        "suggested": c.get("suggested_scene", ""),
        "license": c.get("license", ""),
        "author": c.get("author", ""),
        "url": c.get("file_url", ""),
    })
cards.sort(key=lambda x: (x["prefill"] == x["suggested"], x["conf"] != "low", x["id"]))
payload = json.dumps(cards, ensure_ascii=False)

html = """<!doctype html><html lang="zh"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>场景标签复核（52 张）</title>
<style>
:root{--bg:#f6f7f9;--panel:#fff;--line:#e4e8ee;--ink:#1f2733;--mut:#6b7787;--street:#2f9e6b;--ns:#c8703f;--warn:#d98a3c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;padding:20px}
.wrap{max-width:1240px;margin:0 auto}h1{font-size:22px;margin:0 0 4px}.lead{color:var(--mut);margin-bottom:14px}
.bar{position:sticky;top:0;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin-bottom:14px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;z-index:5}
.stat{font-size:14px}.stat b{font-size:16px}
.btn{border:1px solid var(--line);background:#f0f4f8;border-radius:8px;padding:7px 12px;cursor:pointer;font-size:14px}
.btn.on{background:#1f2733;color:#fff;border-color:#1f2733}
.btn.exp{background:var(--street);color:#fff;border-color:var(--street);font-weight:700}
.spacer{flex:1}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}
.item{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px}
.item.dis{border-color:var(--warn);box-shadow:0 0 0 1px var(--warn) inset}
.item.lowc .conf{color:var(--warn);font-weight:700}
img.t{width:100%;height:150px;object-fit:cover;border-radius:8px;border:1px solid var(--line);display:block}
.h{display:flex;justify-content:space-between;align-items:center;margin:6px 0 2px}
.id{font-weight:700;font-size:13.5px}
.pill{font-size:11.5px;padding:1px 8px;border-radius:20px;background:#eef2f6;color:var(--mut)}
.disflag{font-size:11.5px;color:var(--warn);font-weight:700}
.row{display:flex;gap:6px;align-items:center;margin-top:6px;font-size:13.5px}
.k{color:var(--mut);flex:0 0 62px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:8px;overflow:hidden;margin-top:6px}
.seg label{padding:6px 14px;cursor:pointer;font-weight:700;font-size:14px;color:var(--mut);background:#f4f6f9;border-right:1px solid var(--line)}
.seg label:last-child{border-right:none}
.seg input{display:none}
.seg input:checked + span{}
.seg label.selS{background:rgba(47,158,107,.16);color:#1f7a52}
.seg label.selN{background:rgba(200,112,63,.16);color:#9a4f24}
.reason{color:var(--mut);font-size:12.5px;margin-top:4px}
.credit{color:#9aa7b4;font-size:11.5px;margin-top:4px}
a.src{color:#3d8fb0;font-size:12px;text-decoration:none}
.hidden{display:none!important}
.foot{color:var(--mut);font-size:13px;margin-top:16px}
</style></head><body><div class="wrap">
<h1>场景标签复核 · 52 张候选</h1>
<div class="lead">下面是 <b>另一个视觉模型(omni)预填</b>的「能不能走」判断，<b>不是最终答案</b>。请逐张看图核对，点下面的按钮改成正确的；<b>橙框=和检索类别不一致</b>、<b>橙字=模型自己也没把握(低置信)</b>，优先看这些。改完点「导出」拿走 labels.json。</div>
<div class="bar">
  <span class="stat">能走 <b id="cs">0</b> ｜ 不是路 <b id="cn">0</b> ｜ 已改 <b id="ch">0</b></span>
  <span class="spacer"></span>
  <button class="btn f on" data-f="all">全部</button>
  <button class="btn f" data-f="dis">只看分歧</button>
  <button class="btn f" data-f="low">只看低置信</button>
  <button class="btn f" data-f="street">只看“能走”</button>
  <button class="btn f" data-f="not_street">只看“不是路”</button>
  <button class="btn" id="acc">全部采用AI预填</button>
  <button class="btn exp" id="exp">导出 / 显示 JSON</button>
</div>
<div id="outwrap" style="display:none;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px;margin-bottom:14px">
  <div style="color:#1f7a52;font-weight:700;margin-bottom:6px">↓ 复制下面整段贴给我即可（已自动全选；沙箱里下载可能被拦，这里一定能拿到）</div>
  <textarea id="out" readonly style="width:100%;height:260px;font:13px/1.5 monospace;border:1px solid #cfd8e3;border-radius:8px;padding:10px"></textarea>
</div>
<div class="grid" id="g"></div>
<div class="foot">本页自动生成（图内嵌，离线可看）。改动存在本地浏览器，刷新不丢；要保存请点「导出」。credit 显示许可/作者，投稿时需保留署名。</div>
</div>
<script>
const CARDS = __PAYLOAD__;
let edits = {};
try{ edits = JSON.parse(localStorage.getItem("vlm_labels_edits")||"{}"); }catch(e){}
const g = document.getElementById("g");
function val(c){ return edits[c.id]!==undefined? edits[c.id] : c.prefill; }
function build(){
  g.innerHTML="";
  CARDS.forEach((c,i)=>{
    const dis = c.prefill!==c.suggested;
    const low = c.conf==="low";
    const el=document.createElement("div");
    el.className="item"+(dis?" dis":"")+(low?" lowc":"");
    el.dataset.i=i;
    el.innerHTML=`<img class="t" src="${c.thumb}"/>
      <div class="h"><span class="id">${c.id}</span><span class="pill">先验:${c.suggested}</span>${dis?'<span class="disflag">分歧</span>':""}</div>
      <div class="row"><span class="k">AI预填</span><span>${c.prefill}</span><span class="pill conf">置信:${c.conf}</span></div>
      <div class="reason">${c.reason||""}</div>
      <div class="seg">
        <label data-id="${c.id}" data-v="street" class="${val(c)==='street'?'selS':''}">能走</label>
        <label data-id="${c.id}" data-v="not_street" class="${val(c)==='not_street'?'selN':''}">不是路</label>
      </div>
      <div class="credit">${c.license||""}${c.author? " · "+(c.author.length>24?c.author.slice(0,24)+"…":c.author):""} <a class="src" href="${c.url}" target="_blank">原图↗</a></div>`;
    g.appendChild(el);
  });
  g.querySelectorAll(".seg label").forEach(lb=>{
    lb.onclick=()=>{ edits[lb.dataset.id]=lb.dataset.v; try{localStorage.setItem("vlm_labels_edits",JSON.stringify(edits));}catch(e){}; renderStates(); stats(); };
  });
  applyFilter(); stats();
}
function renderStates(){
  g.querySelectorAll(".item").forEach(it=>{
    const c=CARDS[+it.dataset.i]; const v=val(c);
    it.querySelectorAll(".seg label").forEach(lb=>{
      lb.className = lb.dataset.v===v ? (v==="street"?"selS":"selN") : "";
    });
  });
}
function stats(){
  let s=0,n=0,changed=0;
  CARDS.forEach(c=>{ const v=val(c); if(v==="street")s++; else n++; if(edits[c.id]!==undefined && edits[c.id]!==c.prefill) changed++; });
  document.getElementById("cs").textContent=s; document.getElementById("cn").textContent=n; document.getElementById("ch").textContent=changed;
}
let filter="all";
function applyFilter(){
  g.querySelectorAll(".item").forEach(it=>{
    const c=CARDS[+it.dataset.i]; const v=val(c); let show=true;
    if(filter==="dis") show = (c.prefill!==c.suggested);
    else if(filter==="low") show = (c.conf==="low");
    else if(filter==="street") show = (v==="street");
    else if(filter==="not_street") show = (v==="not_street");
    it.classList.toggle("hidden", !show);
  });
}
document.querySelectorAll(".btn.f").forEach(b=>b.onclick=()=>{
  document.querySelectorAll(".btn.f").forEach(x=>x.classList.remove("on")); b.classList.add("on"); filter=b.dataset.f; applyFilter();
});
document.getElementById("acc").onclick=()=>{ edits={}; try{localStorage.setItem("vlm_labels_edits","{}");}catch(e){}; renderStates(); stats(); applyFilter(); };
document.getElementById("exp").onclick=()=>{
  const out={"_note":"人工核对后的 scene 定稿（基于 omni 预填，逐张确认/纠正）","_generated_by":"labels_review.html"};
  CARDS.forEach(c=>{ out[c.id]=val(c); });
  const t=JSON.stringify(out,null,2);
  const box=document.getElementById("out"), wrap=document.getElementById("outwrap");
  wrap.style.display="block"; box.value=t; box.focus(); box.setSelectionRange(0,t.length);
  try{ const blob=new Blob([t],{type:"application/json"}); const a=document.createElement("a"); a.href=URL.createObjectURL(blob); a.download="labels.json"; a.click(); }catch(e){}
  try{ if(navigator.clipboard) navigator.clipboard.writeText(t); }catch(e){}
  wrap.scrollIntoView({behavior:"smooth"});
};
build();
</script></body></html>"""

html = html.replace("__PAYLOAD__", payload)
dest = os.path.join(out_dir, "labels_review.html")
open(dest, "w", encoding="utf-8").write(html)
print("labels_review.html bytes=" + str(len(html.encode("utf-8"))) + " cards=" + str(len(cards)) + " -> " + dest)
