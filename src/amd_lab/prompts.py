"""Deterministic scenarios and automatic scoring."""

from __future__ import annotations

import ast
import base64
import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw

from .fonts import load_font


@dataclass(frozen=True)
class Score:
    passed: bool
    detail: str


@dataclass(frozen=True)
class Scenario:
    key: str
    title: str
    prompt: str
    max_tokens: int
    validator: Callable[[str], Score]
    needs_image: bool = False
    image_name: str = "vision-panel.png"
    mock_output: str = ""


def make_vision_image(path: Path) -> Path:
    """Create a synthetic instrument panel so vision scoring is deterministic."""
    width, height = 1200, 720
    image = Image.new("RGB", (width, height), "#0B0F14")
    draw = ImageDraw.Draw(image)

    for x in range(0, width, 48):
        draw.line([(x, 0), (x, height)], fill="#151C24", width=1)
    for y in range(0, height, 48):
        draw.line([(0, y), (width, y)], fill="#151C24", width=1)

    draw.rectangle([40, 40, width - 40, height - 40], outline="#2B3541", width=3)
    draw.rectangle([40, 40, 190, 48], fill="#ED1C24")

    draw.text((80, 80), "AMD INSTINCT", font=load_font(54, bold=True), fill="#F4F1EA")
    draw.text((80, 148), "MI300X / ROCm 7.2", font=load_font(34), fill="#ED1C24")

    rows = [
        ("HBM3", "192 GB"),
        ("NODE", "SHANGHAI-07"),
        ("TOPOLOGY", "8 GPU / TP8"),
        ("CONTEXT", "262144"),
    ]
    y = 240
    for label, value in rows:
        draw.text((80, y), label, font=load_font(26), fill="#7E8B99")
        draw.text((360, y), value, font=load_font(34, bold=True), fill="#F4F1EA")
        y += 76

    draw.rectangle([720, 228, 1120, 620], fill="#111820", outline="#ED1C24", width=2)
    draw.text((760, 260), "TICKET", font=load_font(24), fill="#7E8B99")
    draw.text((760, 310), "VISION-4821", font=load_font(44, bold=True), fill="#F2C94C")
    draw.text((760, 410), "STATUS", font=load_font(24), fill="#7E8B99")
    draw.text((760, 458), "READY", font=load_font(44, bold=True), fill="#27AE60")

    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    return path


def make_table_image(path: Path) -> Path:
    """Create a second image with a small table for the full profile."""
    width, height = 1200, 720
    image = Image.new("RGB", (width, height), "#F4F1EA")
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, width, 16], fill="#ED1C24")
    draw.text((60, 48), "AMD NODE INVENTORY", font=load_font(40, bold=True), fill="#111827")

    left, top, cell_w, cell_h = 60, 150, 340, 100
    headers = ["SITE", "GPUS", "HBM_GB"]
    rows = [
        ["SH-01", "8", "192"],
        ["SH-02", "4", "96"],
        ["SH-03", "2", "48"],
    ]
    for col, text in enumerate(headers):
        x = left + col * cell_w
        draw.rectangle([x, top, x + cell_w, top + cell_h], fill="#111827", outline="#D8D2C4")
        draw.text((x + 24, top + 28), text, font=load_font(28, bold=True), fill="#F4F1EA")
    for row_index, row in enumerate(rows, start=1):
        for col, text in enumerate(row):
            x = left + col * cell_w
            y = top + row_index * cell_h
            fill = "#FFFFFF" if row_index % 2 else "#E9E3D7"
            draw.rectangle([x, y, x + cell_w, y + cell_h], fill=fill, outline="#D8D2C4")
            draw.text((x + 24, y + 28), text, font=load_font(32), fill="#111827")

    draw.text((60, 620), "Read the table, not the labels.", font=load_font(24), fill="#6B7280")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    return path


