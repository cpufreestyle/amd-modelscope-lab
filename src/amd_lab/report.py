"""Aggregate run evidence into JSON, CSV, Markdown and a PNG chart."""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from PIL import Image, ImageDraw

from .fonts import load_font
from .metrics import percentile


def load_run(run_dir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest_path = run_dir / "manifest.json"
    calls_path = run_dir / "calls.jsonl"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    records: list[dict[str, Any]] = []
    if calls_path.exists():
        for line in calls_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            value = json.loads(line)
            if isinstance(value, dict):
                records.append(value)
    return manifest, records


def aggregate(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        groups.setdefault(str(record.get("target")), []).append(record)

    rows: list[dict[str, Any]] = []
    for target, items in groups.items():
        ok = [item for item in items if item.get("status") == "ok"]
        scored = [item for item in ok if item.get("score") is not None]
        passed = [item for item in scored if item.get("score") is True]
        ttft = [
            float(item["ttft_ms"])
            for item in ok
            if isinstance(item.get("ttft_ms"), (int, float))
        ]
        latency = [
            float(item["latency_ms"])
            for item in ok
            if isinstance(item.get("latency_ms"), (int, float))
        ]
        tps = [
            float(item["tokens_per_s"])
            for item in ok
            if isinstance(item.get("tokens_per_s"), (int, float))
        ]
        errors = Counter(
            str((item.get("error") or {}).get("code") or "error")
            for item in items
            if item.get("status") == "error"
        )
        rows.append(
            {
                "target": target,
                "label": items[0].get("target_label", target),
                "calls": len(items),
                "ok": len(ok),
                "errors": len(items) - len(ok),
                "scored": len(scored),
                "passed": len(passed),
                "pass_rate": (len(passed) / len(scored)) if scored else None,
                "ttft_p50_ms": percentile(ttft, 0.5),
                "ttft_p90_ms": percentile(ttft, 0.9),
                "latency_p50_ms": percentile(latency, 0.5),
                "tokens_per_s_p50": percentile(tps, 0.5),
                "output_tokens": sum(int(item.get("output_tokens") or 0) for item in ok),
                "error_codes": dict(errors),
            }
        )
    return sorted(rows, key=lambda row: row["target"])


def _fmt(value: Any, digits: int = 1, suffix: str = "") -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{digits}f}{suffix}"
    return f"{value}{suffix}"


def _pct(value: float | None) -> str:
    return "-" if value is None else f"{value * 100:.0f}%"


def _cell(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def summary_markdown(summary: list[dict[str, Any]]) -> str:
    lines = [
        "| 模型 | 调用 | 成功 | 自动通过率 | TTFT 中位数 | TTFT P90 | 总延迟中位数 | 解码 tok/s |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary:
        lines.append(
            "| {label} | {calls} | {ok} | {rate} | {ttft} | {p90} | {lat} | {tps} |".format(
                label=_cell(row["label"]),
                calls=row["calls"],
                ok=row["ok"],
                rate=_pct(row["pass_rate"]),
                ttft=_fmt(row["ttft_p50_ms"], 0, " ms"),
                p90=_fmt(row["ttft_p90_ms"], 0, " ms"),
                lat=_fmt(row["latency_p50_ms"], 0, " ms"),
                tps=_fmt(row["tokens_per_s_p50"], 1),
            )
        )
    return "\n".join(lines)


def scenario_markdown(records: list[dict[str, Any]]) -> str:
    lines = [
        "| 模型 | 场景 | 状态 | 自动评分 | TTFT | 总延迟 | tok/s | 说明 |",
        "|---|---|---|---|---:|---:|---:|---|",
    ]
    for record in records:
        status = "OK" if record.get("status") == "ok" else "ERROR"
        score = (
            "PASS"
            if record.get("score") is True
            else "FAIL"
            if record.get("score") is False
            else "-"
        )
        lines.append(
            "| {target} | {scenario} | {status} | {score} | {ttft} | {latency} | {tps} | {detail} |".format(
                target=_cell(record.get("target_label", record.get("target", ""))),
                scenario=_cell(record.get("scenario_title", record.get("scenario", ""))),
                status=status,
                score=score,
                ttft=_fmt(record.get("ttft_ms"), 0, " ms"),
                latency=_fmt(record.get("latency_ms"), 0, " ms"),
                tps=_fmt(record.get("tokens_per_s"), 1),
                detail=_cell(record.get("score_detail") or (record.get("error") or {}).get("code", "")),
            )
        )
    return "\n".join(lines)


def _chart(summary: list[dict[str, Any]], path: Path, mode: str) -> None:
    width, height = 1600, 900
    image = Image.new("RGB", (width, height), "#F4F1EA")
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, width, 18], fill="#ED1C24")
    draw.text((80, 62), "AMD MODEL API / SINGLE-REQUEST EVIDENCE", font=load_font(24), fill="#6B7280")
    draw.text((80, 112), "TTFT & 自动通过率", font=load_font(58, bold=True), fill="#111827")
    draw.text(
        (80, 190),
        f"mode={mode}  ·  generated {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        font=load_font(24),
        fill="#6B7280",
    )

    panel_top = 270
    panel_height = 520
    draw.rounded_rectangle([80, panel_top, 760, panel_top + panel_height], radius=18, fill="#FFFFFF", outline="#D8D2C4")
    draw.rounded_rectangle([840, panel_top, 1520, panel_top + panel_height], radius=18, fill="#111827", outline="#111827")
    draw.text((120, panel_top + 40), "TTFT / ms (p50)", font=load_font(32, bold=True), fill="#111827")
    draw.text((880, panel_top + 40), "AUTOMATED PASS RATE", font=load_font(32, bold=True), fill="#F4F1EA")

    if not summary:
        draw.text((120, panel_top + 130), "no records", font=load_font(28), fill="#6B7280")
        draw.text((880, panel_top + 130), "no records", font=load_font(28), fill="#F4F1EA")
    else:
        max_ttft = max((row["ttft_p50_ms"] or 0) for row in summary) or 1
        y = panel_top + 120
        for row in summary:
            value = row["ttft_p50_ms"] or 0
            bar_width = int(500 * value / max_ttft) if max_ttft else 0
            draw.text((120, y), _short_label(row["label"], 28), font=load_font(22), fill="#374151")
            draw.rounded_rectangle([120, y + 34, 620, y + 62], radius=8, fill="#EDE7DA")
            if bar_width:
                draw.rounded_rectangle([120, y + 34, 120 + bar_width, y + 62], radius=8, fill="#ED1C24")
            draw.text((640, y + 36), _fmt(value, 0, " ms"), font=load_font(22, bold=True), fill="#111827")
            y += 105

        y = panel_top + 120
        for row in summary:
            rate = row["pass_rate"]
            draw.text((880, y), _short_label(row["label"], 26), font=load_font(22), fill="#D1D5DB")
            draw.rounded_rectangle([880, y + 34, 1400, y + 62], radius=8, fill="#263241")
            if rate:
                draw.rounded_rectangle(
                    [880, y + 34, 880 + int(520 * rate), y + 62],
                    radius=8,
                    fill="#F2C94C",
                )
            draw.text((1420, y + 36), _pct(rate), font=load_font(22, bold=True), fill="#F4F1EA")
            y += 105

    draw.text(
        (80, 840),
        "Single-request, sequential calls. Gateway and network time are included; "
        "token counts are usage-backed when available.",
        font=load_font(20),
        fill="#6B7280",
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def _short_label(label: str, limit: int) -> str:
    if label.startswith("DeepSeek-V4-Flash-Vision"):
        return "DeepSeek-V4-Flash-Vision"
    return label if len(label) <= limit else label[: limit - 1] + "…"


def write_report(run_dir: Path) -> dict[str, Any]:
    manifest, records = load_run(run_dir)
    summary = aggregate(records)
    payload = {"manifest": manifest, "summary": summary, "records": records}
    (run_dir / "report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    with (run_dir / "summary.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0].keys()) if summary else ["target"])
        writer.writeheader()
        writer.writerows(summary)

    chart_path = run_dir / "benchmark.png"
    _chart(summary, chart_path, manifest.get("mode", "unknown"))

    lines = [
        "# AMD Model API 实测报告",
        "",
        f"- 运行 ID：`{manifest.get('run_id')}`",
        f"- 模式：**{manifest.get('mode')}**",
        f"- 创建时间：{manifest.get('created_at')}",
        f"- 计划调用：{manifest.get('planned_calls')}",
        "",
    ]
    if manifest.get("mode") == "mock":
        lines.extend(
            [
                "> **MOCK RUN**：本报告没有访问任何模型端点，只验证了采集、评分和渲染链路。"
                "不要把这里的数字当作 AMD GPU 实测结果。",
                "",
            ]
        )
    lines.extend(
        [
            "## 总览",
            "",
            summary_markdown(summary),
            "",
            "## 逐场景结果",
            "",
            scenario_markdown(records),
            "",
            "## 口径",
            "",
            "- TTFT：从发起请求到收到第一个非空 content / reasoning chunk。",
            "- 总延迟：从发起请求到流结束。",
            "- 解码吞吐：输出 token 数 / 首 token 到流结束的时间。",
            "- 自动评分：每个场景使用固定规则，不依赖主观打分。",
            "- Token 来源：优先使用服务端 usage；缺失时按中英文混合规则估算，并在记录中标记。",
            "",
        ]
    )
    (run_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return payload
