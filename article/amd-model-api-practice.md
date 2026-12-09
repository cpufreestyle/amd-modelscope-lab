# 把 10 次免费额度用在刀刃上：AMD Instinct 上双模型 API 实测

> 本文配套一个可复现的 Notebook 和命令行工具。所有数字由脚本自动写入，没有手填。
> 运行 ID：`run-live-20261029-205044`，日期：2026-10-29。


## 一、为什么选这两个模型

魔搭的 AMD GPU Model API 把两个很有代表性的模型放在了同一个 OpenAI 兼容入口后面：

- **GLM-5.3-Flash**：单节点 8 张 AMD Instinct MI300X（每卡 191.7 GiB）、TP8，
  最大上下文 262144 tokens。
- **DeepSeek-V4-Flash-Vision-Exp**：单节点 4 张 AMD Instinct MI308X（每卡 191.7 GiB）、
  TP4，原生支持文本、图片和视频输入。

前者适合长上下文和通用文本任务，后者适合把“看图”直接放进业务流程。两者都不是
让开发者自己装 ROCm、拉权重、调 vLLM/SGLang，而是把推理服务做成一个可以直接调用的
HTTP 端点。这对想验证 AMD GPU 是否适合自己的团队，门槛低得多。

> 说明：GLM 创空间的说明文档写的是 MI308X，但 2026-10-29 的公开页面环境诊断显示
> 8 x MI300X。本文以页面实时展示为准，截图见仓库 `evidence/`。

| 端点 | 模型 | 部署规格 | Base URL |
|---|---|---|---|
| GLM-5.3-Flash | `glm-5.3-flash` | 8 x AMD Instinct MI300X (191.7 GiB) / TP8 / ROCm 7.2 | `https://studio-amd-dev-model-api.api-inference.modelscope.net/v1` |

## 二、实验设计

免费额度只有 10 次初始调用，所以实验不能铺得太大。默认矩阵是 **5 个场景 × 2 个模型
= 10 次调用**，顺序执行，不做并发，也不自动重试。这样既能把额度用满，又不会因为
一次 429 把计划打乱。

完成 ADP 注册后可以切到 `full` 配置，额外加入“三行摘要”和“表格视觉读取”，
变成 7 个场景 × 2 个模型 = 14 次调用。

5 个场景分别是：

1. **多步算力预算**：检查模型能否把节点数、GPU 数、HBM 容量和两级预留比例算对。
2. **区间合并代码**：要求只输出 Python 代码，然后在本地跑 5 组边界用例。
3. **结构化 JSON**：检查字段是否齐全、类型是否正确，适合评估 API 作为业务后端的能力。
4. **仪表盘视觉读取**：输入一张固定生成的仪表盘图片，要求读出显存、ROCm 主版本、
   节点名和工单号四个字段。
5. **长文档定位**：在约 3.2 万字符的噪声文档里埋一个唯一访问码，检查模型能否准确找回。

指标口径：

- **TTFT**：从发起请求到收到第一个非空 content / reasoning chunk。
- **总延迟**：从发起请求到流结束。
- **解码吞吐**：输出 token 数 ÷ 首 token 到流结束的时间。
- **自动通过率**：每个场景使用固定规则判分，代码场景会真的执行单元测试。
- **Token 来源**：优先使用服务端返回的 usage；缺失时按中英文混合规则估算，并在
  原始记录里标记 `token_source`。

## 三、结果

### 3.1 总览

| 模型 | 调用 | 成功 | 自动通过率 | TTFT 中位数 | TTFT P90 | 总延迟中位数 | 解码 tok/s |
|---|---:|---:|---:|---:|---:|---:|---:|
| DeepSeek-V4-Flash-Vision-Exp | 5 | 5 | 100% | 2030 ms | 3123 ms | 3524 ms | 66.6 |
| GLM-5.3-Flash | 5 | 5 | 80% | 2496 ms | 3667 ms | 8863 ms | 28.9 |

![TTFT 与自动通过率](assets/benchmark.png)

### 3.2 逐场景结果

