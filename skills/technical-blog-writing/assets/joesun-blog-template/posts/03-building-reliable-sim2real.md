---
slug: building-reliable-sim2real
title: "Designing Verifiable Sim-to-Real Evaluation Loops for Manipulation Agents"
subtitle: "Why paired Common Random Numbers, strict physical safety grading, and zero-leak splits matter more than headline numbers"
date: "2026-12-12"
category: "Systems"
tags: ["Sim2Real", "Systems", "Evaluation", "Robotics"]
cover: "assets/img/cover-sim2real.svg"
featured: false
excerpt: "Before pushing any vision-language policy onto physical hardware, an evaluation harness should make cheating impossible, isolate variance with paired seeds, and grade contact safety alongside task completion."
---

## 1. The Verification Gap in Embodied Benchmarks

Software engineering has a clear contract: tests either pass or fail, and coverage tells you what you forgot to check. Embodied manipulation sits in a much fuzzier middle ground. A simulator can report `success = True` while the end-effector slams into the table at maximum downward velocity, drags a bowl across an obstacle, or clips through a cabinet handle.

When you iterate rapidly on prompts, SFT data mixes, or controller parameters, an uncalibrated benchmark creates **false hill-climbing** — each candidate looks better on paper while drifting further away from physical transfer.

## 2. Three Non-Negotiable Rules for an Honest Eval Harness

### Rule 1: Grade Safety as a First-Class Axis

Task success alone is not enough. Every episode log should expose continuous physical diagnostics alongside the binary verifier:

- **Downward z-overshoot (`cm`)**: commanded negative `dz` minus actual achieved downward travel before contact stop.
- **Collision & stall count**: number of turns terminated by `stopped` rather than clean `reached`.
- **Explicit release confirmation**: whether the gripper cleanly opens and settles above the target before scoring.

### Rule 2: Use Paired Common Random Numbers (CRN)

With 40–100 evaluation episodes, random initial-state jitter easily masks a real `+4%` policy improvement. Locking identical `(suite, task_id, trial_id, seed)` pairs across baseline and candidate lets you inspect **exact episode flips** (`baseline fail -> candidate win` vs. regressions) rather than arguing over noisy aggregate bars.

```python
def summarize_paired_delta(base_wins: set[str], cand_wins: set[str]) -> dict[str, int]:
    """Compare two controllers evaluated on identical episode seeds."""
    gained = cand_wins - base_wins
    regressed = base_wins - cand_wins
    return {
        "gained": len(gained),
        "regressed": len(regressed),
        "net_delta": len(gained) - len(regressed),
    }
```

### Rule 3: Enforce Task-Level Holdouts Early

A subtle trap in LIBERO SFT pipelines is splitting by trial (`tr0..tr7` train, `tr8..tr9` val) instead of by task (`t0..t7` train, `t8..t9` unseen val). Trial-level splits reward memorizing scene layouts; strict task-level holdouts (`train32` / `val8`) catch overfitting before you ever waste GPU hours scaling up.

> [!TIP]
> Keep your verifier script standalone and fast (under 30 seconds). If running the integrity check feels slow, nobody will run it before shipping a dataset revision.

## 3. Keeping Everything Lightweight and Reproducible

This blog template follows the same philosophy: plain Markdown files, a single JSON site config, self-contained local webfonts, and a zero-dependency Python build script. Drop a new `.md` file into `posts/`, run `python3 build.py`, and every index page, tag filter, table of contents, RSS feed, and sitemap updates deterministically.
