import json
from pathlib import Path

import pytest

from amd_lab.article import render_article
from amd_lab.benchmark import run_suite
from amd_lab.config import TARGETS
from amd_lab.prompts import SCENARIOS
from amd_lab.report import aggregate, load_run, write_report


def make_run(tmp_path: Path) -> Path:
    return run_suite(
        targets=[TARGETS["glm"], TARGETS["deepseek"]],
        scenarios=[SCENARIOS["json"], SCENARIOS["vision"]],
        out_dir=tmp_path / "run",
        mode="mock",
        max_calls=4,
    )


def test_report_files_and_aggregation(tmp_path: Path):
    run_dir = make_run(tmp_path)
    payload = write_report(run_dir)
    assert len(payload["summary"]) == 2
    assert (run_dir / "report.md").exists()
    assert (run_dir / "benchmark.png").exists()
    assert (run_dir / "summary.csv").exists()
    manifest, records = load_run(run_dir)
    assert manifest["mode"] == "mock"
    assert len(records) == 4
    assert aggregate(records)[0]["passed"] == 2


def test_article_refuses_mock_by_default(tmp_path: Path):
    run_dir = make_run(tmp_path)
    template = Path("article/template.md")
    with pytest.raises(RuntimeError, match="mock data"):
        render_article(
            run_dir,
            template_path=template,
            out_path=tmp_path / "article.md",
        )


def test_article_renders_with_allow_mock(tmp_path: Path):
    run_dir = make_run(tmp_path)
    out = tmp_path / "article.md"
    render_article(
        run_dir,
        template_path=Path("article/template.md"),
        out_path=out,
        allow_mock=True,
    )
    text = out.read_text(encoding="utf-8")
    assert "MOCK" in text
    assert "{{" not in text
    assert (tmp_path / "assets" / "benchmark.png").exists()


def test_article_live_mode_renders(tmp_path: Path):
    run_dir = make_run(tmp_path)
    manifest_path = run_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["mode"] = "live"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    out = tmp_path / "live.md"
    render_article(
        run_dir,
        template_path=Path("article/template.md"),
        out_path=out,
    )
    text = out.read_text(encoding="utf-8")
    assert "自动评分通过率" in text
    assert "这 2 个固定场景" in text