| 模型 | 场景 | 状态 | 自动评分 | TTFT | 总延迟 | tok/s | 说明 |
|---|---|---|---|---:|---:|---:|---|
| GLM-5.3-Flash | 多步算力预算 | OK | PASS | 4155 ms | 19488 ms | 25.2 | found 2467.6 GB |
| GLM-5.3-Flash | 区间合并代码 | OK | FAIL | 1802 ms | 28725 ms | 28.5 | ImportError: cannot import name 'merge_intervals' from 'solution' (C:\Users\qm081\AppData\Local\Temp\tmprrtxgodt\solution.py) |
| GLM-5.3-Flash | 结构化 JSON | OK | PASS | 1549 ms | 8863 ms | 29.1 | schema and values valid |
| GLM-5.3-Flash | 仪表盘视觉读取 | OK | PASS | 2496 ms | 8649 ms | 28.9 | all four fields read correctly |
| GLM-5.3-Flash | 长文档定位 | OK | PASS | 2934 ms | 5083 ms | 35.8 | needle recovered |
| DeepSeek-V4-Flash-Vision-Exp | 多步算力预算 | OK | PASS | 2030 ms | 5180 ms | 50.8 | found 2467.6 GB |
| DeepSeek-V4-Flash-Vision-Exp | 区间合并代码 | OK | PASS | 1698 ms | 3751 ms | 50.7 | 5/5 edge cases passed |
| DeepSeek-V4-Flash-Vision-Exp | 结构化 JSON | OK | PASS | 1899 ms | 2860 ms | 66.6 | schema and values valid |
| DeepSeek-V4-Flash-Vision-Exp | 仪表盘视觉读取 | OK | PASS | 2523 ms | 2748 ms | 177.9 | all four fields read correctly |
| DeepSeek-V4-Flash-Vision-Exp | 长文档定位 | OK | PASS | 3523 ms | 3524 ms | 7790.2 | needle recovered |

### 3.3 关键观察

- 自动评分通过率：DeepSeek-V4-Flash-Vision-Exp 100%（5/5）；GLM-5.3-Flash 80%（4/5）。
- 首 token 延迟中位数最低的是 **DeepSeek-V4-Flash-Vision-Exp**，2030 ms；该数字包含公网网关、排队和网络时间，不是纯 GPU kernel 时间。
- 解码吞吐中位数最高的是 **DeepSeek-V4-Flash-Vision-Exp**，66.6 tok/s。
- 本次运行没有出现 HTTP / 连接层错误。
- 两个模型的自动通过率只反映这 5 个固定场景，不能外推成通用能力排名；它更适合用来发现接口差异、模态差异和明显的失败模式。

## 四、怎么读这组数字

第一，**TTFT 不是 GPU 的纯推理速度**。请求要先经过魔搭公网网关，再进入创空间，
最后才到 vLLM 或 SGLang。网络抖动、网关排队和模型预热都会进入 TTFT。要比较显卡
本身，应该在同一个创空间内用固定输入、固定输出长度做 A/B，而不是拿公网 API 的
绝对值当硬件跑分。

第二，**自动通过率高不代表模型“更聪明”**。这 5 个场景是为可复现性设计的，答案
空间很窄。它们能暴露的是：指令跟随是否稳定、JSON 是否容易跑偏、视觉字段是否读错、
长上下文是否丢针。真正的业务效果仍然要用你的数据做评测。

第三，**流式输出是长回答的必需品**。GLM 文档明确提到，公网入口对非流式请求大约
120 秒会断开；长生成如果不用流式，很容易在网关层失败。本文所有调用都用
`stream=True`，既方便测 TTFT，也避免长回答被截断。

第四，**Token 用量要区分来源**。如果服务端返回了 usage，报告会标 `usage`；否则
就是客户端估算。估算值适合看趋势，不适合拿来做精确账单。

## 五、两个容易踩的工程细节

### 5.1 DeepSeek 需要两个 Header

GLM 端点按标准 OpenAI 方式传 `Authorization: Bearer <token>` 即可。DeepSeek 端点
还需要把同一个 Token 复制到 `X-ModelScope-Access-Token`，让应用层把用量归因到
同一个魔搭账号。客户端只让用户输入一次 Token，第二个 Header 由代码自动补齐：

```python
client = OpenAI(
    base_url="https://studio-amd-dev-model-api-2.api-inference.modelscope.net/v1",
    api_key=token,
    default_headers={"X-ModelScope-Access-Token": token},
    timeout=600,
    max_retries=0,
)
```

`max_retries=0` 是故意的。免费额度只有 10 次，客户端偷偷重试会让实际调用次数和
实验计划对不上。失败就记录失败，下一轮再决定要不要重试。

### 5.2 429 不一定是“你调太快”

