# 灵感流发布信息

## 名称

AMD Instinct 双模型 API 实测：GLM-5.3-Flash × DeepSeek-V4-Flash-Vision

## 简介

用同一套 OpenAI 兼容客户端，在魔搭 AMD_Dev 的两个 AMD Instinct 推理端点上
顺序执行 5 个固定场景：算力预算、区间合并代码、结构化 JSON、仪表盘视觉读取和
长文档定位。项目自动记录 TTFT、总延迟、解码吞吐、Token 用量和错误码，
并在本地执行代码单元测试，最后生成可复现的报告与文章。

默认 mock 模式不访问网络；设置 `MODELSCOPE_SDK_TOKEN` 和
`AMD_LAB_CONFIRM_LIVE=1` 后才会发出真实请求。

## 标签

```text
AMD GPU激励计划
AMD Model API
ROCm
GLM-5.3-Flash
DeepSeek-V4-Flash-Vision
推理评测
```

## 封面

`assets/cover.png`（1600 x 900，16:9）

发布表单要求：封面为 PNG/JPG 等常见格式，建议 16:9，文件小于 10MB；
名称不超过 128 个字符，单个标签不超过 20 个字符。

## 相关模型

- `ZhipuAI/GLM-5.3-Flash`
- `AMD_Dev/DeepSeek-V4-Flash-Vision-Exp-FP8-DSpark`

## 相关活动

发布时选择当前有效的 AMD × 魔搭 2.0 活动；如果页面没有对应选项，先不要随便
绑定到已经结束的 1.0 活动（`events/247`）。

## 上传文件

```text
notebooks/amd_model_api_benchmark.ipynb
src/amd_lab/*.py
requirements.txt
article/template.md
assets/cover.png
evidence/amd-model-api-glm.png
evidence/amd-model-api-deepseek.png
```

## 公开范围

公开。
