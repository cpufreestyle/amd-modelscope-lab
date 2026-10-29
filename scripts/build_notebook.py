"""Generate the Gallery notebook JSON without requiring nbformat."""

from __future__ import annotations

import json
from pathlib import Path


def md(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": source.strip("\n").splitlines(keepends=True),
    }


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.strip("\n").splitlines(keepends=True),
    }


CELLS = [
    md(
        """
# AMD Instinct 双模型 API 实测：GLM-5.3-Flash vs DeepSeek-V4-Flash-Vision

这个 Notebook 用同一套 OpenAI 兼容客户端，顺序跑 5 个固定场景：

1. 多步算力预算
2. 区间合并代码（本地执行单元测试）
3. 结构化 JSON
4. 仪表盘视觉读取
5. 长文档定位

默认是 **mock 模式**，不会访问网络，也不会消耗免费额度。只有同时满足下面两个条件才会发真实请求：

- 当前环境有 `MODELSCOPE_SDK_TOKEN`
- 设置 `AMD_LAB_CONFIRM_LIVE=1`

真实运行前请确认你接受消耗 10 次免费调用。
"""
    ),
    md(
        """
## 1. 找到项目根目录并加载模块

ModelScope 的 Gallery 会把上传的文件**平铺**到仓库根目录，所以 `src/` 这层
可能不存在。这里两种布局都支持：有 `src/` 就按包导入，只有平铺的 `.py`
就直接把当前目录加进 `sys.path`。
"""
    ),
    code(
        """
from pathlib import Path
import importlib.util
import os
import sys
import types

ROOT = Path.cwd()

# ModelScope Gallery flattens uploaded files into the repository root, so the
# src/ package directory may not exist. Support both layouts.
if (ROOT / "src" / "amd_lab").is_dir():
    sys.path.insert(0, str(ROOT / "src"))
    LAYOUT = "package (src/amd_lab)"
elif (ROOT / "client.py").is_file() and (ROOT / "benchmark.py").is_file():
    sys.path.insert(0, str(ROOT))
    # The upload drops the package directory, so rebuild amd_lab from the loose
    # modules before any cell imports it.
    MODULES = (
        "benchmark", "article", "client", "config", "fonts", "metrics",
        "prompts", "report",
    )
    package = types.ModuleType("amd_lab")
    package.__path__ = [str(ROOT)]
    # Relative imports inside the modules need __version__ on the package.
    package.__version__ = "0.1.0"
    sys.modules["amd_lab"] = package
    for name in MODULES:
        path = ROOT / f"{name}.py"
        if not path.is_file():
            continue
        spec = importlib.util.spec_from_file_location(f"amd_lab.{name}", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[f"amd_lab.{name}"] = module
        spec.loader.exec_module(module)
        setattr(package, name, module)
    sys.modules["amd_lab"] = package
    LAYOUT = f"flattened ({len(package.__path__) and len(MODULES)} modules rebound)"
else:
    raise RuntimeError(
        "Neither src/amd_lab nor the flattened module files were found. "
        "Run this notebook from the amd-modelscope-lab project."
    )

print(f"project root: {ROOT}")
print(f"layout:       {LAYOUT}")
"""
    ),
    md(
        """
## 2. 选择运行模式

`MODE=mock` 只验证采集、评分和报告链路；`MODE=live` 才会调用两个 AMD_Dev 端点。
"""
    ),
    code(
        """
from amd_lab.config import TARGETS, get_token, token_fingerprint
from amd_lab.prompts import select_scenarios

token = get_token(required=False)
confirm_live = os.environ.get("AMD_LAB_CONFIRM_LIVE") == "1"
MODE = "live" if token and confirm_live else "mock"

print(f"token: {token_fingerprint(token)}")
print(f"mode:  {MODE}")
if token and not confirm_live:
    print("Token found, but AMD_LAB_CONFIRM_LIVE is not 1; staying in mock mode.")

targets = [TARGETS["glm"], TARGETS["deepseek"]]
scenarios = select_scenarios(None, "free")
print(f"matrix: {len(targets)} models x {len(scenarios)} scenarios = {len(targets) * len(scenarios)} calls")
"""
    ),
    md(
        """
## 3. 执行矩阵

每次调用结束后都会立刻追加到 `calls.jsonl`，即使中途中断也不会丢掉已经产生的证据。
"""
    ),
    code(
        """
import time
from amd_lab.benchmark import run_suite
from amd_lab.report import write_report

stamp = time.strftime("%Y%m%d-%H%M%S") + f"-{time.time_ns() % 1_000_000:06d}"
run_dir = ROOT / "outputs" / f"notebook-{stamp}"
run_dir = run_suite(
    targets=targets,
    scenarios=scenarios,
    token=token,
    out_dir=run_dir,
    mode=MODE,
    profile="free",
    max_calls=10,
    timeout_s=600,
    progress=print,
)
payload = write_report(run_dir)
print(f"\\nrun directory: {run_dir}")
"""
    ),
    md("## 4. 查看报告"),
    code(
        """
report_text = (run_dir / "report.md").read_text(encoding="utf-8")
try:
    from IPython.display import Markdown, Image, display

    display(Markdown(report_text))
    display(Image(filename=str(run_dir / "benchmark.png")))
except ImportError:
    print(report_text)
    print(f"chart: {run_dir / 'benchmark.png'}")
"""
    ),
    md(
        """
## 5. 生成投稿文章

mock 运行只能生成预览；真实运行才会生成可投稿版本。
"""
    ),
    code(
        """
from amd_lab.article import render_article

if MODE == "live":
    out_path = ROOT / "article" / "amd-model-api-practice.md"
else:
    out_path = run_dir / "article-preview.md"

template = ROOT / "article" / "template.md"
if template.is_file():
    render_article(
        run_dir,
        template_path=template,
        out_path=out_path,
        allow_mock=(MODE == "mock"),
    )
    print(out_path)
else:
    # The Gallery upload is flattened and drops article/template.md, so article
    # rendering is skipped instead of failing the whole notebook.
    print(f"template not found at {template}; skipped article rendering.")
    print(f"report is available at: {run_dir / 'report.md'}")
"""
    ),
    md(
        """
## 6. 下一步

- 真实运行后，把 `article/amd-model-api-practice.md` 和 `article/assets/benchmark.png` 一起发布到开发者实践。
- 把这个 Notebook、`src/`、`requirements.txt` 和封面一起发布到灵感流。
- 发布时带上标签 `AMD GPU激励计划`。
"""
    ),
]


def main() -> None:
    notebook = {
        "cells": CELLS,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.10"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    path = Path("notebooks/amd_model_api_benchmark.ipynb")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(notebook, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(path)


if __name__ == "__main__":
    main()