def image_data_url(path: Path) -> str:
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _json_object(text: str) -> dict | None:
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = re.sub(r"^```[a-zA-Z]*\s*", "", candidate)
        candidate = re.sub(r"\s*```$", "", candidate)
    match = re.search(r"\{.*\}", candidate, re.S)
    if not match:
        return None
    try:
        value = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def score_reasoning(text: str) -> Score:
    numbers = re.findall(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    for raw in reversed(numbers):
        try:
            value = float(raw)
        except ValueError:
            continue
        if abs(value - 2467.6) <= 0.11:
            return Score(True, "found 2467.6 GB")
    return Score(False, "expected 2467.6 GB; no matching final value")


def _extract_python(text: str) -> str:
    fenced = re.search(r"```(?:python)?\s*(.*?)```", text, re.S)
    if fenced:
        return fenced.group(1).strip()
    return text.strip()


def score_code(text: str) -> Score:
    code = _extract_python(text)
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return Score(False, f"syntax error: {exc.msg}")

    harness = """
from solution import merge_intervals

cases = [
    ([[1, 3], [2, 6], [8, 10], [15, 18]], [[1, 6], [8, 10], [15, 18]]),
    ([[1, 4], [4, 5]], [[1, 5]]),
    ([[5, 6], [1, 2]], [[1, 2], [5, 6]]),
    ([], []),
    ([[1, 2]], [[1, 2]]),
]
for value, expected in cases:
    actual = merge_intervals(value)
    assert actual == expected, (value, actual, expected)
print("PASS")
"""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "solution.py").write_text(code, encoding="utf-8")
        (root / "harness.py").write_text(harness, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "harness.py"],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            return Score(False, "test harness timed out")
    if proc.returncode == 0 and "PASS" in proc.stdout:
        return Score(True, "5/5 edge cases passed")
    detail = (proc.stderr or proc.stdout).strip().splitlines()
    return Score(False, detail[-1] if detail else f"exit={proc.returncode}")


def score_json(text: str) -> Score:
    value = _json_object(text)
    if value is None:
        return Score(False, "no JSON object found")
    required = {"model", "gpu", "memory_gb", "supports_vision", "risks"}
    missing = required - set(value)
    if missing:
        return Score(False, f"missing keys: {', '.join(sorted(missing))}")
    if value.get("memory_gb") != 192:
        return Score(False, "memory_gb must be 192")
    if value.get("supports_vision") is not True:
        return Score(False, "supports_vision must be true")
    if not isinstance(value.get("risks"), list) or len(value["risks"]) != 3:
        return Score(False, "risks must be a list of 3 items")
    return Score(True, "schema and values valid")


def score_vision(text: str) -> Score:
    value = _json_object(text)
    if value is None:
        return Score(False, "no JSON object found")
    checks = {
        "memory_gb": 192,
        "rocm_major": 7,
        "node": "SHANGHAI-07",
        "ticket": "VISION-4821",
    }
    wrong = [key for key, expected in checks.items() if value.get(key) != expected]
    if wrong:
        return Score(False, f"wrong fields: {', '.join(wrong)}")
    return Score(True, "all four fields read correctly")


def score_table_vision(text: str) -> Score:
    value = _json_object(text)
    if value is None:
        return Score(False, "no JSON object found")
    checks = {"node_b": "SH-02", "gpu_c": 2, "hbm_a": 192}
    wrong = [key for key, expected in checks.items() if value.get(key) != expected]
    if wrong:
        return Score(False, f"wrong fields: {', '.join(wrong)}")
    return Score(True, "table cells read correctly")


def score_summary(text: str) -> Score:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    bullets = [line for line in lines if line.startswith("- ")]
    if len(bullets) != 3:
        return Score(False, f"expected 3 bullet lines, got {len(bullets)}")
    checks = ["192", "262144", "7.2"]
    wrong = [needle for needle, line in zip(checks, bullets) if needle not in line]
    if wrong:
        return Score(False, f"missing values: {', '.join(wrong)}")
    return Score(True, "3 bullets with required values")


def score_needle(text: str) -> Score:
    return (
        Score(True, "needle recovered")
        if "ORBIT-7319" in text
        else Score(False, "needle ORBIT-7319 not found")
    )


REASONING_PROMPT = """A cluster has 3 nodes. Each node has 8 AMD Instinct MI300X GPUs.
Each GPU has 192 GB of HBM. 37% of the total HBM is reserved for model weights.
Of the remaining HBM, 15% is reserved for KV cache.
How many GB remain for activations and workspace? Round to one decimal place.
End your answer with the final number in GB."""

CODE_PROMPT = """Write a Python function merge_intervals(intervals) that merges all
overlapping closed intervals and returns the sorted result. Input is a list of
[start, end] integer pairs. Handle empty input and touching intervals such as
[[1, 4], [4, 5]]. Return only a Python code block, no explanation."""

JSON_PROMPT = """Return only one JSON object describing a fictional AMD GPU node.
It must contain exactly these keys:
model (string), gpu (string), memory_gb (number, use 192),
supports_vision (boolean, use true), risks (array of exactly 3 short strings).
Do not wrap the JSON in Markdown."""

VISION_PROMPT = """Read the instrument panel in the image. Return only one JSON object
with exactly these keys: memory_gb (number), rocm_major (number),
node (string), ticket (string). Copy the values exactly as printed."""

TABLE_VISION_PROMPT = """Read the inventory table in the image. Return only one JSON
object with exactly these keys: node_b (string), gpu_c (number), hbm_a (number).
Use the values from the table, not the column labels."""

