# 403 排查实录发布信息

> 第 2 篇。与第 1 篇（双模型 API 实测）主题不重叠，内容全部来自本次真实排查过程。

## 名称（注意 Name 的字符限制）

服务端校验只允许数字、字母、下划线、短横线和点。实测被拒过两次：

1. `AMD Instinct 双模型 API 实测：GLM-5.3-Flash × DeepSeek-V4-Flash-Vision`
   -> 400 `Code 10010202004`。被拒的是 Name 里的 `×`(U+00D7) 和全角冒号 `：`，
   **不是** Path 里的短横线（短横线合法）。
2. 本文的 H1 里也有一个全角冒号，同样不能直接当 Name 用。

推荐的 Name（已避开 `×` 和 `：`，标题用空格代替全角冒号）：

```text
AMD Model API 403 adp_enrollment_required 排查实录
```

Path 建议：

```text
amd-model-api-403-adp-enrollment-troubleshooting
```

如果创建时仍被 400 拦，按第 1 篇的套路走：先用纯 ASCII 名称加一个探针 Path 创建成功，
再用 `PUT /api/v1/gallery` 把 Name/Path 改成目标值（`PATCH` 是 404，只有 PUT 是更新）。

## 简介

免费额度用完后网关返回 403 `adp_enrollment_required`，这篇记录完整的排查过程：
为什么 403 不是限流也不是 token 失效、为什么「我的 Notebook」显示 100 小时额度
却依然不通、Router ID 门禁在哪、以及 429 和 403 的区分方法。

文中所有结论都有对应的响应体、状态码和页面截图。顺带记录一个反直觉的发现：
排查动作本身会消耗额度，空输入探测不耗额度，真实输入探测耗 1 次。

## 标签

```text
AMD GPU激励计划
AMD Model API
ROCm
ADP
排错
```

单个标签不超过 20 个字符。第 1 篇已占用 `AMD GPU激励计划` / `AMD Model API` / `ROCm`
三个标签，第 2 篇沿用同三个能保证被活动检索到，`ADP` 和 `排错` 用于区分主题。

## 封面

`assets/cover-403.png`（1600 x 900，16:9）

## 上传文件

```text
article/adp-403-troubleshooting.md
assets/cover-403.png
outputs/run-browser-20261029-180401/raw/gradio-noauth-gate-probe.json
outputs/run-browser-20261029-180401/raw/router-gate-both-models.json
```

前两个是正文和封面，后两个是排查的原始证据。JSON 里只有状态码、端点和助手回复文案，
不含 token、cookie 或 Authorization。

## 公开范围

公开。

## 发布前检查

- [ ] Name 里没有 `×`(U+00D7) 和全角冒号 `：`
- [ ] 正文没有 `{{...}}` 占位符
- [ ] 没有 `ms-` 开头的 token 字符串
- [ ] 标签含 `AMD GPU激励计划`、`AMD Model API`、`ROCm`
- [ ] 与第 1 篇内容不重复（第 1 篇是实测数据，本篇是 403 排查）
- [ ] 不重复投递到已结束的 1.0 活动 `events/247`
