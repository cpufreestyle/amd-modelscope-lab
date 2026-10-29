# 免费额度用完后返回 403 adp_enrollment_required：一次完整的排查实录

> 这篇是踩坑记录，不是成功案例。记录的是「魔搭 AMD GPU Model API 的 10 次免费
> 额度用完之后，403 到底卡在哪、为什么看起来已经注册成功了却还是不通」。
> 所有结论都有对应的响应体、状态码和页面截图，时间 2026-10-29。
> 配套的实测数据文章见同一账号下的
> 《AMD Instinct 双模型 API 实测》。

## 一、问题现象

两个 OpenAI 兼容端点一开始是通的：`/v1/models` 返回 HTTP 200，各能看到 1 个模型。
按 5 个场景 x 2 个模型的矩阵跑完 10 次调用之后，再发请求，返回的是：

```json
{"error":{"message":"The current account status does not allow model access.",
 "type":"model_api_error","code":"adp_enrollment_required",
 "details":{"trial_used":10,"trial_limit":10,
 "enrollment_url":"https://amd-dev-llm-gateway.ms.show/v1/integrations/adp/connect?ticket=..."}}}
```

注意 `details` 里的两个字段：`trial_used: 10`、`trial_limit: 10`。这一步其实已经把
答案写在脸上了 —— 不是限流，不是网络，不是 SDK 版本，就是**试用额度用尽，账号还没
完成登记**。

## 二、第一个误区：把 403 当成 token 失效

403 很容易让人先去查鉴权。但 token 失效长的是另一个样子：一般伴随 401，或者
`/v1/models` 直接拒。这里的判定方法很简单，先问自己三个问题：

1. `/v1/models` 还通不通？通，说明 token 本身还有效。
2. 换个端点还报不报？两个 AMD 端点都报同一个 code，说明不是单点故障。
3. 重试一次会不会好？不会，`trial_used` 还是 10。

三条都指向同一结论：**重试没有任何意义**。后面所有的重试都是纯浪费，而且如果顺手
在 Gradio 界面上点了发送，还会再吃掉一次真实额度（见第五节）。

## 三、第二个误区：「我的 Notebook」显示 100 小时，等于注册好了

这是整件事里最费时间的一处。魔搭「我的 Notebook」页面当时显示的是：

```text
方式三 AMD GPU环境 剩余额度 100小时00分钟
镜像 ubuntu22.04-rocm7.2.3

```

100 小时整，看起来 ADP 已经绑定、额度已经到账。但 API 网关那边仍然返回
`adp_enrollment_required`，`ticket` 每次都会刷新（说明是新请求，不是缓存）。

顺着最新的 `enrollment_url` 点「前往认证」，真正落到的 AMD 官方页面是：

```text
https://developer.amd.com.cn/api/api/Oauth/Authorize?scope=amdid&...
```

而 `https://developer.amd.com.cn/` 首页明确写着「未登录 / 登录后可领取 AMD 开发者
积分」。所以根因是：

**魔搭账号和 AMD AI 开发者计划是两个独立账号体系。**

Notebook 那 100 小时是 ModelScope 侧自动发放的，不需要输 AMD 密码；但 API 调用
资格的 OAuth 授权必须登录 AMD 开发者计划。两件事在时间上同时发生，非常容易误判成
同一件事。

## 四、判定 403 归属的决策树

拿到 `adp_enrollment_required` 之后，按这个顺序走：

1. 先看 `details.trial_used` 和 `trial_limit`
   - 相等 -> 额度确实用完了，去绑 ADP，别重试。
   - 不相等 -> 说明是资格问题而非用量问题，同样去绑 ADP。
2. 看 `details.enrollment_url` 是否随请求刷新
   - 刷新 -> 是新请求，服务端确实在等你授权。
   - 不刷新 -> 先怀疑缓存或前端没重新发。
3. 打开 `enrollment_url`，看最终跳到哪
   - AMD OAuth 授权页 -> 缺的就是 AMD 侧登录，走完授权即可。
   - 直接回到魔搭且显示成功 -> 去查 ModelScope 侧是否真的认了这个状态。
4. 授权完成后回调地址是
   `https://amd-dev-llm-gateway.ms.show/v1/integrations/adp/oauth/callback`，
   没看到这个回调就没有完成。

ticket 是一次性的，每次都会变。要拿最新值，就对任一 AMD 端点发一次请求，从 403
响应体的 `details.enrollment_url` 里取，不要抄文章里的旧链接。

## 五、排查本身是有成本的：探测也消耗额度

这一点值得单独说。为了定位问题，我在 Gradio 界面后端做了两次探测，两次的结果
完全不同：

**空输入探测**（`text=""`，走 `queue/join` 然后 `queue/data`）：

- 不需要登录就能到达 handler；
- 流式事件齐全：`estimation`、`process_starts`、`process_generating`、`process_completed`；
- 助手回复「无法发送：请输入问题或上传图片、视频」；
- **没有消耗任何额度**，因为根本没进到模型推理。

**真实输入探测**（`text="ping"`）：

- 同样 200，事件序列一样完整，说明链路是通的；
- 助手回复「魔搭没有提供稳定的 Router ID，暂时无法确认试用身份。」；
- **消耗了 1 次免费额度**。

