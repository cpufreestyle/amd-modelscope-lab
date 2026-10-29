# AMD x 魔搭 Model API 双模型实测

这是一个面向「AMD GPU x 魔搭联合激励计划 2.0」的可复现实践项目：
用同一套 OpenAI 兼容客户端，对比魔搭 AMD_Dev 创空间上的
**GLM-5.3-Flash** 与 **DeepSeek-V4-Flash-Vision-Exp**。

项目同时产出三样可直接用于投稿的东西：

1. 可一键运行的 Notebook（灵感流 / Gallery）
2. 由真实运行结果自动填充的技术文章（开发者实践）
3. 带封面、标签、发布步骤的提交包

> 当前仓库只完成了离线验证。真实 API 调用需要你自己的
> ModelScope SDK Token；没有 Token 时，所有命令都会停在预检阶段，
> 不会消耗任何免费调用次数。

## 为什么值得做

- 两个服务都跑在 AMD Instinct GPU 上：GLM 是 8 卡 MI300X / TP8，
  DeepSeek 是 4 卡 MI308X / TP4，分别代表长上下文与多模态两条路线。
- 只用一个 API 网关，就能把 TTFT、总延迟、解码吞吐、结构化输出
  和视觉理解放在同一张表里比较。
- 免费额度只有 10 次，默认 `free` 配置刚好是 5 个场景 x 2 个模型，
  不重试、不浪费；注册 ADP 后再用 `full` 配置做扩展实验。

## 快速开始

```powershell
# 0. 以开发模式安装（或者把 src 加进 PYTHONPATH）
python -m pip install -e .

# 1. 在隐藏输入的提示下设置 Token（不会落盘）
.\scripts\run-first-run.ps1

# 2. 只想先看流程，不消耗额度
python -m amd_lab run --mock
python -m amd_lab render --latest --allow-mock

# 3. 已有运行结果，重新生成报告和文章
python -m amd_lab render --latest
```

Token 也可以在当前 PowerShell 会话里显式设置：

```powershell
$env:MODELSCOPE_SDK_TOKEN = "ms-..."
python -m amd_lab doctor
```

不要把 Token 写进 `.env`、Notebook、截图或 Git 提交。

## 命令

| 命令 | 作用 |
|---|---|
| `python -m amd_lab doctor` | 检查依赖、Token 指纹和两个 API 端点 |
| `python -m amd_lab run --profile free --yes` | 5 个场景 x 2 个模型，共 10 次调用 |
| `python -m amd_lab run --profile full --yes` | 7 个场景 x 2 个模型，适合 ADP 注册后 |
| `python -m amd_lab run --mock` | 离线演练，不访问网络 |
| `python -m amd_lab render --latest` | 生成 `report.md`、图表和投稿文章 |

## 生成投稿包

真实运行完成后，可以用下面的命令生成一个只包含源码、Notebook、文章、封面、
证据和发布清单的压缩包（自动排除 `outputs/`、`.git` 和缓存）：

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\make-submission-bundle.ps1
```

如果没有 live 文章，脚本仍会生成离线源码包，并明确提示先跑真实实验。

## 目录

```text
src/amd_lab/          客户端、指标、场景、报告与文章渲染
notebooks/            灵感流投稿用 Notebook
article/              文章模板与渲染结果
submission/           发布清单与 Gallery 元数据
scripts/              Windows 一键运行与验证脚本
assets/               封面与图表
evidence/             端点环境截图（不含账号信息）
tests/                离线单元测试
```

## 数据与隐私

- 运行记录只保存响应文本、耗时、Token 用量和错误码。
- 不保存 Authorization、Cookie、SDK Token 或原始请求头。
- 所有输出都在 `outputs/<run-id>/`，已加入 `.gitignore`。
- 默认不开启 API 的 Prompt Capture；这是客户端侧的可复现实验。

## 参考

- [GLM-5.3-Flash Model API 文档](https://modelscope.cn/studios/AMD_Dev/Model-API)
- [DeepSeek-V4-Flash-Vision-Exp 文档](https://modelscope.cn/studios/AMD_Dev/Model-API-2)
- [魔搭 API-Inference 使用限制](https://modelscope.cn/docs/model-service/API-Inference/limits)