SUMMARY_PROMPT = """Summarize the document below in exactly 3 bullet lines.
Each line must start with "- ". Put 192 in the first line, 262144 in the second
line, and 7.2 in the third line. No title, no extra text.

AMD Instinct MI300X nodes expose 192 GB of HBM3 per accelerator. A single node
can run eight accelerators with tensor parallelism. The inference stack uses
ROCm 7.2, vLLM and a paged KV cache. Long-context serving needs careful admission
control because a 262144-token request can occupy the cache for a long time.
Operators should monitor TTFT, queue depth and HBM pressure instead of only
watching tokens per second."""

NEEDLE = "ORBIT-7319"


def build_needle_document() -> str:
    filler = (
        "AMD Instinct clusters expose large HBM pools. Operators must reserve memory "
        "for weights, KV cache, activations and workspace. Scheduler logs are noisy "
        "and contain many numbers, but only one access code is valid. "
    )
    paragraphs = [f"Paragraph {index:03d}: {filler}" for index in range(1, 141)]
    paragraphs[96] = (
        "Paragraph 097: Maintenance note. The access code for the read-only audit "
        f"is {NEEDLE}. Copy it exactly; it is case sensitive."
    )
    return "\n\n".join(paragraphs)


NEEDLE_PROMPT = (
    "Read the document below and find the access code for the read-only audit. "
    "Answer with the code only.\n\n" + build_needle_document()
)

SCENARIOS: dict[str, Scenario] = {
    "reasoning": Scenario(
        key="reasoning",
        title="多步算力预算",
        prompt=REASONING_PROMPT,
        max_tokens=512,
        validator=score_reasoning,
        mock_output="2467.6 GB",
    ),
    "code": Scenario(
        key="code",
        title="区间合并代码",
        prompt=CODE_PROMPT,
        # GLM-5.3-Flash is a reasoning model: it spends the whole budget on
        # reasoning_content and returns an empty body at 768 tokens.
        max_tokens=2048,
        validator=score_code,
        mock_output="""```python
def merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged
```""",
    ),
    "json": Scenario(
        key="json",
        title="结构化 JSON",
        prompt=JSON_PROMPT,
        max_tokens=384,
        validator=score_json,
        mock_output=json.dumps(
            {
                "model": "MI300X",
                "gpu": "AMD Instinct",
                "memory_gb": 192,
                "supports_vision": True,
                "risks": ["driver drift", "queueing", "model updates"],
            }
        ),
    ),
    "vision": Scenario(
        key="vision",
        title="仪表盘视觉读取",
        prompt=VISION_PROMPT,
        max_tokens=384,
        validator=score_vision,
        needs_image=True,
        mock_output=json.dumps(
            {
                "memory_gb": 192,
                "rocm_major": 7,
                "node": "SHANGHAI-07",
                "ticket": "VISION-4821",
            }
        ),
    ),
    "table_vision": Scenario(
        key="table_vision",
        title="表格视觉读取",
        prompt=TABLE_VISION_PROMPT,
        max_tokens=384,
        validator=score_table_vision,
        needs_image=True,
        image_name="table-panel.png",
        mock_output=json.dumps({"node_b": "SH-02", "gpu_c": 2, "hbm_a": 192}),
    ),
    "long_context": Scenario(
        key="long_context",
        title="长文档定位",
        prompt=NEEDLE_PROMPT,
        max_tokens=256,
        validator=score_needle,
        mock_output=NEEDLE,
    ),
    "summary": Scenario(
        key="summary",
        title="三行摘要",
        prompt=SUMMARY_PROMPT,
        max_tokens=320,
        validator=score_summary,
        mock_output="- MI300X has 192 GB HBM3 per accelerator.\n- Context can reach 262144 tokens.\n- The stack uses ROCm 7.2.",
    ),
}

FREE_PROFILE = ("reasoning", "code", "json", "vision", "long_context")
FULL_PROFILE = FREE_PROFILE + ("summary", "table_vision")


def select_scenarios(value: str | None, profile: str = "free") -> list[Scenario]:
    if value:
        keys = [item.strip() for item in value.split(",") if item.strip()]
    else:
        keys = list(FULL_PROFILE if profile == "full" else FREE_PROFILE)
    unknown = [key for key in keys if key not in SCENARIOS]
    if unknown:
        raise ValueError(f"Unknown scenario(s): {', '.join(unknown)}")
    return [SCENARIOS[key] for key in keys]


def build_messages(scenario: Scenario, image_path: Path | None) -> list[dict]:
    if not scenario.needs_image:
        return [{"role": "user", "content": scenario.prompt}]
    if image_path is None:
        raise ValueError("vision scenario requires an image")
    return [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": scenario.prompt},
                {
                    "type": "image_url",
                    "image_url": {"url": image_data_url(image_path)},
                },
            ],
        }
    ]
