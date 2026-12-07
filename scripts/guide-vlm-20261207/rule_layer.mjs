// 导盲引导语 · 规则层（scene 判定 / 危险分级 / 引导语模板）
// 设计依据见 HANDOFF 2026-12-07：scene 不该交给模型判，改用规则从结构化 objects 推断。
// 纯函数、无外部依赖，便于在任意条数的 results 上复用与压测。

// 通行结构要素：出现即强烈提示「这是可通行的真实场景」
const TRANSIT = [
  "台阶", "楼梯", "扶梯", "斑马线", "人行横道", "人行道", "盲道", "护栏",
  "路障", "施工围栏", "围栏", "交通信号灯", "闸机", "站台", "天桥",
  "地下通道", "坡道", "入口", "过街", "路口",
];
// 器材 / 特写 / 样品词：单独大量出现 = 不是可行走的环境，而是物件特写
const CLOSEUP = [
  "控制箱", "电气箱", "电缆", "线束", "线缆", "托盘", "包裹", "金属设备",
  "金属板", "金属条", "工具", "台虎钳", "样品", "机箱", "接线", "螺栓",
  "齿轮", "电路板", "零件", "配件",
];
// 场景上下文词：证明画面是一个真实环境（有路人/车/路/建筑），而非孤立物件
const CONTEXT = [
  "行人", "人", "建筑物", "楼房", "树", "汽车", "车", "公交", "路面",
  "道路", "马路", "街道", "灯柱", "电线杆", "路标", "路牌", "指示牌",
  "砖墙", "商店", "自行车", "摩托", "广场", "绿地", "天空", "落叶", "盆栽",
];

const has = (objs, list) => objs.some((o) => list.some((k) => (o || "").includes(k)));
const countWith = (objs, list) =>
  objs.filter((o) => list.some((k) => (o || "").includes(k))).length;

/**
 * 由结构化输出推断「是否为有效通行场景」，不直接信任模型的 scene 字段。
 * @param {{scene?:string, objects?:string[]}} parsed
 * @returns {{scene:'street'|'not_street', reason:string, override:boolean}}
 */
export function classifyScene(parsed) {
  const objs = Array.isArray(parsed?.objects) ? parsed.objects : [];
  const modelScene = parsed?.scene === "not_street" ? "not_street" : "street";
  const closeup = countWith(objs, CLOSEUP);
  const ctx = countWith(objs, CONTEXT);
  const transit = has(objs, TRANSIT);

  // 规则 1：孤立器材/特写/样品，且没有任何环境上下文 —— 判为「非可行走场景」。
  //   （解决 naive 规则在 tactile_paving_1「盲道砖样品特写」上的误判）
  if (closeup >= 2 && ctx === 0) {
    return { scene: "not_street", reason: "特写器材/样品，无场景上下文", override: modelScene !== "not_street" };
  }
  // 规则 2：出现明确通行结构 —— 直接判为街景（可覆盖模型的保守误拒）。
  //   （解决 escalator_1 / stairs_1 被判 not_street 的两类漏判）
  if (transit) {
    return { scene: "street", reason: "含通行结构要素", override: modelScene !== "street" };
  }
  // 规则 3：其余情况沿用模型 scene（此时物体里没有可靠的正反信号）。
  return { scene: modelScene, reason: "回退模型 scene", override: false };
}

// 危险措辞分级：高（需停止/绕行）、中（需谨慎）、低/无。
const L2 = /坑洞|机械|挖掘|正在通过|阻挡|占据|占用|施工|车辆通过|塌陷|危险/;
const L1 = /台阶|高度变化|绕行|避让|障碍|湿滑|光滑|拥挤|低矮|突出/;

/**
 * 危险分级。not_street 一律视为 0（不在可通行环境里，谈危险无意义）。
 * @returns {{level:0|1|2, label:string}}
 */
export function hazardLevel(parsed, scene) {
  const s = scene ?? classifyScene(parsed).scene;
  if (s === "not_street") return { level: 0, label: "非通行场景" };
  const h = (parsed?.hazard || "").trim();
  if (!h || h.toLowerCase() === "none") return { level: 0, label: "安全" };
  if (L2.test(h)) return { level: 2, label: "需停止/绕行" };
  if (L1.test(h)) return { level: 1, label: "需谨慎" };
  return { level: 1, label: "需谨慎" };
}

/**
 * 生成给视障用户的一句话引导（确定性模板，不依赖模型自由文本）。
 */
export function guidance(parsed, scene) {
  const s = scene ?? classifyScene(parsed).scene;
  const { level } = hazardLevel(parsed, s);
  if (s === "not_street") return "画面不是可通行的真实场景（疑似器材或特写），不作为导航依据。";
  const action = (parsed?.action || "").trim();
  const act = action && action.toLowerCase() !== "none" ? action : "";
  if (level === 2) return `注意！${act || "前方有障碍，请停止前进并寻找绕行路线"}。`;
  if (level === 1) return `请注意：${act || "前方路面有变化，减速慢行"}。`;
  return "前方通行正常，可继续。";
}

/**
 * 一站式评估一条结构化输出。
 */
export function evaluateParsed(parsed) {
  const sceneInfo = classifyScene(parsed);
  const hazard = hazardLevel(parsed, sceneInfo.scene);
  return {
    rule_scene: sceneInfo.scene,
    scene_reason: sceneInfo.reason,
    scene_overrode_model: sceneInfo.override,
    model_scene: parsed?.scene ?? null,
    hazard_level: hazard.level,
    hazard_label: hazard.label,
    guidance: guidance(parsed, sceneInfo.scene),
  };
}
