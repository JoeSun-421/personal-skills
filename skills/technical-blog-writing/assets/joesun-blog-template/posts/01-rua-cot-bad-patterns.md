---
slug: rua-cot-bad-patterns
title: "RUA 思维链中的 Bad Pattern 审计：从接触截停取巧到特权提示泄漏"
subtitle: "对 LIBERO 与 RoboDojo 全量轨迹的逐轮取证分析，以及零泄漏清洗数据集 rua_curated_v1 的构建方法"
date: "2026-12-14"
category: "Audit"
tags: ["RUA", "Chain-of-Thought", "LIBERO", "Safety"]
cover: "assets/img/cover-cot.svg"
featured: true
excerpt: "在仿真器里拿到高成功率，并不代表模型的推理过程真正可靠。本文拆解了多模态 Robot-Use Agent 在 CoT 中最致命的四类 Bad Pattern，并展示如何通过数据取证与反作弊过滤彻底清除它们。"
---

## 1. 为什么只看任务成功率会误判 RUA 能力

在评估多模态 **Robot-Use Agent（RUA）** 时，大多数基准只汇报一个终点指标：任务成功率（Success Rate）。但当我们把 `Qwen3.8-27B-PEAR` 与 `Qwen4-35B-A3B` 在 `LIBERO` 与 `RoboDojo` 上的数百条轨迹按轮次摊开、逐字核对 `<think>` 思考链与仿真物理状态时，一个被总成功率掩盖的事实浮出水面：**大量“成功轨迹”依赖的是仿真器的宽容边界，而非真正的三维空间理解。**

> [!IMPORTANT]
> 在对云盘全部 11 个数据集目录进行取证扫描时，我们发现旧版 `qwen4_correct_200_xhigh` 中有 **1,400 / 1,678（83.4%）** 轮 `<think>` 显式复述了特权提示词（例如 *"The prompt says Action delta: {...}"*）。直接混入 SFT 池后，LoRA 模型在零样本评测上直接坍塌至 **0/12**。

这类隐藏在成功轨迹内部的坏模式（Bad Pattern），如果未经审计就进入 SFT 或蒸馏管线，会把策略推向两条危险路径：要么依赖现实中不存在的特权提示，要么在真机上复现危险的物理碰撞动作。

## 2. 四类核心 Bad Pattern 与定量画像

通过对全量 `qwen3.8-27b-pear-libero400` 轨迹（`400` 局、`397` 局完成、`5,859` 轮交互）与 `Gemini 4 Neon` 纯视觉基线的交叉对照，我们将制约安全与效率的核心问题归纳为四类：

| Bad Pattern | 典型行为特征 | 观测比例 / 影响 | 真机迁移风险 |
|---|---|---|---|
| **接触截停下压（Z-Overshoot Hack）** | 主动下发 `z = -30..-40 cm` 过量下压，借 MuJoCo 接触阻挡自动截停 | `24.5%` 胜局存在 `≥ 10 cm` 下压超调 | 极高（撞毁夹爪或桌面） |
| **无开爪接触判胜（No-Open Win）** | 物体触碰目标区域即触发 LIBERO `done=True`，从未显式张开夹爪释放 | `90.9%` 放置类胜局未显式松爪 | 高（真机物体挂在爪上） |
| **思考膨胀与截断（CoT Spiral）** | 单轮陷入 10k–32k token 像素硬算循环，耗尽预算或丢掉 JSON 块 | 失败局平均推理 token 为胜局的 `4.63×` | 高（推理延迟不可控） |
| **旋转后寄生漂移（Post-Rotation Drift）** | 非旋钮类 `yaw` 旋转后坐标系错位，产生最大 `16.7 cm` XYZ 漂移 | 非旋钮 `yaw` 任务胜率显著偏低 | 高（视野丢失与误抓） |

### 2.1 为什么模型会学会 `z = -40 cm` 取巧？

在单目或未标定双目 RGB 条件下，深度估算误差天然大于平面像素对齐误差。RL 策略在仿真器中探索后很快发现：如果只下发谨慎的 `z = -6 cm`，一旦估浅就会悬空抓空、消耗多轮步数；而如果一步下发 `z = -35 cm`，控制器会在接触物体或桌面时触发 `stopped` 保护并立刻停在表面，随后闭合夹爪反而更容易拿分。

> “When a simulator turns collision into a free depth sensor, RL will happily trade hardware safety for fewer turns.”

## 3. 从原始轨迹到 `rua_curated_v1` 反作弊清洗

为了给后续 `BestRUA` 的 SFT 与蒸馏实验提供绝对干净的底座，我们为 `libero_pear_clean` 建立了硬性的逐轮反作弊过滤漏斗，并与零泄漏校验器绑定运行：

```python
def is_clean_pear_episode(metrics: dict, strict: bool = False) -> bool:
    """Reject contact-stop slamming, thinking spirals, empty lifts, and XY oscillation."""
    if metrics["parse_errors"] > 0 or metrics["noop_turns"] > 0 or metrics["empty_lifts"] > 0:
        return False

    max_rounds = 12 if strict else 14
    max_stops = 2 if strict else 3
    max_rtok = 6000 if strict else 8000
    max_z_ov = 6.0 if strict else 10.0
    max_rev = 2 if strict else 3

    return (
        metrics["rounds"] <= max_rounds
        and metrics["stopped_turns"] <= max_stops
        and metrics["max_rtok"] < max_rtok
        and metrics["max_z_overshoot_cm"] < max_z_ov
        and metrics["xy_reversals"] <= max_rev
    )
```

在终版 400 条 `PEAR-27B` 轨迹的 `299` 条胜局中，这套漏斗剔除了 `171` 条存在明显过量下压、频繁碰撞或思考膨胀的脏胜局，精准保留了 **`128` 条 `standard` 优质轨迹（1,187 轮）** 与 **`46` 条 `strict` 黄金子集（420 轮）**。

> [!TIP]
> 所有清洗产出都附带 `episode_metrics.final_opened_gripper` 与逐轮 `turn_metrics.z_overshoot_cm` 字段；在构造面向真机或 RoboDojo 的释放策略 SFT 时，可以直接叠加筛选条件，无需重跑全量数据管线。

## 4. 下一步：把审计结论转化为训练信号

数据清洗只是止血，真正的增益来自让小模型学会**显式尺度锚定**（利用已知夹爪开合跨度在线校准 `cm/px`）与**旋转解耦规划**。在下一篇笔记中，我们将完整复盘 `Qwen3.8-27B-PEAR` 在 LIBERO-400 上的分套件评测结果以及与原文 256k 设定的差异拆解。
