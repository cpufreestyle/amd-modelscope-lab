# AMD × 魔搭 2.0 任务清单

> 更新时间：2026-10-29
> 说明：这是按你发来的微信文章整理的执行清单。账号注册、实名/协议确认和公开发布
> 必须由你本人完成；仓库里已经把内容、代码和发布材料准备好。

## 一、文章里的六步，现在到哪一步

| # | 文章步骤 | 当前状态 | 还缺什么 |
|---|---|---|---|
| 1 | 在魔搭体验 AMD GPU Model API | **已完成** | `doctor` 两个端点 HTTP 200 |
| 2 | 用完 10 次初始免费调用 | **已完成** | 10/10 成功，`outputs/run-live-20261029-205044` |
| 3 | 进入 Model API 页面完成 ADP 注册 | **未完成** | 见下方「当前唯一阻塞点」 |
| 4 | 解锁按量调用 + 100 小时 Notebook | **部分完成** | Notebook 100 小时已到账；API 调用资格还没解放 |
| 5 | 在魔搭发布 AMD GPU / Model API 内容 | 文章、Notebook、封面已准备 | 你本人登录并发布 |
| 6 | 获得 Radeon Cloud 时长或积分 | 未发生 | 审核通过后由平台发放 |

### 活动规则页（已读取）

`https://modelscope.cn/events/247/开发者激励计划玩法说明`
是唯一的规则页，属于 **1.0 口径**（报名截止 2026-09-30，页面显示已结束）。
2.0 的积分规则只在微信原文里，没有独立活动页。

两代规则对**发布位置的要求一致**，所以 1.0 页面的审核维度对 2.0 有参考价值。
灵感流 Notebook 路径的四个审核维度：

1. **自动化运行测试：全部 Cell 执行通过，无报错**
2. 代码注释完整性：关键步骤有中文/英文注释
3. 环境配置说明：requirements.txt 或安装指令完整
4. 技术相关性：与 AMD GPU / ROCm 相关

发布时必须携带标签 `AMD GPU激励计划`（三篇都已带）。

> 第 1 项原来三篇都不满足：ModelScope 会把上传文件平铺到仓库根目录，
> 导致 notebook 里的 `src/` 探测、证据文件路径和模板路径全部失效。
> 已在本地修好并跑通，证据 `evidence/notebook-execution-20261029-222500.json`，
> 但**已发布的 gallery 无法替换文件**（`DELETE /api/v1/gallery` 返回 400），
> 所以执行版需要用创建表单重新上传才能生效。

## 当前唯一阻塞点：API 调用资格要单独绑 ADP

10 次免费额度确实用完了，网关返回：

```json
{"error":{"code":"adp_enrollment_required",
 "details":{"trial_used":10,"trial_limit":10}}}
```

**坑在这里**：「我的 Notebook」页面已经显示「方式三 AMD GPU环境 剩余额度
100小时00分钟」，看着像 ADP 注册好了，但 **API 网关那边不认这个状态**。
Notebook 额度和 API 调用资格是两个独立系统。

需要你本人做的只有一步：打开下面这个链接，点「前往认证」，在 AMD 官方页面
完成 OAuth 授权（用你已有的 ADP 账号）。

```text
https://amd-dev-llm-gateway.ms.show/v1/integrations/adp/connect?ticket=<每次重新获取>
```

上面的 ticket 是一次性的。重新获取的方式：对任一 AMD 端点发一次请求，从 403
响应体的 `details.enrollment_url` 里取最新的。或者直接打开
`https://www.modelscope.cn/studios/AMD_Dev/LLM-Gateway`，页面会引导到认证。

绑完之后我可以立刻接着跑：`full` 配置是 7 场景 x 2 模型 = 14 次调用，
把 GLM code 那格也补上真实结果，文章数字会更完整。

## 二、先确认真实活动状态

你发来的文章是 **2.0** 玩法；`modelscope.cn/events/247` 是 **1.0** 玩法页。
两代规则不同，奖励口径不能混用。以下 2.0 规则已从微信原文逐条核对：

### 2.0 内容激励（本轮目标）

| 项 | 规则 |
|---|---|
| 发布位置 | 魔搭社区，原创实践 blog 或 notebook |
| 主题 | AMD GPU 或 AMD Model_API 使用相关 |
| 单篇奖励 | AMD AI 开发者计划平台 **125 积分** |
| 每魔搭 ID 上限 | **3 篇**，累计最高 **375 积分** |
| 积分用途 | 1:1 兑换 Radeon Cloud GPU 使用时长 |
| 审核 | 通过后邮件通知 |
| 额外机会 | 优质内容可获魔搭或 AMD 官方专栏推荐 |

### 2.0 前置与额度

- 每用户 **10 次初始免费调用**，额度自动到账，无需单独申请；
- 在 AMD GPU Model API 页面完成 **ADP 注册**后：取消固定 API 调用次数限制，
  后续按所选模型消耗魔粒值（单次约 1 魔粒，模型越大消耗越高），
  同时发放魔搭站内 **100 小时 AMD GPU Notebook** 使用时长；
- 每天登录魔搭可获得 **200 魔粒值**，实际可调用次数取决于余额；
- 老用户不能重复注册、不重复获得 100 小时，用已有 ADP 身份完成校验并关联即可。

