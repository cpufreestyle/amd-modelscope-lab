# -*- coding: utf-8 -*-
# 生成覆盖全部 64 张的 IMAGE-CREDITS.md（署名 + 许可 + 来源链接）。
# 52 张取自 candidates.json；12 张原图调 Commons API 补作者。走系统代理。
import os, json, urllib.parse, urllib.request, re

D = r"D:\ai share\repo\amd-modelscope-lab\outputs\guide-vlm-20261207"
PROXY = "http://127.0.0.1:7897"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({"https": PROXY, "http": PROXY}))

def commons_page(title):
    if not title.startswith("File:"): title = "File:" + title
    return "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))

def get_author(titles):
    # 批量取 extmetadata(Artist/LicenseShortName)
    q = "File:" + "|File:".join(t.replace("File:", "") for t in titles)
    url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json"
           "&prop=imageinfo&iiprop=ExtMetadata&titles=" + urllib.parse.quote(q))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "qw"})
        data = json.loads(opener.open(req, timeout=30).read().decode("utf-8"))
        out = {}
        for pg in data["query"]["pages"].values():
            t = pg["title"]
            ii = pg.get("imageinfo", [{}])[0].get("extmetadata", {})
            artist = re.sub("<[^>]+>", "", ii.get("Artist", {}).get("value", "")).strip()
            lic = ii.get("LicenseShortName", {}).get("value", "").strip()
            out[t] = (artist, lic)
        return out
    except Exception as e:
        print("author fetch err:", e)
        return {}

# 12 张原图（id -> title, 已发布许可，仅补作者）
orig12 = [
    ("tactile_paving_1", "Tactile Paving colours and Materials.jpg", "CC BY-SA 4.0"),
    ("tactile_paving_2", "Railway tactile crossing line.jpg", "CC0"),
    ("stairs_1", "Spanish Steps 2 (Tacoma, Washington).jpg", "CC BY-SA 3.0"),
    ("stairs_2", "HKU 香港大學 Sun Yat-Sen Steps outdoor stairs 中山階 Sun Yat-sen Place 中山廣場 sign March-2017 Lnv2.jpg", "CC BY-SA 4.0"),
    ("crosswalk_1", "Dean Street pedestrian crossing, Albury NSW.jpg", "CC BY-SA 4.0"),
    ("crosswalk_2", "Strand street pedestrian crossing 3.jpg", "CC BY 4.0"),
    ("sidewalk_obstacle_1", "Bicycle on Sidewalk - El Alto - Bolivia (3776206517).jpg", "CC BY-SA 2.0"),
    ("sidewalk_obstacle_2", "Bicycle parked on a sidewalk, Quebec City.jpg", "CC0"),
    ("barrier_1", "HK YLD Yuen Long Lok Ma Chau Road construction site 水馬陣 barrior August 2024 R12S 02.jpg", "CC0"),
    ("barrier_2", "Sidewalk construction work beside a city street in autumn.jpg", "CC BY 2.0"),
    ("escalator_1", "Breeze Taipei Station escalator to 2F 20190812.jpg", "CC BY-SA 4.0"),
    ("escalator_2", "Escalator maintenance-Cornavin Geneva-10.jpg", "CC BY-SA 4.0"),
]
print("查 12 张原图作者...")
meta = get_author([t for _, t, _ in orig12])

rows = []
for _id, title, lic in orig12:
    a = meta.get("File:" + title.replace("File:", ""), ("", ""))[0]
    rows.append((_id, title, lic, a or "—", commons_page(title)))

cand = json.load(open(os.path.join(D, "candidates.json"), encoding="utf-8"))
for x in cand:
    title = x["commons_title"]
    rows.append((x["id"], title.replace("File:", ""), x["license"], x["author"] or "—", commons_page(title)))

rows.sort(key=lambda r: r[0])
lines = [
    "# 图片授权 / Image Credits",
    "",
    "共 %d 张图片，均来自 Wikimedia Commons，按各自原始许可分发与署名。" % len(rows),
    "",
    "> 说明：本数据集的**原创内容**（报告 / 结果 / 标签 / 规则代码）以 CC BY 4.0 授权；",
    "> **图片**版权归各自原作者，许可见下表（含 CC BY / CC BY-SA / CC0 / Public domain）。",
    "> 使用 CC BY-SA 图片构成的演绎需遵循相同方式共享；CC0 / PD 无署名义务但仍列出以示来源。",
    "",
    "| 文件 | Wikimedia 原始文件 | 许可 | 作者 | 来源页 |",
    "|---|---|---|---|---|",
]
def esc(s): return s.replace("|", "\\|")
for _id, title, lic, author, url in rows:
    t = title if len(title) <= 60 else title[:57] + "…"
    lines.append("| %s.jpg | %s | %s | %s | [Commons](%s) |" % (_id, esc(t), esc(lic), esc(author), url))
lines.append("")
lines.append("_由 gen_image_credits.py 自动生成；如许可有疑，以 Wikimedia Commons 原页面为准。_")
open(os.path.join(D, "IMAGE-CREDITS.md"), "w", encoding="utf-8").write("\n".join(lines))
print("写出 IMAGE-CREDITS.md，行数:", len(lines), " 覆盖图片:", len(rows))
print("样例前 3 行数据:")
for r in rows[:3]: print("  ", r[0], "|", r[2], "|", r[3])
