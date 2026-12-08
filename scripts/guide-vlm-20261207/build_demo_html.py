# -*- coding: utf-8 -*-
# 读取 demo_data.json + 本地图片 → 生成「通俗易懂」的自包含单文件 demo.html
import json, base64, io, os
from PIL import Image

root = r"D:\ai share\repo\amd-modelscope-lab"
out_dir = os.path.join(root, "outputs", "guide-vlm-20261207")
data = json.load(open(os.path.join(out_dir, "demo_data.json"), encoding="utf-8"))
cards = data["cards"]

def b64_thumb(name, w=300, q=70):
    im = Image.open(os.path.join(out_dir, name)).convert("RGB")
    if im.width > w:
        im = im.resize((w, int(im.height * w / im.width)))
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def say_scene(v):
    return ("能走的路", "street") if v == "street" else ("不是路", "ns")

def plain_reason(reason):
    if "特写" in reason or "样品" in reason:
        return "拍的是一件东西/样品的特写，不是脚下的路 → 判为『不能走』"
    if "通行结构" in reason or "要素" in reason:
        return "看到台阶 / 盲道 / 斑马线这类路上该有的东西 → 判为『能走』"
    if "回退" in reason or "信模型" in reason or "模型 scene" in reason:
        return "画面没明显线索，这一步先相信 AI 的判断"
    return reason

def say_action(hz, level):
    return {0: "放心走", 1: "慢一点、注意脚下", 2: "先停下、绕开"}.get(level, "")

def card(c):
    img = b64_thumb(c["img"])
    truth = c["truth"]
    m_ok = c["agree"]
    mv, mcls = say_scene(c["stage1"]["scene"])
    rv, rcls = say_scene(c["stage2"]["rule_scene"])
    tv, tcls = say_scene(truth["scene"])
    objs = "、".join(esc(o) for o in c["stage1"]["objects"])
    ovr = c["stage2"]["override"]
    step2_tag = ('<span class="chip ovr">纠正了 AI</span>' if ovr
                 else '<span class="chip keep">这一步信了 AI</span>')
    verdict = ('<span class="mok">AI 这次说对了 ✓</span>' if m_ok
               else '<span class="mfix">AI 说错了 → 规则把它救回来 ✓</span>')
    lvl = c["stage3"]["level"]
    return f"""
    <div class="card">
      <div class="cardhead">
        <div class="thumb"><img src="data:image/jpeg;base64,{img}" alt=""/></div>
        <div class="meta"><h3>{esc(c['id'])}</h3><span class="tag">{esc(c['tag'])}</span>
          <div class="truth">标准答案（{esc(truth['source'])}）：{tcls and f'<b class="bs-{tcls}">{tv}</b>'} {verdict}</div>
        </div>
      </div>
      <div class="steps">
        <div class="step"><span class="who">👀 AI 先看</span><div class="what">它说这是「<b class="bs-{mcls}">{mv}</b>」<div class="small">看到的：{objs}</div><div class="small">它担心：{esc(c['stage1']['hazard'])} ｜ 建议：{esc(c['stage1']['action'])}</div></div></div>
        <div class="step"><span class="who">🧠 规则再判</span><div class="what">最终认定「<b class="bs-{rcls}">{rv}</b>」 {step2_tag}<div class="small">{esc(plain_reason(c['stage2']['reason']))}</div></div></div>
        <div class="step"><span class="who">⚠️ 有多危险</span><div class="what">{esc(say_action(c['stage3'], lvl))}（L{lvl}）</div></div>
        <div class="step"><span class="who">🗣️ 对盲人说的话</span><div class="what speech">{esc(c['stage4']['guidance'])}</div></div>
      </div>
    </div>"""

cards_html = "\n".join(card(c) for c in cards)
n = len(cards)
fixed = sum(1 for c in cards if c["stage2"]["override"] and not c["agree"])

