"""Generate the 403 troubleshooting Gallery notebook JSON."""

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
# 免费额度用完后返回 403 adp_enrollment_required：一次完整的排查实录

这两个模型都跑在 **AMD Instinct GPU** 上，通过魔搭（ModelScope）的 `AMD_Dev`
Model API 提供推理服务，底层是 ROCm 软件栈：

- GLM-5.3-Flash：`studio-amd-dev-model-api.api-inference.modelscope.net/v1`
- DeepSeek-V4-Flash-Vision-Exp：`studio-amd-dev-model-api-2.api-inference.modelscope.net/v1`

三个核心结论：

1. 403 `adp_enrollment_required` 是账号资格问题，重试无效；
2. 魔搭「我的 Notebook」的 100 小时额度不等于 API 调用资格，两者是独立账号体系；
3. 诊断动作本身有成本：空输入探测不耗额度，真实输入探测耗 1 次。
"""
    ),
    md(
        """
## 0. 环境说明

依赖（可用 pip 安装）：

```text
requests>=0.27
```

项目其余部分见 `requirements.txt`。

没有 `MODELSCOPE_SDK_TOKEN` 时，下面的探测会真的发出请求并拿到网关的
401/403 响应，这本身就是排查的一部分，也不会消耗免费额度
（额度只在推理真正执行时扣除）。
"""
    ),
    md("## 1. 先确认端点本身是通的"),
    code(
        """
import json
import os

import requests

ENDPOINTS = {
    "glm": "https://studio-amd-dev-model-api.api-inference.modelscope.net/v1",
    "deepseek": "https://studio-amd-dev-model-api-2.api-inference.modelscope.net/v1",
}

token = os.environ.get("MODELSCOPE_SDK_TOKEN", "")
if not token:
    print("MODELSCOPE_SDK_TOKEN 未设置，跳过网络探测。")
else:
    for label, base in ENDPOINTS.items():
        r = requests.get(
            base + "/models",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        )
        print(f"{label:9s} /models -> HTTP {r.status_code}")
"""
    ),
    md(
        """
`/v1/models` 返回 200 说明 token 本身还有效。这一步很关键：**如果 403 的同时
`/models` 还是通的，那问题就不在鉴权上**，没必要去查 token。
"""
    ),
    md("## 2. 触发 403 并读响应体，而不是读状态码"),
    code(
        """
def probe_chat(base: str, token: str) -> dict:
    r = requests.post(
        base + "/chat/completions",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={
            "model": "glm-5.3-flash",
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 16,
        },
        timeout=60,
    )
    try:
        return {"status": r.status_code, "body": r.json()}
    except ValueError:
        return {"status": r.status_code, "body": r.text}


result = probe_chat(ENDPOINTS["glm"], token)
print(result["status"])
print(json.dumps(result["body"], ensure_ascii=False, indent=2))
"""
    ),
    md(
        """
响应体长这样（实测 2026-10-29）：

```json
{"error":{"message":"The current account status does not allow model access.",
 "type":"model_api_error","code":"adp_enrollment_required",
 "details":{"trial_used":10,"trial_limit":10,
 "enrollment_url":"https://amd-dev-llm-gateway.ms.show/v1/integrations/adp/connect?ticket=..."}}}
```

`details.trial_used` 和 `trial_limit` 相等，答案已经写在脸上了：额度用尽，账号未登记。
"""
    ),
    md("## 3. 把 403 的归属自动化：一张判定表"),
    code(
        """
def classify(error_body: dict) -> str:
    \"\"\"按 code 分流，不看状态码文案。\"\"\"
    err = (error_body or {}).get("error", {})
    code = err.get("code", "")
    details = err.get("details", {}) or {}

    if code == "admission_unavailable":
        return "RATE_LIMIT_RETRYABLE"          # 429 限流，退避后可以重试
    if code == "adp_enrollment_required":
        used = details.get("trial_used")
        limit = details.get("trial_limit")
        if used is not None and used == limit:
            return "TRIAL_EXHAUSTED_BIND_ADP"   # 10 次确实用完，去绑 ADP
        return "NOT_ENROLLED_BIND_ADP"          # 资格问题，同样去绑 ADP
    if code:
        return f"OTHER::{code}"
    return "UNKNOWN"


