---
lang: zh-CN
title: 基于轨迹 CoT 分析得出的观察现象与总结（示例）
subtitle: A Grounded Reasoning Pipeline for Safe and Efficient Agents
---

## 1. TL;DR

我们对多组获胜轨迹的思维链（CoT）与执行日志进行了系统审计。我们发现，仅以终端成败作为奖励信号的在线强化学习，会在推理与控制环节引入可观测的捷径行为，表现为缺失物理校验的过量指令、错误相机先验假设，以及文本结论与最终输出动作之间的不一致。

针对上述问题，我们提出一套三阶段后训练管线：以显式参数输入与自动化过程检查为底座，依次衔接清洗后的冷启动 SFT、同策略蒸馏（OPD）以及带过程约束的在线 PPO，在保持任务成功率的同时提升推理效率与物理安全性。

## 2. 分析问题

以下选取两条对照轨迹，通过内联动态批注标出典型异常模式与保留样本（悬停或点击高亮片段可查看对应诊断，PDF 导出时自动展开为编号脚注）。

### 2.1 缺失高度校验的过量指令与先验误差

> "The distance from the gripper reference to the object bottom is unknown, but probably ~5 cm. <span class="cot-mark bad" data-tag="过量下压" data-note="目标高度未完成几何估算时，直接下发远超安全余量的负向位移指令。">Let's descend by z: -28.</span> <span class="cot-mark bad" data-tag="依赖截停" data-note="显式依赖仿真器碰撞限位中止运动，在真机环境中将产生过载风险。">If it stops early due to contact with the plate, good.</span>"
> <span class="quote-meta">Sample Trace · Episode A, Turn 09</span>

数据显示，此类策略在仿真环境下可维持较高终局成功率，其代偿来源在于环境碰撞限位替代了真实几何推理。

### 2.2 可验证的参考尺度标定（保留模式）

<blockquote class="positive">
<p>"<span class="cot-mark good" data-tag="物理锚定" data-note="利用系统观测中已知的双臂物理间距 60 cm 建立直接尺度基准，避免凭空假设视场角。">Both grippers at world (25.3, +30, 15.7) and (25.3, -30, 15.7).</span> Image x: left at ~150, right at ~490. <span class="cot-mark good" data-tag="自洽校验" data-note="反代左右像素坐标验证比例尺误差，确保后续控制量具备可检验的物理量纲。">So 170 px ↔ 30 cm → about 5.67 px/cm. Check: left y=30, right y=-30.</span>"</p>
<span class="quote-meta">Reference Trace · Episode B, Turn 01</span>
</blockquote>

| 指标维度 | 基线策略 A | 对照策略 B | 说明 |
| --- | ---: | ---: | --- |
| 显式碰停依赖轮次 | 20 | 0 | 仅统计未完成几何估算的过量下压 |
| 文本–动作硬矛盾率 | 3.1% | 0.0% | 末段结论与最终 JSON 偏差 $\ge 1\text{ cm}$ |

## 3. 提出方案

图 1 展示了完整的闭环管线架构。系统将自动化过程检查直接接入三个后训练阶段，点击标签或模块可隔离对应信号流。

<figure>
<!-- INCLUDE:sample_pipeline.html -->
<figcaption><strong>图 1 · 管线架构概览。</strong> 显式传感器元数据进入推理环路，自动化过程检查分别为 SFT 过滤、OPD 纠偏触发与 PPO 奖励塑形提供确定性信号。</figcaption>
</figure>

在最终的在线强化学习阶段，PPO 优化的过程约束回报定义如下：

$$
R(\tau) = R_{\text{succ}}(\tau) - \lambda_{\text{safe}} \sum_{t} c_{\text{safe}}(t) - \lambda_{\text{fid}} \sum_{t} c_{\text{fid}}(t)
$$

<div class="stage-list">
  <div class="stage-card">
    <div class="stage-head"><span class="stage-tag">Stage 1</span><span class="stage-title">冷启动 SFT</span></div>
    <p>保留参考尺度标定等高质量几何样本，剔除显式碰停依赖与文本–动作矛盾轮次，建立紧凑的初始策略分布。</p>
  </div>
  <div class="stage-card">
    <div class="stage-head"><span class="stage-tag">Stage 2</span><span class="stage-title">同策略蒸馏（OPD）</span></div>
    <p>基于学生模型自身滚动轨迹收集偏移状态，由教师模型在真实暴露状态上给出局部纠正，缩小训练与部署分布差距。</p>
  </div>
  <div class="stage-card">
    <div class="stage-head"><span class="stage-tag">Stage 3</span><span class="stage-title">约束在线 PPO</span></div>
    <p>在闭环环境中采用 PPO 联合优化任务完成度、接触安全项与推理忠实度，防止策略在后期优化中退化为高风险捷径。</p>
  </div>
</div>
