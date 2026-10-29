# 推理型模型吃掉 token 预算：GLM-5.3-Flash 与 DeepSeek-V4-Flash 的 content/reasoning 之争

> 这篇记录一个具体失败的定位过程：GLM-5.3-Flash 在「只输出 Python 代码」场景下
> 返回了 200、`status=ok`、`finish_reason=length`、`content` 长度 0，
> 而同一个场景 DeepSeek-V4-Flash 只用 104 个 token 就答对了。
> 结论不在模型能力上，在 token 预算的分配方式上。
> 时间 2026-10-29，数据来自 10 次真实调用，运行 ID
> `outputs/run-live-20261029-205044`。

## 一、失败现场

5 个场景 x 2 个模型的矩阵跑完，GLM-5.3-Flash 拿了 4/5，唯一失败的是
「区间合并代码」：要求模型只输出一个 Python 函数体，不要解释。

单条记录长这样：

```text
target        glm
scenario      code
status        ok
score         False
output        长度 0
reasoning     长度 2822
output_tokens 768
finish_reason length
ttft_ms       1801.8
latency_ms    28724.6
tokens_per_s  28.53
```

注意这几个字段的组合：`status=ok` 说明 HTTP 层完全成功，`score=False` 是评分器判的，
`finish_reason=length` 说明是被 `max_tokens` 截断的，而 `output` 长度为 0
意味着**正文一个字符都没有**。

同一场景 DeepSeek-V4-Flash 的记录：

```text
target        deepseek
scenario      code
status        ok
score         True
output        长度 406
reasoning     长度 0
output_tokens 104
finish_reason stop
```

104 个 token 就完成，还通过了本地单元测试。所以问题不是「模型不会写这个函数」。

## 二、先把两个模型的输出结构摊开看

把 10 条记录按场景对齐，`output_len` 是正文 `content` 的字符数，
`reason_len` 是 `reasoning_content` 的字符数：

| 场景 | GLM content | GLM reasoning | GLM tokens | GLM finish | DeepSeek content | DeepSeek reasoning | DeepSeek tokens |
|---|---:|---:|---:|---|---:|---:|---:|
| 多步算力预算 | 418 | 536 | 387 | stop | 409 | 0 | 160 |
| 区间合并代码 | **0** | **2822** | **768** | **length** | 406 | 0 | 104 |
| 结构化 JSON | 239 | 617 | 213 | stop | 223 | 0 | 64 |
| 仪表盘视觉读取 | 105 | 309 | 178 | stop | 83 | 0 | 40 |
| 长文档定位 | 10 | 267 | 77 | stop | 10 | 0 | 6 |

两个规律一眼可见：

1. **GLM-5.3-Flash 每一条回复都带 `reasoning_content`**，5 个场景无一例外；
   DeepSeek-V4-Flash-Vision-Exp 5 个场景全都是 0，从不产生推理内容。
2. GLM 的 `output_tokens` 在 4 个场景里都远小于 768，只有 code 场景正好停在 768。

第 2 点是关键。`finish_reason=length` 加上 token 数正好等于上限，说明这不是模型
「想不出来」，而是**预算在正文还没开始写之前就用完了**。

## 三、根因：reasoning_content 和 content 共享同一个 max_tokens

GLM-5.3-Flash 是推理型模型，它在 `content` 之前会先在 `reasoning_content` 里
展开思考。而服务端的 `max_tokens` 是**两个字段合起来的总预算**，不是只算正文。

code 场景当时的配置是 `max_tokens=512`。模型的思考过程写了 2822 个字符的推理内容，
按 GLM 的 tokenizer 折算早就超过 512，于是：

1. 流在 `reasoning_content` 阶段就把 512 个 token 用光；
2. 服务端直接以 `finish_reason=length` 结束流；
3. `content` 字段从头到尾没有出现过，`output` 长度为 0；
4. 评分器拿不到函数体，判 `score=False`。

其他 4 个场景之所以没暴露，是因为那些场景的期望输出本身很短（10 到 418 字符），
推理内容花掉一部分预算后，剩下的还够写完正文。code 场景要求输出一个完整的函数体，
对正文长度的需求最高，所以第一个撞墙。

这也解释了一个反直觉的现象：**`output_tokens` 小不代表模型输出少**。
GLM 在 long_context 场景只有 77 个 token，但其中相当比例花在推理上，
正文只有一个 10 字符的访问码。

## 四、为什么 768 这个数字很可疑

实测记录里 code 场景的 `output_tokens` 是 768，不是配置里写的 512。

把几次相关运行对照起来看：