创空间文档把繁忙、后端超时、上游 5xx 等情况统一成 429，并在部分场景返回
`Retry-After`。这意味着看到 429 时，不一定是自己的并发太高，也可能是共享服务正在
排队。批量任务要做指数退避，但在只有 10 次免费额度时，更稳妥的做法是**不做自动
重试**，先把失败样本保留下来。

## 六、端侧落地：把 AMD 端点接进 Rokid 听障眼镜

上面的数字说明 AMD 端点扛得住「看图 → 一句话」的负载。真正有说服力的，是让一副**运行在
Rokid AIUI（JSAR 运行时，`.ink` 页面）上的听障眼镜**直接消费这个端点。我们把这条链路接到了开源智能体
`aiui-voiceprint`（听障助手）的「拍摄解说」页，改动只落在一个文件 `utils/vision.js`。

端侧 AIUI 只有纯文本 `session.prompt()`、没有多模态，也没有 `wx.uploadFile`，所以「看图」一直走
`wx.request` POST 一个 OpenAI 兼容网关（原默认智谱 GLM-4V）。因为魔搭 AMD 端点用的是**同一套协议**，
切过去只是把 baseUrl / model 换成 AMD 创空间，并复用 §5.1 的双 Header 结论：

```js
// utils/vision.js —— 端侧与本文 Python 端等价的双 Header
function buildAuthHeaders(cfg) {
  const headers = { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + cfg.apiKey };
  const hostIsModelscope = typeof cfg.baseUrl === 'string' && cfg.baseUrl.indexOf('modelscope.net') >= 0;
  if ((cfg.identityHeader || hostIsModelscope) && cfg.apiKey) {
    headers['X-ModelScope-Access-Token'] = cfg.apiKey;
  }
  return headers;
}
```

三套预设（智谱默认 / `modelscope-glm` / `modelscope-deepseek`）让用户填一次 SDK Token 即可切换。
和 OpenAI Python SDK 传 `base_url`（以 `/v1` 结尾、由 SDK 拼 `/chat/completions`）不同，裸 `wx.request`
要填**完整** URL（含 `/v1/chat/completions`），预设里已给全。Token 只存本地 `vision_config`，
产物 `aiui-voiceprint.aix` 约 94 KB、远小于 2 MiB 上限，源码里没有任何密钥。

对「听障眼镜解说」这种输出很短的场景，最相关的是 §三 里 **DeepSeek 视觉端点**：TTFT 中位 2030 ms
（含公网网关 / 排队 / 预热，非纯 GPU kernel 时间），解码 66.6 tok/s 绰绰有余；GLM 更适合需要长上下文的对话侧。

**诚实边界**：本端侧集成为**代码完成、真机 live 待验**——本机无 Token、离线，且免费额度仅约 10 次。
端点是否接受眼镜构造的 `image_url`(dataURL) 结构、境内端到端延迟，需接上眼镜再跑一次确认；
§三 的数字是网关侧、不等于真机端到端。相机帧属 PIPL 敏感个人信息，须单独同意、可删、加密，
声纹 / 语音仍留端侧不上云。另：该眼镜 `aiui-voiceprint` 与另一 Rokid 项目 `visionlink-android`（导盲）
是两个项目，仅共享平台，数字与代码不可互相外推。

## 七、复现

```powershell
# 只验证流程，不访问网络
python -m amd_lab run --mock
python -m amd_lab render --latest --allow-mock

# 真实运行：5 个场景 x 2 个模型 = 10 次调用
$env:MODELSCOPE_SDK_TOKEN = "ms-..."
python -m amd_lab run --profile free --yes
python -m amd_lab render --latest
```

Notebook 版本在 `notebooks/amd_model_api_benchmark.ipynb`。它默认走 mock，只有同时
设置 Token 和 `AMD_LAB_CONFIRM_LIVE=1` 才会发真实请求，避免误触额度。

## 八、边界与结论

这次实践验证的是一条**可复现的调用与评测链路**，不是一张永久有效的显卡排行榜。
模型版本、创空间负载、网关策略和免费额度都可能变化；文章里的数字只对应
`run-live-20261029-205044` 这一次运行。

如果你也在准备 AMD × 魔搭激励计划 2.0 的内容，建议把重点放在“我解决了什么问题、
怎么验证、失败时怎么处理”，而不是只贴一段调用成功的截图。前者能复用，后者只能
证明那一刻网络是通的。

---

*本文由 `amd-modelscope-lab` 生成，代码、原始 JSONL、评分规则和图表都在仓库里。*
