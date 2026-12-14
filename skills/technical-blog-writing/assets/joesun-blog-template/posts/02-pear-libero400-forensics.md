---
slug: pear-libero400-forensics
title: "Qwen3.8-27B-PEAR LIBERO-400 全量复现与原文对比"
subtitle: "131k 上下文全 CoT 回传下的 400 局完整评测记录、失败原因拆解与工程复盘"
date: "2026-12-14"
category: "Benchmark"
tags: ["LIBERO", "PEAR-27B", "Evaluation", "RUA"]
cover: "assets/img/cover-pear.svg"
featured: false
excerpt: "在本地双卡 vLLM（131k 上下文、零格式重试）条件下跑完 mit-han-lab/Qwen3.8-27B-PEAR 全部 400 条 LIBERO 轨迹：总胜率 74.75%（已完成局 75.31%），整体略超原文 74.4%，同时暴露出长程任务对上下文上限的极度敏感性。"
---

## 1. 评测协议与硬件设定

为了拿到可与 MIT HAN Lab 原文（Table A2）直接对照、同时保留完整多视角图像与原始 `<think>` 推理链的数据集，我们在 `yoti` 服务器上部署了 `mit-han-lab/Qwen3.8-27B-PEAR`（vLLM TP=2，`max_model_len=131072`），按 `4 suites × 10 tasks × 10 trials = 400` 局执行全量采样：

- **思考与历史模式**：`reasoning_effort=xhigh`、`cot_history_mode=all`、`preserve_thinking=true`、`image_history_window=all`
- **视觉与控制参数**：`512×512` JPEG（`agentview` + `wrist`）、`step_budget_scale=1.0`、`max_format_retries=0`、`fill_missing_zeros=0`
- **重试策略**：Pass 1 跑完后对 `api_error:timed out` 的 22 局执行 Pass 2 补跑，最终完成 **397 / 400** 局

## 2. 四套件结果 vs. PEAR 原文（Table A2）

| Suite | 完成数 | 胜场 | 胜率（/100） | 胜率（/已完成） | PEAR 原文（256k） | 差值（/100） | 平均轮数 | 平均 Thinking Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `libero_spatial` | `100/100` | `89` | **89.0%** | `89.00%` | `85.8%` | `+3.2%` | `10.24` | `13,625` |
| `libero_object` | `99/100` | `94` | **94.0%** | `94.95%` | `97.0%` | `-3.0%` | `10.25` | `12,858` |
| `libero_goal` | `100/100` | `68` | **68.0%** | `68.00%` | `61.4%` | `+6.6%` | `12.31` | `45,087` |
| `libero_10` (Long) | `98/100` | `48` | **48.0%** | `48.98%` | `53.2%` | `-5.2%` | `26.17` | `70,270` |
| **Overall** | **`397/400`** | **`299`** | **74.75%** | **75.31%** | **74.4%** | **`+0.35%`** | **`14.70`** | **`35,342`** |

> [!NOTE]
> 在全量 400 局里，短中程套件（`libero_spatial` 与 `libero_goal`）分别超出原文 `+3.2%` 和 `+6.6%`，而长程多子目标套件 `libero_10` 低于原文 `-5.2%`。这并非策略退化，而是由上下文窗口与截断设定差异直接造成的。

## 3. 失败原因分布与 131k 瓶颈解剖

在全部 400 局的终止原因统计中，非成功局呈现高度集中的结构：

1. **`env_budget`（46 局，11.50%）**：耗尽原生仿真步数上限，其中 `libero_10` 占 17 局、`libero_goal` 占 14 局。
2. **`parse:no \`\`\`json block found`（44 局，11.00%）**：单轮思考链触顶 32,768 output tokens 仍未收尾输出 JSON 动作块，在 `libero_10`（28 局）与 `libero_goal`（15 局）高度聚集。
3. **`context_limit`（8 局，2.00%）**：长程任务每轮保留完整历史 `<think>` 与双目图像，约 23–25 轮即撞上 `131,072` 上限（原文采用 `256k`）。
4. **`api_error:timed out`（3 局，0.75%）**：`libero_10_t9_tr0`、`libero_10_t9_tr1` 与 `libero_object_t5_tr5` 单轮超 1800s 请求超时。

```bash
# 在 gc50s 数据盘一键校验完整归档与清洗后数据集完整性
cd /mnt/nvme1/joesun/data
sha256sum -c SHA256SUMS.txt
python3 rua_curated_v1/scripts/verify_rua_curated_v1.py rua_curated_v1
```

## 4. 工程启示

> [!WARNING]
> 在长程具身推理中，“无条件全历史 CoT 回传”不仅拉高显存与 KV Cache 压力，更会把早期错误的空间估算固化在上下文里，诱发后期滚雪球式的思考膨胀。

这也直接引出了我们后续在 `BestRUA` 中的核心实验假设：**阶段压缩记忆（Phase-Compacted Memory）** 配合 **反作弊清洗 SFT 池（`mix1` / `mix2`）**，有望在不牺牲长程记忆的前提下，把平均推理开销压低一个数量级。
