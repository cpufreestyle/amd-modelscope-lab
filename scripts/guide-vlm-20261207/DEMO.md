# 导盲 VLM demo：整条流程走一遍

这是一个**学习用最小 demo**，把「图片 → 模型结构化输出 → 规则层判定 → 引导语 → 评分」整条链路
跑通并分阶段打印。目标是看懂流程，不是刷指标。

## 数据流

```
候选图(.jpg, 640px)
      │  ①curl → ModelScope API-Inference: Qwen3.5-35B-A3B（冻结，不训练）
      ▼
parsed JSON {scene, objects[], hazard, action, confidence}
      │  ②rule_layer.mjs：classifyScene / hazardLevel / guidance（纯函数，零显存）
      ▼
{rule_scene, reason, override?, hazard_level, guidance 一句话}
      │  ③对照 labels（scene 真值）→ 统计 模型 vs 规则 命中
      ▼
demo_report 表 + stress_50 --score 汇总
```

关键设计（为什么要有规则层）：**模型自己的 `scene` 不可靠**（户外台阶常被误判 not_street），
但 `objects` 列表幻觉很低 → 用 objects 里的通行/特写要素用规则重判 scene，比直接信模型 scene 更稳。

## 复现（token 走环境变量，不落盘）

```powershell
$env:MS_TOKEN = "ms-xxxxxxxx..."      # 魔搭 SDK token
cd "D:\ai share\repo\amd-modelscope-lab\scripts\guide-vlm-20261207"

# ① 对 demo 的 3 张跑模型推理 → outputs/.../results_demo.json
pwsh -NoProfile -Command "& '.\run_stress_live.ps1' -Ids 'night_crosswalk_2','wet_sidewalk_1','notstreet_hydrant_2' -Out 'results_demo.json'"

# ②③ 分阶段讲解 + 对照 labels_demo.json
node demo_report.mjs results_demo.json labels_demo.json

# 想要更大压测：跑全部 64 张 → results_stress.json，再用任意条数评分器
pwsh -NoProfile -File .\run_stress_live.ps1
node stress_50.mjs --score ../../outputs/guide-vlm-20261207/results_stress.json <labels.json>
```

## 本次 demo 真实输出（节选）

| id | 模型 scene | objects(节选) | 规则 scene | 规则依据 | 引导语 |
|---|---|---|---|---|---|
| night_crosswalk_2 | street | 汽车、摩托车、路灯… | street | 含通行结构要素 | 请注意：减速慢行，注意避让右侧摩托车及行人。 |
| wet_sidewalk_1 | street | 湿滑地面、积水、倒影 | street | 回退模型 scene | 请注意：小心行走。 |
| notstreet_hydrant_2 | not_street | 消防栓、灌木、螺栓 | not_street | 回退模型 scene | 画面不是可通行的真实场景（疑似器材或特写），不作为导航依据。 |

延迟：3.7s / 4.3s / 10.0s —— 印证「单张秒级，只能停下来问一句，做不了连续实时」。

三条都 `模型✓ 规则✓`。想看规则**覆盖**模型的典型案例，跑现有 12 张：
`node eval_rule.mjs`（其中 `escalator_1`、`stairs_1` 被规则从 not_street 纠正回 street，模型 ✗ 规则 ✓）。

## 三条真值来源，可信度不同（务必分清）

| 来源 | 数量 | 性质 |
|---|---|---|
| `report_v3.md` 人工判定 | 12（原有） | 人工真值，但单人、无二核 |
| `omni` 视觉预标 | 52（新候选） | 模型意见，**需人工抽校后才算真值** |
| 被测 `Qwen3.5-35B` 自己的 scene | — | **不能当真值**（考生即阅卷人） |

→ demo 的 `labels_demo.json` 用的是 omni 预标，所以那张 3/3 是**跨模型一致性**，不是权威准确率。
要出权威数字：人工核对 → 定稿 `labels.json` → 再 `--score`。

## 各脚本职责

- `fetch_candidates.ps1` 从 Wikimedia Commons 检索候选、出 `candidates.json` + `labels.skeleton.json`
- `run_stress_live.ps1` curl 批量推理（`-Ids`/`-Out` 跑子集，供 demo）
- `rule_layer.mjs` 规则层（三段式：特写守卫 → 通行结构 → 回退模型）
- `demo_report.mjs` 分阶段讲解器
- `eval_rule.mjs` 在 12 张上对照人工真值（规则 12/12）
- `stress_50.mjs` 任意条数离线评分 / 实时推理
