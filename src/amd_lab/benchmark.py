"""Benchmark runner with quota guards and incremental JSONL evidence."""

from __future__ import annotations

import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

from . import __version__
from .client import StreamResult, build_client, stream_chat
from .config import Target
from .metrics import estimate_tokens, summarize_stream
from .prompts import Scenario, build_messages, make_table_image, make_vision_image


Progress = Callable[[str], None]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _local_run_id() -> str:
    return datetime.now().strftime("run-%Y%m%d-%H%M%S-%f")


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    records: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            records.append(value)
    return records


def _mock_result(scenario: Scenario) -> StreamResult:
    started = time.perf_counter()
    first = started + 0.012
    finished = first + 0.028
    text = scenario.mock_output
    return StreamResult(
        text=text,
        reasoning="",
        response_id=f"mock-{scenario.key}",
        finish_reason="stop",
        usage={"completion_tokens": estimate_tokens(text), "total_tokens": estimate_tokens(text)},
        started=started,
        first_token=first,
        finished=finished,
        chunk_count=max(1, len(text) // 8),
    )


def _record(
    *,
    run_id: str,
    target: Target,
    scenario: Scenario,
    result: StreamResult,
    mode: str,
) -> dict:
    summary = summarize_stream(
        started=result.started,
        first_token=result.first_token,
        finished=result.finished or time.perf_counter(),
        text=result.text,
        reasoning=result.reasoning,
        usage=result.usage,
    )
    score = None
    score_detail = ""
    if result.error is None:
        try:
            value = scenario.validator(result.text)
            score = value.passed
            score_detail = value.detail
        except Exception as exc:  # noqa: BLE001 - scoring must never abort a run
            score = False
            score_detail = f"validator error: {exc.__class__.__name__}: {exc}"

    return {
        "run_id": run_id,
        "mode": mode,
        "target": target.key,
        "target_label": target.label,
        "model": target.model,
        "scenario": scenario.key,
        "scenario_title": scenario.title,
        "status": "error" if result.error else "ok",
        "started_at": _now_iso(),
        "latency_ms": summary.latency_ms,
        "ttft_ms": summary.ttft_ms,
        "output_tokens": summary.output_tokens,
        "tokens_per_s": summary.tokens_per_s,
        "token_source": summary.token_source,
        "response_id": result.response_id,
        "finish_reason": result.finish_reason,
        "chunk_count": result.chunk_count,
        "score": score,
        "score_detail": score_detail,
        "output": result.text,
        "reasoning": result.reasoning,
        "error": result.error,
    }


def run_suite(
    *,
    targets: Iterable[Target],
    scenarios: Iterable[Scenario],
    token: str = "",
    out_dir: Path | None = None,
    mode: str = "live",
    profile: str = "free",
    include_usage: bool = False,
    max_calls: int = 10,
    resume: bool = False,
    timeout_s: float = 600.0,
    progress: Progress | None = None,
) -> Path:
    """Run a scenario matrix and return the run directory.

    Calls are sequential by design: the comparison is about single-request
    latency, not throughput under concurrency.
    """
    target_list = list(targets)
    scenario_list = list(scenarios)
    if not target_list or not scenario_list:
        raise ValueError("At least one target and one scenario are required.")

    run_dir = out_dir or Path("outputs") / _local_run_id()
    run_dir.mkdir(parents=True, exist_ok=True)
    calls_path = run_dir / "calls.jsonl"
    if calls_path.exists() and calls_path.stat().st_size > 0 and not resume:
        raise ValueError(
            f"{calls_path} already contains evidence. Use --resume or choose a new --out."
        )
    existing = _read_jsonl(calls_path) if resume else []
    completed = {
        (item.get("target"), item.get("scenario"))
        for item in existing
        if item.get("status") == "ok"
    }
    pending = [
        (target, scenario)
        for target in target_list
        for scenario in scenario_list
        if (target.key, scenario.key) not in completed
    ]
    if len(pending) > max_calls:
        raise ValueError(
            f"Plan would make {len(pending)} calls, above --max-calls={max_calls}. "
            "Reduce the matrix or raise the guard deliberately."
        )

    run_id = run_dir.name
    manifest = {
        "schema_version": 1,
        "run_id": run_id,
        "mode": mode,
        "profile": profile,
        "created_at": _now_iso(),
        "completed_at": None,
        "planned_calls": len(pending),
        "targets": [
            {
                "key": target.key,
                "label": target.label,
                "model": target.model,
                "base_url": target.base_url,
                "hardware": target.hardware,
            }
            for target in target_list
        ],
        "scenarios": [
            {"key": scenario.key, "title": scenario.title, "max_tokens": scenario.max_tokens}
            for scenario in scenario_list
        ],
        "include_usage": include_usage,
        "client_version": __version__,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "note": (
            "MOCK RUN: no network calls were made."
            if mode == "mock"
            else "Live run through the ModelScope AMD_Dev API gateway."
        ),
    }
    _write_json(run_dir / "manifest.json", manifest)

    image_paths = {
        "vision-panel.png": make_vision_image(run_dir / "assets" / "vision-panel.png"),
        "table-panel.png": make_table_image(run_dir / "assets" / "table-panel.png"),
    }

    clients = {}
    if mode == "live":
        for target in target_list:
            clients[target.key] = build_client(target, token, timeout_s=timeout_s)

    if progress:
        progress(
            f"run {run_id}: {len(pending)} call(s), "
            f"{len(target_list)} model(s) x {len(scenario_list)} scenario(s)"
        )

    for index, (target, scenario) in enumerate(pending, start=1):
        if progress:
            progress(f"[{index}/{len(pending)}] {target.key}/{scenario.key}")
        if mode == "mock":
            result = _mock_result(scenario)
        else:
            image_path = image_paths.get(scenario.image_name) if scenario.needs_image else None
            messages = build_messages(scenario, image_path)
            result = stream_chat(
                clients[target.key],
                target,
                messages,
                max_tokens=scenario.max_tokens,
                include_usage=include_usage,
                token=token,
            )
        record = _record(
            run_id=run_id,
            target=target,
            scenario=scenario,
            result=result,
            mode=mode,
        )
        with calls_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        if progress:
            state = "error" if record["status"] == "error" else f"score={record['score']}"
            progress(
                f"    {record['latency_ms']} ms, TTFT {record['ttft_ms']} ms, "
                f"{record['output_tokens']} tokens, {state}"
            )

    manifest["completed_at"] = _now_iso()
    _write_json(run_dir / "manifest.json", manifest)
    return run_dir
