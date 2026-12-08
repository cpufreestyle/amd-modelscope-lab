# -*- coding: utf-8 -*-
import os, json
from PIL import Image
d = r"D:\ai share\repo\amd-modelscope-lab\outputs\guide-vlm-20261207"
jpgs = [f for f in os.listdir(d) if f.lower().endswith(".jpg")]
print("jpg 文件数:", len(jpgs))
tot = 0
sizes = {}
for f in sorted(jpgs):
    p = os.path.join(d, f)
    sz = os.path.getsize(p)
    tot += sz
    try:
        w, h = Image.open(p).size
    except Exception:
        w = h = 0
    key = f"{w}x{h}"
    sizes[key] = sizes.get(key, 0) + 1
    if len(jpgs) <= 8 or f in ("barrier_1.jpg","night_crosswalk_2.jpg","notstreet_hydrant_2.jpg"):
        print(f"  {f:24s} {w}x{h} {round(sz/1024)}KB")
print("总大小:", round(tot/1024/1024, 1), "MB")
print("分辨率分布:", dict(sorted(sizes.items(), key=lambda x:-x[1])))
# 与数据集里已有 12 张比对：哪 12 张已在 dataset
existing = ["barrier_1","barrier_2","crosswalk_1","crosswalk_2","escalator_1","escalator_2","sidewalk_obstacle_1","sidewalk_obstacle_2","stairs_1","stairs_2","tactile_paving_1","tactile_paving_2"]
allids = [os.path.splitext(f)[0] for f in jpgs]
new = [i for i in allids if i not in existing]
print("本地总数:", len(allids), " 已在集:", len(existing), " 新增候选:", len(new))