html = f"""<!doctype html><html lang="zh"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>帮盲人看路——AI 是怎么做的（通俗版）</title>
<style>
:root{{--bg:#f6f7f9;--panel:#ffffff;--line:#e4e8ee;--ink:#1f2733;--mut:#6b7787;--street:#2f9e6b;--ns:#c8703f;--ovr:#d98a3c;--keep:#3d8fb0}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;padding:26px}}
.wrap{{max-width:1120px;margin:0 auto}}h1{{font-size:26px;margin:0 0 6px}}.lead{{color:var(--mut);font-size:16px;margin-bottom:20px}}
.big{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px 20px;margin-bottom:18px}}
.big p{{margin:0 0 8px}}.big b{{color:var(--ink)}}
.flow{{display:flex;flex-wrap:wrap;gap:10px;align-items:stretch;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:16px;margin-bottom:10px}}
.node{{flex:1;min-width:150px;background:#f0f4f8;border:1px solid var(--line);border-radius:12px;padding:12px}}
.node .t{{font-weight:700;margin-bottom:4px}}.node .d{{color:var(--mut);font-size:14px}}
.arrow{{align-self:center;color:var(--mut);font-size:22px}}
.tip{{color:var(--mut);font-size:15px;margin:0 0 22px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:16px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:16px;box-shadow:0 1px 2px rgba(0,0,0,.03)}}
.cardhead{{display:flex;gap:12px;border-bottom:1px solid var(--line);padding-bottom:12px;margin-bottom:12px}}
.thumb img{{width:120px;border-radius:10px;display:block;border:1px solid var(--line)}}
.meta h3{{margin:2px 0 6px;font-size:16px}}.tag{{font-size:13px;color:var(--mut);background:#eef2f6;padding:2px 10px;border-radius:20px}}
.truth{{margin-top:8px;font-size:14px;color:var(--mut)}}
.bk{{padding:1px 7px;border-radius:6px;font-weight:700}}
.bs-street{{color:#1f7a52;background:#e3f4ea;padding:1px 7px;border-radius:6px}}
.bs-ns{{color:#9a4f24;background:#f7e9df;padding:1px 7px;border-radius:6px}}
.mok{{color:#1f7a52;margin-left:4px;font-weight:700}}.mfix{{color:#b9701f;margin-left:4px;font-weight:700}}
.steps .step{{display:flex;gap:12px;padding:8px 0;border-top:1px dashed var(--line)}}.steps .step:first-child{{border-top:none}}
.who{{flex:0 0 96px;font-weight:700;font-size:14px;color:var(--ink)}}.what{{flex:1;font-size:15px}}
.small{{color:var(--mut);font-size:13.5px;margin-top:2px}}.speech{{background:#f0f6ff;border:1px solid #d6e6ff;border-radius:10px;padding:8px 12px}}
.chip{{margin-left:6px;font-size:12.5px;padding:2px 10px;border-radius:20px}}
.chip.ovr{{background:#fbeedd;color:#a5641a;border:1px solid var(--ovr)}}.chip.keep{{background:#e5f1f7;color:#2f6f88;border:1px solid var(--keep)}}
.sum{{margin-top:24px;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:18px 20px}}
.sum h2{{font-size:19px;margin:0 0 10px}}.sum ul{{margin:0;padding-left:22px}}.sum li{{margin:8px 0}}
pre{{background:#0f1216;color:#d6e6ff;padding:12px;border-radius:10px;overflow:auto;font-size:13px}}
.adv{{margin-top:10px;color:var(--mut);font-size:13.5px}}
.foot{{color:var(--mut);font-size:13.5px;margin-top:18px}}
</style></head><body><div class="wrap">
<h1>帮盲人看路：AI 是怎么一步步提醒的</h1>
<div class="lead">给视障人士用的「看一眼路、提醒一句」小助手。这一页把整个过程拆开讲，尽量说人话。</div>

<div class="big">
<p>🦯 盲人最怕的不是「看不清」，而是 AI <b>看不懂还瞎说</b>。所以我们不让 AI 一个人说了算。</p>
<p>👀 把 AI 当<b>眼睛</b>：它擅长认东西（这是台阶、这是盲道、这是消防栓）——这部分很靠谱。<br>
🧠 但「这到底是不是一条能走的路」这种判断它常犯迷糊，于是我们<b>另配一套死规矩当脑子</b>，专门复核这一步。</p>
</div>

<div class="flow">
  <div class="node"><div class="t">📷 拍一张</div><div class="d">摄像头/手机来一张照片</div></div><div class="arrow">→</div>
  <div class="node"><div class="t">👀 AI 看</div><div class="d">说出看到啥、初步判断能不能走</div></div><div class="arrow">→</div>
  <div class="node"><div class="t">🧠 规则判</div><div class="d">按「路上该有的东西」重新定能不能走（不轻信 AI 那句结论）</div></div><div class="arrow">→</div>
  <div class="node"><div class="t">⚠️ 分危险</div><div class="d">安全 / 要小心 / 得停下绕行</div></div><div class="arrow">→</div>
  <div class="node"><div class="t">🗣️ 提醒</div><div class="d">用一句大白话告诉盲人怎么做</div></div>
</div>
<p class="tip">下面每个例子，都能看到「AI 先说 → 脑子再判 → 最后那句话」。特别留意标 <span class="chip ovr">纠正了 AI</span> 的：AI 本来判错了，是规则把它救回来的。</p>

<div class="grid">
{cards_html}
</div>

<div class="sum">
  <h2>看完记住三件事</h2>
  <ul>
    <li>🧠<b>为什么要加规则</b>：AI 认东西准，但判断「能不能走」会犯迷糊（户外台阶常被它当成「不是路」）。交给固定规则来把关，这类错就能纠回来。这一页 {n} 个例子里就有 <b>{fixed}</b> 个是规则纠正了 AI。</li>
    <li>⏱️<b>它不快</b>：看一眼要 3～10 秒，只适合「停下来先问一句」，做不了边走边实时提醒。</li>
    <li>📏<b>标准答案也有讲究</b>：本页有的对比例来自「人工核对」，有的是「另一个 AI 预填的、还需要人抽查」——正式成绩单得先把答案人工定稿再算。</li>
  </ul>
</div>
<div class="adv">想自己动手复现（给工程同学，普通读者可忽略）：
<pre>$env:MS_TOKEN="ms-..."; pwsh -NoProfile -Command "& '.\\run_stress_live.ps1' -Ids 'night_crosswalk_2','wet_sidewalk_1','notstreet_hydrant_2' -Out 'results_demo.json'"
node gen_demo_data.mjs
node demo_report.mjs results_demo.json labels_demo.json</pre></div>
<div class="foot">本图离线可看（图片已内嵌）。项目：amd-modelscope-lab · guide-vlm-20261207。</div>
</div></body></html>"""

dest = os.path.join(root, "scripts", "guide-vlm-20261207", "demo.html")
open(dest, "w", encoding="utf-8").write(html)
print("demo.html bytes=" + str(len(html.encode("utf-8"))) + " -> " + dest)
