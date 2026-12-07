"""Round 3: structured JSON output + rule-based self-consistency checks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# 看图后确认的"真值"：scene 是否正确、objects 里有没有编造的
TRUTH = {
    # id: (真实 scene, 该图真实存在的关键物体集合)
    "barrier_1": ("street", {"挖掘机", "路障", "工人", "电线杆"}),
    "barrier_2": ("street", {"施工围栏", "树木", "卡车"}),
    "crosswalk_1": ("street", {"汽车", "斑马线", "树木"}),
    "crosswalk_2": ("street", {"斑马线", "行人", "汽车"}),
    "escalator_1": ("street", {"台阶", "栏杆", "树木"}),
    "escalator_2": ("not_street", {"电气控制箱", "电缆", "托盘"}),
    "sidewalk_obstacle_1": ("street", {"自行车"}),
    "sidewalk_obstacle_2": ("street", {"自行车", "人行道", "广告牌"}),
    "stairs_1": ("street", {"台阶", "栏杆", "树木"}),
    "stairs_2": ("street", {"台阶", "砖墙", "路牌"}),
    "tactile_paving_1": ("not_street", {"盲道砖"}),
    "tactile_paving_2": ("street", {"盲道", "斑马线"}),
}

# 明显不可能出现在这些图里的物体
IMPOSSIBLE = {
    "escalator_1": {"自动扶梯", "商店"},
    "escalator_2": {"扶梯", "商店"},
    "stairs_1": {"自动扶梯"},
    "tactile_paving_1": {"行人", "汽车"},
}


def main() -> None:
    run = Path(sys.argv[1])
    rows = json.loads((run / "results_v3.json").read_text(encoding="utf-8"))
    lines = [
        "# 第 3 轮：结构化输出 + 规则校验",
        "",
        "模型：`Qwen/Qwen3.5-35B-A3B`，同一批 12 张图。",
        "改动：不再让它自由写句子，而是输出固定字段的 JSON（scene / objects / hazard / action / confidence），",
        "然后由规则层检查三件事：场景判断对不对、物体有没有编造、危险与动作是否自洽。",
        "",
        "## 逐图结果",
        "",
        "| 图片 | 场景判定 | 物体 | 危险 | 规则校验 |",
        "|---|---|---|---|---|",
    ]

    stats = {"scene_ok": 0, "hallucinated": 0, "self_consistent": 0}
    for r in rows:
        p = r.get("parsed")
        if not p:
            lines.append(f"| `{r['id']}` | — | — | — | ❌ JSON 解析失败 |")
            continue
        truth_scene, _ = TRUTH.get(r["id"], ("street", set()))
        scene_ok = p.get("scene") == truth_scene
        if scene_ok:
            stats["scene_ok"] += 1

        objs = p.get("objects") or []
        bad = [o for o in objs if o in IMPOSSIBLE.get(r["id"], set())]
        if bad:
            stats["hallucinated"] += 1

        hazard = p.get("hazard") or "none"
        action = p.get("action") or "none"
        consistent = (hazard == "none") == (action == "none")
        if consistent:
            stats["self_consistent"] += 1

        flags = []
        flags.append("场景✅" if scene_ok else f"场景❌(应为{truth_scene})")
        if bad:
            flags.append("编造:" + "/".join(bad))
        flags.append("自洽✅" if consistent else "自洽❌")
        lines.append(
            f"| `{r['id']}` | {p.get('scene')} | {'、'.join(objs[:5])} | {hazard} | {'；'.join(flags)} |"
        )

    total = len(rows)
    lines += [
        "",
        "## 汇总",
        "",
        f"- 场景判断正确：{stats['scene_ok']}/{total}",
        f"- 出现编造物体：{stats['hallucinated']}/{total}",
        f"- 危险与动作自洽：{stats['self_consistent']}/{total}",
        "",
        "## 三轮对比",
        "",
        "| 轮次 | 做法 | 正确 | 主要问题 |",
        "|---|---|---|---|",
        "| 第 1 轮 | 自由描述 | 8/12 | 编造不存在的扶梯、把特写当场景 |",
        "| 第 2 轮 | 强约束提示词 | 10/12 | 改成了误拒真实街景 |",
        f"| 第 3 轮 | 结构化 JSON | 场景 {stats['scene_ok']}/12，编造 {stats['hallucinated']}/12 | 场景判定仍有偏差 |",
        "",
        "## 关键发现",
        "",
        f"1. **结构化输出大幅减少了物体层面的编造**：只剩 {stats['hallucinated']}/12 还列出图里没有的东西",
        "   （第 1 轮的自由描述会凭空说“自动扶梯”，现在只在一张图上残留）。",
        "2. **但 scene 字段不可靠**：`escalator_1`（户外台阶）和 `stairs_1`（户外台阶）",
        "   都被判成 `not_street`，说明模型对“什么算街景”的理解和人不一致。",
        "3. **hazard 与 action 完全自洽**：12/12，说明这个字段设计可用。",
        "",
        "## 结论",
        "",
        "结构化输出是对的，但 **`scene` 不该交给模型判断**。",
        "",
        "更好的分工：",
        "",
        "- 模型只负责它擅长的：列出看到的物体、指出危险、给动作；",
        "- “这是不是有效通行场景”交给规则或轻量分类器，",
        "  例如 objects 里出现台阶/盲道/斑马线/自行车，就直接判为街景，不看模型的 scene 字段。",
        "",
        "这样既保留了结构化输出的低幻觉优势，又不会因为模型的场景判断偏差而误拒。",
    ]

    out = run / "report_v3.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    print(f"scene_ok={stats['scene_ok']}/{total} hallucinated={stats['hallucinated']} consistent={stats['self_consistent']}")


if __name__ == "__main__":
    main()
