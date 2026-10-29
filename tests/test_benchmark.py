from pathlib import Path

import pytest

from amd_lab.benchmark import run_suite
from amd_lab.config import TARGETS
from amd_lab.prompts import SCENARIOS


def test_mock_run_writes_incremental_evidence(tmp_path: Path):
    run_dir = run_suite(
        targets=[TARGETS["glm"], TARGETS["deepseek"]],
        scenarios=[SCENARIOS["json"], SCENARIOS["vision"]],
        out_dir=tmp_path / "run",
        mode="mock",
        max_calls=4,
    )
    manifest = (run_dir / "manifest.json").read_text(encoding="utf-8")
    calls = (run_dir / "calls.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert '"mode": "mock"' in manifest
    assert len(calls) == 4
    assert (run_dir / "assets" / "vision-panel.png").exists()
    assert (run_dir / "assets" / "table-panel.png").exists()


def test_resume_skips_successful_cells(tmp_path: Path):
    out = tmp_path / "run"
    kwargs = dict(
        targets=[TARGETS["glm"]],
        scenarios=[SCENARIOS["json"]],
        out_dir=out,
        mode="mock",
        max_calls=1,
    )
    run_suite(**kwargs)
    run_dir = run_suite(**kwargs, resume=True)
    manifest = (run_dir / "manifest.json").read_text(encoding="utf-8")
    assert '"planned_calls": 0' in manifest


def test_call_guard_blocks_oversized_plan(tmp_path: Path):
    with pytest.raises(ValueError, match="above --max-calls"):
        run_suite(
            targets=[TARGETS["glm"]],
            scenarios=[SCENARIOS["json"], SCENARIOS["vision"]],
            out_dir=tmp_path / "run",
            mode="mock",
            max_calls=1,
        )
