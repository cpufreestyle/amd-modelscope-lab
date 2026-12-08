# -*- coding: utf-8 -*-
# 只导出「AI预填 与 检索类别先验 不一致」的分歧项，单独成清单 + 聚焦复核页。
import json, base64, io, os
from PIL import Image

root = r"D:\ai share\repo\amd-modelscope-lab"
out_dir = os.path.join(root, "outputs", "guide-vlm-20261207")
cands = json.load(open(os.path.join(out_dir, "candidates.json"), encoding="utf-8"))
dis = [c for c in cands if c.get("scene_prefill") and c["scene_prefill"] != c.get("suggested_scene")]
dis.sort(key=lambda c: c["id"])

def b64(name, w=240, q=62):
    im = Image.open(os.path.join(out_dir, name)).convert("RGB")
    if im.width > w: im = im.resize((w, int(im.height*w/im.width)))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")

def expl(sug, pre):
    if sug == "street":
        return "本来按『街景』去搜，但 AI 看图说：这其实**不是**能走的路（多半是物件/器材特写）。"
    else:
        return "本来按『物件特写/不能走』去搜，但 AI 看图说：这其实是**能走的真实街景**（物件只是顺带出现）。"

rows = []
for c in dis:
    d = {"id": c["id"], "suggested_scene": c["suggested_scene"], "proposed_scene": c["scene_prefill"],
         "confidence": c.get("prefill_confidence",""), "reason": c.get("prefill_reason",""),
         "license": c.get("license",""), "author": c.get("author",""), "file_url": c.get("file_url","")}
    rows.append(d)
