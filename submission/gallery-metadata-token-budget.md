# 推理 token 预算发布信息

> 第 3 篇，也是最后一篇（每魔搭 ID 上限 3 篇）。

## 名称

Name 不能含 `×`(U+00D7) 和全角冒号 `：`，用空格代替：

```text
GLM-5.3-Flash 推理吃光 max_tokens 预算实录
```

Path 建议：

```text
glm-53-flash-reasoning-token-budget
```

## 简介

GLM-5.3-Flash 在「只输出 Python 代码」场景下返回 `status=ok` 但 `content` 长度为 0，
同一个场景 DeepSeek-V4-Flash 只用 104 个 token 就答对。

根因是 `reasoning_content` 和 `content` 共享同一个 `max_tokens` 预算：
推理内容在思考阶段就把 768 个 token 用光，服务端以 `finish_reason=length` 结束流，
正文一个字符都没出现。文章给出只依赖四个字段的判定函数，并说明为什么修法是提
`max_tokens` 而不是改 prompt。

## 标签

```text
AMD GPU激励计划
AMD Model API
ROCm
GLM-5.3-Flash
推理模型
```

前三个与前两篇一致以便活动检索，后两个区分主题。

## 封面

`assets/cover-token-budget.png`（1600 x 900，16:9）

## 上传文件

```text
notebooks/reasoning_token_budget.ipynb
article/reasoning-token-budget.md
assets/cover-token-budget.png
outputs/run-live-20261029-205044/calls.jsonl
outputs/run-live-20261029-205044/manifest.json
```

`calls.jsonl` 是 10 次真实调用的原始记录（文章里所有数字的来源），
`manifest.json` 证明 `"mode": "live"`。两者都不含 token 或 cookie。

## 发布前检查

- [ ] Name 里没有 `×`(U+00D7) 和全角冒号 `：`
- [ ] 正文没有 `{{...}}` 占位符
- [ ] 没有 `ms-` 开头的 token 字符串
- [ ] 标签含 `AMD GPU激励计划`、`AMD Model API`、`ROCm`
- [ ] 与第 1 篇（实测数据）、第 2 篇（403 排查）主题不重叠
- [ ] 这是第 3 篇，达到每魔搭 ID 上限，发布后不再新增
