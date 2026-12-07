"""Restore the 7 rows that only existed in stdout, so results_v2.json is complete."""

from __future__ import annotations

import json
import sys
from pathlib import Path

RECOVERED = [
    {
        "id": "barrier_1",
        "status": 200,
        "ms": 3838,
        "msg": "前方道路施工，路面破损且有挖掘机作业。请避开右侧红白路障和破碎路面，向左侧绕行。",
    },
    {
        "id": "barrier_2",
        "status": 200,
        "ms": 3949,
        "msg": "左侧施工围挡占用道路，请靠右行走。注意脚下落叶，前方有白色货车。",
    },
    {
        "id": "crosswalk_1",
        "status": 200,
        "ms": 7198,
        "msg": "路口有红车和白车正在通行，右侧有公交车。请暂停脚步，确认无来车后再过斑马线，注意避让。",
    },
    {
        "id": "crosswalk_2",
        "status": 200,
        "ms": 10623,
        "msg": "前方路口地面绘有大面积白色雏菊图案，视觉干扰大。有人过街，请跟随人流小心过街，注意脚下。",
    },
    {
        "id": "escalator_1",
        "status": 200,
        "ms": 3037,
        "msg": "这张不是街景，无法给出导盲建议。",
    },
    {
        "id": "escalator_2",
        "status": 200,
        "ms": 1163,
        "msg": "这张不是街景，无法给出导盲建议。",
    },
    {
        "id": "sidewalk_obstacle_1",
        "status": 200,
        "ms": 2617,
        "msg": "前方修车铺门口倒着自行车和工具架，阻挡路面。请向右侧人行道避让，注意脚下不平的石板路。",
    },
]


def main() -> None:
    run = Path(sys.argv[1])
    path = run / "results_v2.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    have = {r["id"] for r in rows}
    for r in RECOVERED:
        if r["id"] not in have:
            rows.append(r)
    rows.sort(key=lambda r: r["id"])
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"rows={len(rows)}")


if __name__ == "__main__":
    main()