verdict = classify(result["body"])
print(f"verdict: {verdict}")
"""
    ),
    md(
        """
口诀：**429 的话服务端在说「等等」，403 的话服务端在说「你不配」**。
后者加多少重试都是同一个结果，还会白等超时。
"""
    ),
    md("## 4. 取出最新的 enrollment_url（ticket 是一次性的）"),
    code(
        """
def enrollment_url(error_body: dict):
    return (error_body or {}).get("error", {}).get("details", {}).get("enrollment_url")


url = enrollment_url(result["body"])
print("enrollment_url:", url)
print("每次请求都会刷新，不要复用文章里的旧链接。")
"""
    ),
    md(
        """
打开这个地址，最终会跳到 AMD 官方 OAuth：

```text
https://developer.amd.com.cn/api/api/Oauth/Authorize?scope=amdid&...
```

授权完成的标志是回调地址出现：

```text
https://amd-dev-llm-gateway.ms.show/v1/integrations/adp/oauth/callback
```
"""
    ),
    md("## 5. 别用「Notebook 显示 100 小时」判断资格"),
    md(
        """
实测踩坑：魔搭「我的 Notebook」页面显示「方式三 AMD GPU环境 剩余额度
100小时00分钟」，但 API 网关仍然返回 `adp_enrollment_required`。

原因是 **ModelScope 账号和 AMD AI 开发者计划是两个独立账号体系**。
Notebook 那 100 小时由 ModelScope 侧自动发放，不需要输 AMD 密码；
API 调用资格的 OAuth 授权必须登录 AMD 开发者计划。

所以判定资格只能看 OAuth 回调，不能看 Notebook 额度。
"""
    ),
    md("## 6. 探测链路时用空输入，不要用真实输入"),
    md(
        """
在 Gradio 后端做了两组对照探测，结果完全不同：

| 探测 | 到达 handler | 流事件 | 是否消耗额度 |
|---|---|---|---|
| `text=""` 空输入 | 是，不需登录 | estimation / process_starts / process_generating / process_completed | 否 |
| `text="ping"` 真实输入 | 是 | 同上 | **是，消耗 1 次** |

结论：**空输入能验证链路可达性和是否需要登录，且不花额度**。
把「不问模型也能回答的问题」先问完，再决定要不要花一次真实调用。
"""
    ),
    md("## 7. 403 之后还有第二道墙：Router ID 门禁"),
    md(
        """
即使额度问题解决，界面上仍会撞到 Router ID 试用身份门禁。两个模型的
Gradio 后端对任何真实输入都返回同一句：

```text
魔搭没有提供稳定的 Router ID，暂时无法确认试用身份。
```

实测 TTFT：GLM 侧 679.6 ms，DeepSeek 侧 326.9 ms。响应这么快且文案完全一致，
说明不是模型在生成，是 handler 里的前置判断直接短路了。

找过但不存在的本地 Router ID 来源：

- `modelscope.cn/api/v1/dolphin/router` -> 404
- `modelscope.cn/api/v1/models/AMD_Dev/Model-API-2` -> 404 `record not found`
- `modelscope.cn/api/v1/studios/AMD_Dev/Model-API-2` -> 404

这道门只能等平台侧修，或等账号资格被正确识别后自然消失。
"""
    ),
    md("## 8. 结论"),
    md(
        """
1. 额度、资格、限流是三件不同的事，响应体里的 `code` 和 `details` 已经区分好，读它比试错便宜。
2. 平台侧自动发放的额度不等于账号资格，同时到账纯属巧合。
3. 诊断动作本身有成本，排查付费 API 时先把免费能问的问完。

ADP 绑定涉及 AMD 账号密码和短信验证码，只能由账号本人完成。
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
    path = Path("notebooks/adp_403_troubleshooting.ipynb")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(notebook, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(path)


if __name__ == "__main__":
    main()
