# 端点环境证据

采集时间：2026-10-29

## 来源

- `https://modelscope.cn/studios/AMD_Dev/Model-API`
- `https://modelscope.cn/studios/AMD_Dev/Model-API-2`

两张截图都是在未登录状态下打开的公开创空间页面，只记录页面本身展示的运行环境信息，
不包含账号、Token 或个人信息。

## 观察到的差异

| 端点 | 页面展示 | 环境诊断 |
|---|---|---|
| GLM-5.3-Flash | 8 x AMD Instinct MI300X | 每卡 191.7 GiB，ROCm 7.2.53211 |
| DeepSeek-V4-Flash-Vision-Exp | 4 x AMD Instinct MI308X | 每卡 191.7 GiB，ROCm 7.2.26015 |

GLM 的创空间文档里写的是 MI308X，但公开页面当前的环境诊断显示 MI300X。
本文和配置以**页面实时展示**为准，并在文章里注明了这一点。

## 文件

- `amd-model-api-glm.png`
- `amd-model-api-deepseek.png`
