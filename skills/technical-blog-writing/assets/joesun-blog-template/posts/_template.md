---
slug: your-post-slug
title: "你的文章标题（支持中英文混排）"
subtitle: "一句话概括这篇文章解决的核心问题或实证结论"
date: "2026-12-15"
category: "Notes"
tags: ["Research", "Robotics"]
cover: "assets/img/cover-cot.svg"
featured: false
draft: true
excerpt: "显示在首页和 Journal 卡片上的 1-2 句精炼摘要。"
---

## 1. 背景与核心问题

在这里写下具体的物理现象、失败案例或直觉示例，再引入方法与实验细节。

> [!NOTE]
> 支持四种杂志级 Callout：`[!NOTE]`、`[!IMPORTANT]`、`[!WARNING]`、`[!TIP]`。

## 2. 实验数据与代码

| 实验组 | 指标 A | 指标 B | 备注 |
|---|---:|---:|---|
| Baseline | `74.4%` | `14.7` | 基线对照 |
| Ours | **`82.0%`** | **`9.8`** | 显著提升 |

```python
# 代码块会自动带上语言标签与一键复制按钮
def hello(name: str = "JoeSun") -> str:
    return f"Hello, {name}!"
```

## 3. 总结

写完后将顶部的 `draft: true` 删除或改为 `false`，运行 `python3 build.py` 即可自动发布到 `dist/`！