### 硬性注意事项（原文三条）

1. **同一内容不能同时领取 GPU 时长和积分**；
2. **同一内容不能在新旧活动中重复申领**；
3. 审核中发现重复申领的，**取消该内容奖励资格**。

> 因此：本项目的内容只在 2.0 口径下投稿一次，不要同步投到 1.0 的
> `events/247`，也不要在研习社/灵感流重复发同一份内容。

文章末尾的评论区抽奖截止时间是 **2026-10-07 23:59**，今天已经过了，抽奖入口
不应再作为任务目标。

发布前请在魔搭活动页或 AMD 开发者计划页面确认：

- 2.0 内容激励是否仍在收稿；
- 当前是否要求特定专题/标签；
- 你的账号是否已经完成 ADP 注册；
- 同一篇内容是否只能选择“GPU 时长”或“积分”之一。

文章末尾的评论区抽奖截止时间是 **2026-10-07 23:59**，今天已经过了，抽奖入口
不应再作为任务目标。

## 三、你只需要做这三件“账号动作”

### 1. 设置 Token 并跑真实实验

在项目根目录打开 PowerShell：

```powershell
.\scripts\run-first-run.ps1
```

脚本会用隐藏输入读取 Token，只放在当前进程的环境变量里；随后执行：

```text
doctor  -> 检查两个端点
run     -> 5 场景 x 2 模型 = 10 次调用
render  -> 生成报告和文章
```

跑完后检查：

- `outputs/run-*/report.md`
- `outputs/run-*/calls.jsonl`
- `outputs/run-*/benchmark.png`
- `article/amd-model-api-practice.md`

如果 10 次调用中有失败，保留失败记录即可；不要为了“好看”重跑覆盖原始证据。

真实运行并确认文章无误后，可生成投稿压缩包：

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\make-submission-bundle.ps1
```

脚本会自动排除 `outputs/`、`.git` 和缓存；如果 live 文章和图表存在，会一并打包。

### 2. 完成 AMD 开发者计划（ADP）注册

入口：先从 `https://modelscope.cn/studios/AMD_Dev/Model-API` 或
`https://modelscope.cn/studios/AMD_Dev/Model-API-2` 进入，按页面提示跳转
AMD AI 开发者计划，使用魔搭账号授权登录并完善资料。

注册完成后回到：

- 我的 Notebook：`https://modelscope.cn/my/mynotebook`
- 查看是否出现 AMD GPU 运行环境与剩余额度。

不要重复注册已有 ADP 账号；老用户按页面提示做身份校验和账号关联。

### 3. 发布内容

推荐两条都发，但注意“同一内容不能同时领取 GPU 时长和积分”的规则。若只选一条，
优先发 **开发者实践文章**，因为 2.0 的积分奖励是每篇 125 分、最多 3 篇。

#### 路径 A：开发者实践文章

1. 打开 `https://modelscope.cn/learn/create`；也可以从
   `https://modelscope.cn/spotlight` 点「创建内容」进入
2. 选择文章类型并填写标题、正文和封面
3. 粘贴 `article/amd-model-api-practice.md`
4. 上传 `article/assets/benchmark.png`
5. 标签至少包含：`AMD GPU激励计划`、`AMD Model API`、`ROCm`、`GLM-5.3-Flash`
6. 发布后等待审核，审核通过后按平台通知领取积分

#### 路径 B：灵感流 Notebook

1. 打开 `https://modelscope.cn/gallery/create`
2. 上传整个项目文件夹，或至少上传（表单支持文件/文件夹拖拽）：
   - `notebooks/amd_model_api_benchmark.ipynb`
   - `src/`
   - `requirements.txt`
   - `article/template.md`
   - `assets/cover.png`
3. 名称、简介、标签见 `submission/gallery-metadata.md`；名称上限 128 字符
4. 公开范围选择「公开」
5. 封面使用 `assets/cover.png`（16:9，PNG/JPG，小于 10MB）
6. 发布后等待审核（1.0 页面写的是约 5 个工作日，2.0 以实际为准）

Gallery 表单还允许填写标签、相关模型、相关数据集和相关竞赛/活动；单个标签不超过
20 个字符。发布时优先关联当前仍有效的 AMD 2.0 活动，不要误绑已结束的 1.0。

## 四、发布前检查

- [ ] 已经完成一次 **live** 运行，`manifest.json` 里 `"mode": "live"`
- [ ] 文章里的数字来自这次运行，不是 mock
- [ ] 没有把 Token、Cookie、Authorization 写进任何文件
- [ ] `article/amd-model-api-practice.md` 中没有 `{{...}}` 占位符
- [ ] Notebook 从项目根目录打开，所有代码 Cell 可以执行
- [ ] 图片、代码和结论能互相对上
- [ ] `evidence/` 里的端点环境截图和文章里的硬件描述一致
- [ ] 同一篇内容没有在 1.0 和 2.0 重复申领

## 五、我能继续替你做的部分

你完成登录/Token 后，我可以继续：

1. 跑真实 10 次调用并生成带真实数字的文章；
2. 根据失败样本调整场景或重写分析；
3. 用浏览器自动化打开发布页，填好表单，最后一步由你确认发布；
4. 检查发布后的页面是否有渲染问题。

账号注册、实名认证、协议勾选和最终公开发布不会由我代替你点击。
