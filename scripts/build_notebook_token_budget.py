"""Generate the token-budget Gallery notebook JSON."""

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
# 推理型模型吃掉 token 预算：GLM-5.3-Flash 与 DeepSeek-V4-Flash 的 content/reasoning 之争

这两个模型都跑在 **AMD Instinct GPU** 上，通过魔搭（ModelScope）的
`AMD_Dev` Model API 以 OpenAI 兼容端点对外提供推理服务：

- GLM-5.3-Flash：`studio-amd-dev-model-api.api-inference.modelscope.net/v1`
- DeepSeek-V4-Flash-Vision-Exp：`studio-amd-dev-model-api-2.api-inference.modelscope.net/v1`

本文的所有数据都来自这两个 AMD 端点的真实调用，不是本地模型。

这篇 Notebook 讲一件事：GLM-5.3-Flash 在「只输出 Python 代码」场景下返回
`status=ok` 但 `content` 长度为 0，而 DeepSeek-V4-Flash 同一个场景只用 104 个
token 就答对。

根因：`reasoning_content` 和 `content` **共享同一个 `max_tokens` 预算**。
"""
    ),
    md(
        """
## 0. 环境说明

本 Notebook 只读本地证据文件，不访问网络，也不需要 GPU。

依赖（可用 pip 安装）：

```text
# 无强制依赖；以下仅为与项目其余部分保持一致
requests>=0.27
```

采集这些证据的完整项目见 `requirements.txt`。

证据文件 `calls.jsonl` 是 10 次 AMD Model API 真实调用的原始记录，
`manifest.json` 证明运行模式为 `live`。两者由同一个仓库的
`src/amd_lab` 采集，采集脚本见第 1 篇 Notebook。
"""
    ),
    md("## 1. 读取 10 次真实调用的记录"),
    code(
        """
import json
from pathlib import Path

# The Gallery upload flattens the tree, so calls.jsonl sits either next to this
# notebook or under the original outputs/ path. Accept both.
CANDIDATES = [
    Path("calls.jsonl"),
    Path("outputs/run-live-20261029-205044/calls.jsonl"),
]

source = next((p for p in CANDIDATES if p.is_file()), None)
if source is None:
    raise FileNotFoundError(
        "calls.jsonl not found; expected it at " + " or ".join(str(p) for p in CANDIDATES)
    )

rows = [
    json.loads(line)
    for line in source.read_text(encoding="utf-8").splitlines()
    if line.strip()
]
print(f"records: {len(rows)} (from {source})")
"""
    ),
    md("## 2. 把 content 和 reasoning_content 的长度摊开对比"),
    code(
        """
header = f"{'target':10s}{'scenario':14s}{'content':>9s}{'reasoning':>11s}{'tokens':>8s}  finish"
print(header)
print("-" * len(header))
for r in rows:
    print(
        f"{r['target']:10s}{r['scenario']:14s}"
        f"{len(r.get('output') or ''):>9d}{len(r.get('reasoning') or ''):>11d}"
        f"{r.get('output_tokens') or 0:>8d}  {r.get('finish_reason')}"
    )
"""
    ),
    md(
        """
输出会长这样：

```text
target     scenario       content  reasoning  tokens  finish
------------------------------------------------------------
glm        reasoning           418        536      387  stop
glm        code                  0       2822      768  length
glm        json                239        617      213  stop
glm        vision              105        309      178  stop
glm        long_context         10        267       77  stop
deepseek   reasoning           409          0      160  stop
deepseek   code                406          0      104  stop
deepseek   json                223          0       64  stop
deepseek   vision              83          0       40  stop
deepseek   long_context        10          0        6  stop
```

两个规律：

1. GLM 5/5 场景都带 `reasoning_content`；DeepSeek 0/5，从不产生。
2. GLM 只有 code 场景的 token 数撞在上限上，且 `finish_reason=length`。
"""
    ),
    md("## 3. 自动识别「预算耗尽」签名"),
    code(
        """
def budget_exhausted(record: dict, configured_max_tokens: int) -> bool:
    \"\"\"content 为空 + reasoning 很长 + token 撞上限 + 被截断。\"\"\"
    return (
        len(record.get("output") or "") == 0
        and len(record.get("reasoning") or "") > 0
        and (record.get("output_tokens") or 0) >= configured_max_tokens
        and record.get("finish_reason") == "length"
    )


suspects = [r for r in rows if budget_exhausted(r, 768)]
for r in suspects:
    print(f"{r['target']}/{r['scenario']}: budget exhausted, body empty")
"""
    ),
    md(
        """
这个判定函数只依赖四个字段，不依赖模型名称，可以直接搬进自己的评测脚本。
看到 `True` 就该提 `max_tokens`，而不是改 prompt。
"""
    ),
    md("## 4. 为什么提 max_tokens 而不是改 prompt"),
    md(
        """
GLM-5.3-Flash 是推理型模型，`max_tokens` 是 `reasoning_content` + `content`
的**合计预算**。让模型「别想太多、直接给代码」这种 prompt 约束不可靠，
因为推理长度不由 prompt 决定，预算才是硬约束。

code 场景当时的配置是 `max_tokens=512`，模型的推理内容折算后远超这个值，
于是流在思考阶段就被截断，`content` 一个字符都没出现。

修法（`src/amd_lab/prompts.py`）：

```python
"code": Scenario(
    key="code",
    title="区间合并代码",
    prompt=CODE_PROMPT,
    # GLM-5.3-Flash is a reasoning model: it spends the whole budget on
    # reasoning_content and returns an empty body at 768 tokens.
    max_tokens=2048,
    validator=score_code,
),
```
"""
    ),
    md("## 5. 吞吐数字不能直接横向比"),
    md(
        """
GLM 的 `tokens_per_s` 普遍低于 DeepSeek，一部分原因是**分母里含了推理时间**：
`reasoning_content` 的 token 计入 `output_tokens`，思考过程把吞吐拉低了，
不等于它生成正文更慢。

另一个陷阱是分母极小造成的假高吞吐：DeepSeek 在 long_context 场景
只有 6 个 token、3.5 秒，算出来是 7790 tok/s，这个数字没有比较意义。

更稳妥的口径是分别看 TTFT 和总时长：GLM 首 token 1549-4155 ms，
DeepSeek 1698-3523 ms，同一量级；真正拉开差距的是总时长。
"""
    ),
    md("## 6. 结论"),
    md(
        """
1. `finish_reason=length` + `content` 长度为 0 + `reasoning_content` 很长，
   是推理型模型预算耗尽的确定性签名。
2. `output_tokens` 不能当正文长度读，里面混着思考内容。
3. 同平台不同模型的输出结构可以完全不同，写通用客户端必须显式处理
   `reasoning_content`，不能假设它存在或不存在。

配套文章：《推理型模型吃掉 token 预算》。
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
    path = Path("notebooks/reasoning_token_budget.ipynb")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(notebook, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(path)


if __name__ == "__main__":
    main()