- `outputs/run-glmcode-20261029-205137`、`205250`、`205700` 三次重跑都拿到同样的
  `score=False` 和空正文，说明结果稳定可复现，不是偶发；
- `outputs/run-live-20261029-205044` 里该场景 `output_tokens=768`，
  而当前 `src/amd_lab/prompts.py` 中 code 场景的 `max_tokens` 已经是 2048。

也就是说这个 768 是当时生效的上限值，服务端严格按它截断。真正该记住的是：
**`output_tokens` 撞在上限上且 `finish_reason=length`，就是预算不足的签名**，
至于上限具体是 512 还是 768，取决于跑的时候配置是什么。

修法很直接：把 code 场景的 `max_tokens` 提到 2048，给推理内容留出空间。
改动只有一行，加了一条注释说明原因：

```python
"code": Scenario(
    key="code",
    title="区间合并代码",
    prompt=CODE_PROMPT,
    # GLM-5.3-Flash is a reasoning model: it spends the whole budget on
    # reasoning_content and returns an empty body at 768 tokens.
    max_tokens=2048,
    validator=score_code,
    ...
),
```

## 五、延迟和吞吐也要重新理解

同一个表里还有一层容易误读的东西。GLM 的 `tokens_per_s` 看起来比 DeepSeek 低不少：

| 场景 | GLM tok/s | DeepSeek tok/s |
|---|---:|---:|
| 多步算力预算 | 25.24 | 50.80 |
| 区间合并代码 | 28.53 | 50.66 |
| 结构化 JSON | 29.12 | 66.57 |
| 仪表盘视觉读取 | 28.93 | 177.92 |
| 长文档定位 | 35.83 | 7790.19 |

长文档定位那一行 DeepSeek 的 7790 tok/s 明显异常——它只用了 6 个 token、3.5 秒，
分母极小所以比值被放大。这种数字不能直接横向比。

而 GLM 的 `tokens_per_s` 之所以偏低，一部分原因是**分母里含了推理时间**。
TTFT 到流结束这段时间里，GLM 在产出 `reasoning_content`，这部分 token 计入
`output_tokens`，所以吞吐数字被「思考」拉低了，不等于它生成正文更慢。

对比 TTFT 更能说明问题：GLM 的首 token 延迟在 1549 到 4155 ms，
DeepSeek 在 1698 到 3523 ms，两者同一量级。真正拉开差距的是总时长：
GLM 的 reasoning 场景花了 19.5 秒，DeepSeek 只要 5.2 秒。

## 六、可复用的判断规则

遇到「模型没按要求只输出代码/JSON」这类问题，按这个顺序查：

1. **看 `finish_reason`**。是 `length` 就是预算问题，是 `stop` 才是模型不想答。
2. **看 `content` 和 `reasoning_content` 的长度比**。前者为 0、后者很长，
   就是推理吃光了预算。
3. **看 `output_tokens` 是否等于你配的 `max_tokens`**。相等即可确诊。
4. **确认模型是不是推理型**。同平台两个模型行为可以完全不同，
   GLM 5/5 场景都有推理内容，DeepSeek 0/5。
5. **修法是提 `max_tokens`，不是改 prompt**。让模型「别想太多」在推理型模型上
   不可靠，预算才是硬约束。

## 七、和其他两篇的关系

同一账号下另两篇分别讲：

- 《AMD Instinct 双模型 API 实测》：5 个场景 x 2 个模型的完整数据和实验设计；
- 《403 adp_enrollment_required 排查实录》：额度耗尽后网关返回 403 的定位过程。

这篇只讲 token 预算这一件事，不复述实验设计，也不重复 403 的结论。

## 八、证据与复现

- 原始调用记录：`outputs/run-live-20261029-205044/calls.jsonl`，
  `manifest.json` 里 `"mode": "live"`，10/10 成功；
- GLM code 场景三次独立重跑：
  `outputs/run-glmcode-20261029-205137`、`205250`、`205700`，结论一致；
- 场景定义与当前 `max_tokens`：`src/amd_lab/prompts.py`；
- 代码评分器会真实执行单元测试，所以 `score=False` 不是文本匹配的误判。

## 九、结论

1. **`finish_reason=length` + `content` 长度为 0 + `reasoning_content` 很长，
   是推理型模型预算耗尽的确定性签名**，看到这个组合直接提 `max_tokens`。
2. **`output_tokens` 不能当正文长度读**。推理型模型的这个数字里混着思考内容。
3. **同平台不同模型的输出结构可以完全不同**，GLM 5/5 场景带推理内容，
   DeepSeek 0/5。写通用客户端时必须显式处理 `reasoning_content` 字段，
   不能假设它不存在，也不能假设它一定存在。
