import json
from pathlib import Path

import pytest
from PIL import Image

from amd_lab.prompts import (
    NEEDLE,
    build_needle_document,
    make_table_image,
    make_vision_image,
    score_code,
    score_json,
    score_needle,
    score_reasoning,
    score_summary,
    score_table_vision,
    score_vision,
    select_scenarios,
)


def test_vision_image_is_generated(tmp_path: Path):
    path = make_vision_image(tmp_path / "panel.png")
    assert path.exists()
    with Image.open(path) as image:
        assert image.size == (1200, 720)


def test_table_image_is_generated(tmp_path: Path):
    path = make_table_image(tmp_path / "table.png")
    assert path.exists()
    with Image.open(path) as image:
        assert image.size == (1200, 720)


def test_score_reasoning():
    assert score_reasoning("The final answer is 2467.6 GB").passed
    assert not score_reasoning("The final answer is 2400 GB").passed


def test_score_code_executes_candidate():
    code = """```python
def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
```"""
    result = score_code(code)
    assert result.passed, result.detail
    assert "5/5" in result.detail


def test_score_code_rejects_broken_code():
    result = score_code("```python\ndef merge_intervals(:\n```")
    assert not result.passed


def test_score_json():
    good = json.dumps(
        {
            "model": "MI308X",
            "gpu": "AMD Instinct",
            "memory_gb": 192,
            "supports_vision": True,
            "risks": ["a", "b", "c"],
        }
    )
    assert score_json(good).passed
    assert not score_json('{"model": "MI308X"}').passed
    assert not score_json("not json").passed


def test_score_vision():
    good = json.dumps(
        {
            "memory_gb": 192,
            "rocm_major": 7,
            "node": "SHANGHAI-07",
            "ticket": "VISION-4821",
        }
    )
    assert score_vision(good).passed
    assert not score_vision(good.replace("192", "128")).passed


def test_score_table_vision():
    good = json.dumps({"node_b": "SH-02", "gpu_c": 2, "hbm_a": 192})
    assert score_table_vision(good).passed
    assert not score_table_vision(good.replace("SH-02", "SH-03")).passed


def test_score_summary():
    good = "- MI300X has 192 GB.\n- Context is 262144 tokens.\n- ROCm is 7.2."
    assert score_summary(good).passed
    assert not score_summary("- only one line").passed


def test_needle_document_and_score():
    document = build_needle_document()
    assert NEEDLE in document
    assert len(document) > 20_000
    assert score_needle(f"The code is {NEEDLE}").passed
    assert not score_needle("ORBIT-0000").passed


def test_select_scenarios_rejects_unknown():
    with pytest.raises(ValueError):
        select_scenarios("nope")


def test_profiles():
    assert len(select_scenarios(None, "free")) == 5
    assert len(select_scenarios(None, "full")) == 7
