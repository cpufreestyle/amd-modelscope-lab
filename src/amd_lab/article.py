"""Render a submission-ready article from a live run report."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from .report import write_report


def _fmt(value: Any, digits: int = 1) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _pct(value: float | None) -> str:
    return "-" if value is None else f"{value * 100:.0f}%"


def _env_table(manifest: dict[str, Any]) -> str:
    lines = [
        "| 端点 | 模型 | 部署规格 | Base URL |",
        "|---|---|---|---|",
    ]
    for target in manifest.get("targets", []):
        lines.append(
            f"| {target.get('label')} | `{target.get('model')}` | "
            f"{target.get('hardware')} | `{target.get('base_url')}` |"
        )
    return "\n".join(lines)


def _key_findings(summary: list[dict[str, Any]], records: list[dict[str, Any]]) -> str:
    if not summary:
        return "- 本次运行没有产生可汇总的记录。"
    lines: list[str] = []

    pass_bits = [
        f"{row['label']} {_pct(row['pass_rate'])}（{row['passed']}/{row['scored']}）"
        for row in summary
        if row.get("scored")
    ]
    if pass_bits:
        lines.append(f"- 自动评分通过率：{'；'.join(pass_bits)}。")

    ttft_rows = [row for row in summary if row.get("ttft_p50_ms") is not None]
    if ttft_rows:
        best = min(ttft_rows, key=lambda row: row["ttft_p50_ms"])
        lines.append(
            f"- 首 token 延迟中位数最低的是 **{best['label']}**，"
            f"{_fmt(best['ttft_p50_ms'], 0)} ms；该数字包含公网网关、排队和网络时间，"
            "不是纯 GPU kernel 时间。"
        )

    tps_rows = [row for row in summary if row.get("tokens_per_s_p50") is not None]
    if tps_rows:
        best = max(tps_rows, key=lambda row: row["tokens_per_s_p50"])
        lines.append(
            f"- 解码吞吐中位数最高的是 **{best['label']}**，"
            f"{_fmt(best['tokens_per_s_p50'])} tok/s。"
        )

    errors = [record for record in records if record.get("status") == "error"]
    if errors:
        codes = sorted({str((record.get("error") or {}).get("code") or "error") for record in errors})
        lines.append(f"- 运行中出现 {len(errors)} 次错误，错误码：{', '.join(codes)}。")
    else:
        lines.append("- 本次运行没有出现 HTTP / 连接层错误。")

    scenario_count = len(
        {record.get("scenario") for record in records if record.get("scenario")}
    )
    if len(summary) >= 2 and pass_bits and scenario_count:
        model_count = len(summary)
        model_text = "两个模型" if model_count == 2 else f"{model_count} 个模型"
        lines.append(
            f"- {model_text}的自动通过率只反映这 {scenario_count} 个固定场景，"
            "不能外推成通用能力排名；"
            "它更适合用来发现接口差异、模态差异和明显的失败模式。"
        )
    return "\n".join(lines)


def render_article(
    run_dir: Path,
    *,
    template_path: Path,
    out_path: Path,
    allow_mock: bool = False,
) -> Path:
    report_path = run_dir / "report.json"
    payload = (
        json.loads(report_path.read_text(encoding="utf-8"))
        if report_path.exists()
        else write_report(run_dir)
    )
    manifest = payload["manifest"]
    if manifest.get("mode") == "mock" and not allow_mock:
        raise RuntimeError(
            "Refusing to render a submission article from mock data. "
            "Run a live benchmark or pass --allow-mock for a preview."
        )

    template = template_path.read_text(encoding="utf-8")
    summary = payload["summary"]
    records = payload["records"]

    from .report import scenario_markdown, summary_markdown

    chart_source = run_dir / "benchmark.png"
    chart_target = out_path.parent / "assets" / "benchmark.png"
    chart_target.parent.mkdir(parents=True, exist_ok=True)
    if chart_source.exists():
        shutil.copy2(chart_source, chart_target)

    run_meta = "\n".join(
        [
            f"- 运行 ID：`{manifest.get('run_id')}`",
            f"- 模式：**{manifest.get('mode')}**",
            f"- 创建时间：{manifest.get('created_at')}",
            f"- Python：{manifest.get('python')}",
            f"- 平台：{manifest.get('platform')}",
        ]
    )

    replacements = {
        "{{RUN_META}}": run_meta,
        "{{ENV_TABLE}}": _env_table(manifest),
        "{{SUMMARY_TABLE}}": summary_markdown(summary),
        "{{SCENARIO_TABLE}}": scenario_markdown(records),
        "{{KEY_FINDINGS}}": _key_findings(summary, records),
        "{{RUN_ID}}": str(manifest.get("run_id")),
        "{{RUN_DATE}}": str(manifest.get("created_at", ""))[:10],
        "{{MOCK_WARNING}}": (
            "> **预览数据：本次是 MOCK 运行，不能作为投稿实测结果。**\n\n"
            if manifest.get("mode") == "mock"
            else ""
        ),
    }
    for key, value in replacements.items():
        template = template.replace(key, value)

    leftovers = [key for key in ("{{", "}}") if key in template]
    if leftovers:
        raise RuntimeError("Article template still contains unresolved placeholders.")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(template, encoding="utf-8")
    return out_path
