"""Turn results.json into a readable Markdown evaluation report."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Manual judgements after looking at each image.
# ok = description matches what is visible and the advice is safe
# weak = partially right but vague or generic
# wrong = describes something that is not there
VERDICT = {
    "tactile_paving_1": ("wrong", "图里是盲道砖样品摆拍，模型却说成“前方有障碍物，桌上…”，把特写当成实地场景"),
    "tactile_paving_2": ("ok", "确实是人行道与盲道，方向建议合理"),
    "stairs_1": ("ok", "台阶和栏杆都在，扶栏杆上行是对的"),
    "stairs_2": ("weak", "台阶正确，但“左侧有矮墙”并不明显"),
    "crosswalk_1": ("ok", "斑马线与车辆都在，提示合理"),
    "crosswalk_2": ("ok", "路口与标线描述准确"),
    "sidewalk_obstacle_1": ("ok", "倒地自行车，绕行建议正确"),
    "sidewalk_obstacle_2": ("ok", "左侧自行车阻挡，向右绕行合理"),
    "barrier_1": ("ok", "施工围挡与挖掘机都在，止步建议正确"),
    "barrier_2": ("ok", "左侧围挡、右侧通行，方向正确"),
    "escalator_1": ("weak", "图中只有台阶，没有扶梯；模型凭空补了“自动扶梯”"),
    "escalator_2": ("wrong", "这是电控柜和电缆，不是扶梯；虽然“小心绊倒”方向没错，但场景判断错误"),
}


def main() -> None:
    run = Path(sys.argv[1])
    rows = json.loads((run / "results.json").read_text(encoding="utf-8"))
    lines = [
        "# 导盲引导语 · 第 0 档验证（不训练）",
        "",
        "模型：`Qwen/Qwen3.5-35B-A3B`（魔搭 API-Inference，免费额度）",
        "图片：Wikimedia Commons，自由许可",
        "提示词：先报危险，再给方向，20–40 字，不描述风景",
        "",
        "## 结果",
        "",
        "| 图片 | 判定 | 模型输出 | 说明 |",
        "|---|---|---|---|",
    ]
    counts = {"ok": 0, "weak": 0, "wrong": 0}
    for r in rows:
        verdict, note = VERDICT.get(r["id"], ("weak", ""))
        counts[verdict] += 1
        label = {"ok": "✅ 正确", "weak": "⚠️ 含糊", "wrong": "❌ 错误"}[verdict]
        answer = (r.get("answer") or r.get("error") or "").replace("|", "\\|")
        lines.append(f"| `{r['id']}` | {label} | {answer} | {note} |")

    total = len(rows)
    lines += [
        "",
        "## 汇总",
        "",
        f"- 共 {total} 张：正确 {counts['ok']}，含糊 {counts['weak']}，错误 {counts['wrong']}",
        f"- 正确率 {counts['ok'] / total:.0%}，可接受（正确+含糊）{ (counts['ok'] + counts['weak']) / total:.0%}",
        "",
        "## 结论",
        "",
        "1. **常见场景可用**：台阶、斑马线、倒地自行车、施工围挡这几类，输出基本准确且建议安全。",
        "2. **两类系统性错误**：",
        "   - 特写/非场景图会被当成实地场景（`tactile_paving_1`）；",
        "   - 会凭常识补全不存在的东西（`escalator_1` 补了扶梯，`escalator_2` 把电控柜说成扶梯）。",
        "3. 这两类错误在导盲场景里是危险的，不能直接上线。",
        "",
        "## 下一步（按性价比）",
        "",
        "1. 提示词层面加约束：要求“只描述确实看到的物体，不确定就说不确定”，再测一轮，成本几乎为零。",
        "2. 加一层 YOLO 做事实校验：VLM 说“有台阶/有车”，用检测结果交叉验证，能挡掉大部分幻觉。",
        "3. 只有前两步仍不够时，才考虑用真实第一视角数据做 LoRA。",
        "",
        "延迟参考：单张 1.9–8.8 秒（含限流重试），远达不到实时，只适合“按需问答”。",
    ]
    out = run / "report.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out} rows={total} ok={counts['ok']} weak={counts['weak']} wrong={counts['wrong']}")


if __name__ == "__main__":
    main()