所以排查思路应该是：先用空输入把「链路是否可达」和「是否要登录」这两件事分开验证，
确认无误之后，再决定要不要花一次真实调用。空输入能回答的问题，绝不要用真实输入
去问。

## 六、403 解除之前，还有第二道墙：Router ID 门禁

即使额度问题解决了，界面上还会撞到另一道门。Gradio 后端的 `config` 接口返回：

```json
{"username":null,"space_id":"AMD_Dev/Model-API-2","app_id":16508502849836900000,
 "protocol":"sse_v3","root":"https://amd-dev-model-api-2.ms.show"}
```

`named_endpoints` 有 9 个，包括 `/chat`、`/chat_1`、`/clear_conversation`、
`/lambda`、`/start_or_retry`、`/refresh_status` 等，说明应用本身是正常运行的。

但只要发真实输入，两个模型返回的是同一句：

```text
魔搭没有提供稳定的 Router ID，暂时无法确认试用身份。
```

实测 TTFT：GLM 侧 679.6 ms，DeepSeek 侧 326.9 ms。响应这么快且文案完全一致，
说明这不是模型在生成，是 handler 里的一个前置判断直接短路了。两个模型都这样，
就更不可能是模型或 prompt 的问题。

Router ID 从哪来？当时把能想到的三个口子都试了，全是 404：

| 尝试的接口 | 结果 |
|---|---|
| `modelscope.cn/api/v1/dolphin/router` | 404 |
| `modelscope.cn/api/v1/models/AMD_Dev/Model-API-2` | 404，`record not found` |
| `modelscope.cn/api/v1/studios/AMD_Dev/Model-API-2` | 404 |

结论：**本地没有任何接口能拿到 Router ID**。`config.username` 为 `null` 也印证了
会话侧没有可用的试用身份。这道门只能等平台侧修，或者等账号资格被正确识别之后
自然消失。

另外，GLM 那个创空间的静态资源当时是 HTTP 502，`status_api` 显示 Running 但
iframe 里的 Gradio 应用始终渲染不出来。所以界面链路和 API 链路是两套独立的健康度，
不能用一个推断另一个。

## 七、429 和 403 必须分开处理

把两种错误混在一起是排查时最容易走的弯路。它们的处理方式完全相反：

| 状态码 | code | 文案 | 性质 | 正确做法 |
||---|---|---|---|---|
| 429 | `admission_unavailable` | 当前使用人数较多，请稍后再试 | 限流 | 退避后重试 |
| 403 | `adp_enrollment_required` | The current account status does not allow model access. | 账号资格 | 重试无效，去绑 ADP |

判断口诀：**看 code 不看状态码文案**。429 的话服务端在说「等等」，403 的话服务端
在说「你不配」，后者加多少重试都是同一个结果。

## 八、给后来者的最短路径

如果现在刚开始做这个任务，按这个顺序能省掉大部分时间：

1. 先跑 `doctor`，确认两个端点的 `/v1/models` 都是 200，再谈别的。
2. 额度规划在最前面：默认矩阵正好等于 10 次上限，不要一上来就铺场景。
3. 跑之前先确认账号资格，不要等 403 了再回头查 ADP。
4. 403 出现时，先读 `details.trial_used / trial_limit`，再去取最新 ticket 授权。
5. 授权完以回调地址 `.../adp/oauth/callback` 出现为准，以「Notebook 显示 100 小时」
   为准会误判。
6. 探测链路用空输入，不要在 Gradio 界面上随手发真实 prompt。

## 九、证据与复现

本文用到的原始材料（只存状态码、指纹和文案，不含任何 token 或 cookie）：

- 10 次 live 调用的完整记录：`outputs/run-live-20261029-205044/`，`manifest.json`
  里 `"mode": "live"`，10/10 成功；
- 403 响应体原文：见本仓库 `HANDOFF.md` 与 `submission/checklist.md`；
- Gradio 空输入 / 真实输入探测：`outputs/run-browser-20261029-180401/raw/gradio-noauth-gate-probe.json`；
- Router ID 门禁双模型实测：`outputs/run-browser-20261029-180401/raw/router-gate-both-models.json`；
- 登录态与余额核验：`outputs/login-verified-20261029-205018/evidence.json`，
  其中 token 只保存了 `sha256:a440bafa0ab7 len=39` 的指纹；
- 截图：Notebook 100 小时额度页、ADP 绑定入口页、AMD 未登录首页。

## 十、结论

这次排查真正的产出不是「怎么把 403 消掉」，而是三条可复用的判断：

1. **额度、资格、限流是三件不同的事**，响应体里的 `code` 和 `details` 已经区分好了，
   读它比试错便宜。
2. **平台侧自动发放的额度不等于账号资格**。Notebook 的 100 小时和 API 的调用资格
   分属两个账号体系，同时到账纯属巧合。
3. **诊断动作本身有成本**。空输入能验证链路，真实输入会扣额度；排查付费 API 时，
   先把「不问模型也能回答的问题」问完。

ADP 绑定这一步涉及 AMD 账号密码和短信验证码，只能由账号本人完成。绑完之后
`full` 配置（7 场景 x 2 模型 = 14 次调用）可以直接接着跑。