# 纯数据清单（先落盘，不含图）
json.dump({"_note":"AI预填 与 检索类别先验 不一致的分歧项，需人工看图定稿；proposed_scene=AI 建议",
           "count":len(rows),"items":rows},
          open(os.path.join(out_dir,"disagreements.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)

# 带图的复核页
cards = []
for c in rows:
    im_b64 = "data:image/jpeg;base64," + b64(c["id"]+".jpg")
    cards.append({**c, "thumb": im_b64, "explain": expl(c["suggested_scene"], c["proposed_scene"])})
payload = json.dumps(cards, ensure_ascii=False)

html = """<!doctype html><html lang="zh"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>分歧项复核（10 张）</title>
<style>
:root{--bg:#f6f7f9;--panel:#fff;--line:#e4e8ee;--ink:#1f2733;--mut:#6b7787;--warn:#d98a3c}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;padding:20px}
.wrap{max-width:1080px;margin:0 auto}h1{font-size:22px;margin:0 0 6px}
.lead{background:#fff7ec;border:1px solid #f0d8b8;border-radius:12px;padding:12px 14px;color:#8a5a1e;margin-bottom:14px}
.bar{position:sticky;top:0;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px 14px;margin-bottom:12px;display:flex;gap:14px;align-items:center;z-index:5}
.btn{border:1px solid var(--line);background:#f0f4f8;border-radius:8px;padding:7px 14px;cursor:pointer;font-weight:700}
.btn.exp{background:#2f9e6b;color:#fff;border-color:#2f9e6b}
.count{color:var(--mut);margin-right:auto}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.item{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:12px;border-left:4px solid var(--warn)}
img.t{width:100%;height:180px;object-fit:cover;border-radius:10px;border:1px solid var(--line)}
.id{font-weight:700;margin:8px 0 4px}
.ex{font-size:13.5px;color:var(--mut);margin:4px 0}
.tag{font-size:12.5px;padding:2px 8px;border-radius:20px;background:#eef2f6;color:var(--mut);margin-right:6px}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:8px;overflow:hidden;margin-top:8px}
.seg label{padding:7px 16px;cursor:pointer;font-weight:700;color:var(--mut);background:#f4f6f9;border-right:1px solid var(--line)}
.seg label:last-child{border-right:none}
.seg label.selS{background:rgba(47,158,107,.16);color:#1f7a52}
.seg label.selN{background:rgba(200,112,63,.16);color:#9a4f24}
.credit{color:#9aa7b4;font-size:12px;margin-top:6px}
</style></head><body><div class="wrap">
<h1>分歧项复核 · 共 <span id="N"></span> 张</h1>
<div class="lead">这些图 <b>AI 预填的结论 和 当初检索类别 互相打架</b>，最需要你亲自看图定夺。默认已选 AI 的建议；不同意就点另一边。全部确认后点右上「导出」，会只导出这 <span id="N2"></span> 张的 labels。</div>
<div class="bar"><span class="count">已定稿 <b id="done">0</b>/<span id="N3"></span></span><button class="btn exp" id="exp">导出 / 显示 JSON</button></div>
<div id="outwrap" style="display:none;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px;margin-bottom:12px">
  <div style="color:#1f7a52;font-weight:700;margin-bottom:6px">↓ 复制下面整段，直接贴给我就行（已自动全选；下载可能被浏览器沙箱拦截，这里一定能拿到）</div>
  <textarea id="out" readonly style="width:100%;height:240px;font:13px/1.5 monospace;border:1px solid #cfd8e3;border-radius:8px;padding:10px"></textarea>
</div>
<div class="grid" id="g"></div>
<script>
const CARDS = __PAYLOAD__;
let edits = {}; try{edits=JSON.parse(localStorage.getItem("vlm_dis_edits")||"{}")}catch(e){}
document.getElementById("N").textContent=CARDS.length;
document.getElementById("N2").textContent=CARDS.length;
document.getElementById("N3").textContent=CARDS.length;
const g=document.getElementById("g");
function val(c){return edits[c.id]!==undefined?edits[c.id]:c.proposed_scene;}
CARDS.forEach((c,i)=>{
  const el=document.createElement("div");el.className="item";el.dataset.i=i;
  el.innerHTML=`<img class="t" src="${c.thumb}"/>
   <div class="id">${c.id}</div>
   <div><span class="tag">检索先验: ${c.suggested_scene}</span><span class="tag">AI建议: ${c.proposed_scene}</span>${c.confidence==="low"?'<span class="tag" style="color:#d98a3c">低置信</span>':""}</div>
   <div class="ex">${c.explain}</div>
   <div class="seg"><label data-id="${c.id}" data-v="street">能走</label><label data-id="${c.id}" data-v="not_street">不是路</label></div>
   <div class="credit">${c.license||""}${c.author?" · "+(c.author.length>26?c.author.slice(0,26)+"…":c.author):""}</div>`;
  g.appendChild(el);
});
function paint(){
  g.querySelectorAll(".item").forEach(it=>{const c=CARDS[+it.dataset.i];const v=val(c);
   it.querySelectorAll(".seg label").forEach(lb=>lb.className=lb.dataset.v===v?(v==="street"?"selS":"selN"):"");});
  let d=Object.keys(edits).filter(k=>edits[k]!==undefined).length;document.getElementById("done").textContent=d;
}
function saveEdits(){ try{ localStorage.setItem("vlm_dis_edits",JSON.stringify(edits)); }catch(e){} }
g.querySelectorAll(".seg label").forEach(lb=>lb.onclick=()=>{edits[lb.dataset.id]=lb.dataset.v;saveEdits();paint();});
function jsonText(){ const out={"_note":"分歧项人工定稿（默认=AI建议，未改的沿用AI）"}; CARDS.forEach(c=>{out[c.id]=val(c);}); return JSON.stringify(out,null,2); }
document.getElementById("exp").onclick=()=>{
  const t=jsonText();
  const box=document.getElementById("out"), wrap=document.getElementById("outwrap");
  wrap.style.display="block"; box.value=t; box.focus(); box.setSelectionRange(0,t.length);
  try{ const blob=new Blob([t],{type:"application/json"}); const a=document.createElement("a"); a.href=URL.createObjectURL(blob); a.download="disagreements.labels.json"; a.click(); }catch(e){}
  try{ if(navigator.clipboard) navigator.clipboard.writeText(t); }catch(e){}
  wrap.scrollIntoView({behavior:"smooth"});
};
paint();
</script></body></html>"""
html = html.replace("__PAYLOAD__", payload)
dest = os.path.join(out_dir, "disagreements_review.html")
open(dest, "w", encoding="utf-8").write(html)
print("disagreements.json + disagreements_review.html; rows=" + str(len(rows)) + " html_bytes=" + str(len(html.encode("utf-8"))))
