---
lang: en
title: Observations and Synthesis from Trajectory CoT Analysis (Example)
subtitle: A Grounded Reasoning Pipeline for Safe and Efficient Agents
---

## 1. TL;DR

We audit chains of thought (CoT) and execution telemetry across winning evaluation trajectories. We observe that outcome-only reinforcement learning introduces systematic shortcuts in reasoning and control, including uncalibrated excessive commands that rely on simulator collision limits, incorrect camera prior assumptions, and direct mismatches between textual conclusions and emitted actions.

To address these issues, we design a three-stage post-training pipeline grounded in explicit sensor metadata and automated per-step checks. Combining curated cold-start SFT, on-policy distillation (OPD), and constrained online PPO preserves task completion while improving reasoning efficiency and physical safety.

## 2. Empirical Observations

The excerpts below contrast a recurring shortcut against a verified geometric pattern. Hover or click any highlighted span to inspect the annotation; A4 PDF print automatically expands all notes as numbered footnotes.

### 2.1 Uncalibrated Descent and Contact-Limit Reliance

> "The distance from the gripper reference to the object bottom is unknown, but probably ~5 cm. <span class="cot-mark bad" data-tag="Excessive Command" data-note="Emits a large downward step without estimating surface clearance first.">Let's descend by z: -28.</span> <span class="cot-mark bad" data-tag="Contact Reliance" data-note="Explicitly depends on simulator collision termination, creating overload risk on hardware.">If it stops early due to contact with the plate, good.</span>"
> <span class="quote-meta">Sample Trace · Episode A, Turn 09</span>

Empirical logs show that this shortcut maintains high terminal success in simulation by substituting simulator collision limits for geometric height estimation.

### 2.2 Verified Reference-Scale Calibration (Pattern to Retain)

<blockquote class="positive">
<p>"<span class="cot-mark good" data-tag="Physical Anchor" data-note="Uses known 60 cm dual-gripper separation from state telemetry rather than assuming an unstated field of view.">Both grippers at world (25.3, +30, 15.7) and (25.3, -30, 15.7).</span> Image x: left at ~150, right at ~490. <span class="cot-mark good" data-tag="Self-Check" data-note="Back-substitutes pixel coordinates to verify scale consistency before issuing motion.">So 170 px ↔ 30 cm → about 5.67 px/cm. Check: left y=30, right y=-30.</span>"</p>
<span class="quote-meta">Reference Trace · Episode B, Turn 01</span>
</blockquote>

| Diagnostic Metric | Policy A | Policy B | Notes |
| --- | ---: | ---: | --- |
| Explicit contact-reliance turns | 20 | 0 | Counts uncalibrated downward plunges |
| Text–action mismatch rate | 3.1% | 0.0% | Final conclusion differs from JSON by $\ge 1\text{ cm}$ |

## 3. Proposed Pipeline

Figure 1 outlines the complete architecture. Automated per-step process checks feed deterministic signals into all three post-training stages.

<figure>
<!-- INCLUDE:sample_pipeline.html -->
<figcaption><strong>Figure 1 · Pipeline Overview.</strong> Explicit sensor metadata grounds the forward loop, while automated process checks drive SFT filtering, OPD correction triggers, and PPO reward shaping.</figcaption>
</figure>

During online optimization, PPO maximizes the process-constrained trajectory return:

$$
R(\tau) = R_{\text{succ}}(\tau) - \lambda_{\text{safe}} \sum_{t} c_{\text{safe}}(t) - \lambda_{\text{fid}} \sum_{t} c_{\text{fid}}(t)
$$

<div class="stage-list">
  <div class="stage-card">
    <div class="stage-head"><span class="stage-tag">Stage 1</span><span class="stage-title">Cold-Start SFT</span></div>
    <p>Retains verified geometric calibration traces while filtering unsafe contact-reliance shortcuts and text-action conflicts.</p>
  </div>
  <div class="stage-card">
    <div class="stage-head"><span class="stage-tag">Stage 2</span><span class="stage-title">On-Policy OPD</span></div>
    <p>Collects off-manifold states under student rollouts and queries the teacher model for local recovery, closing exposure bias.</p>
  </div>
  <div class="stage-card">
    <div class="stage-head"><span class="stage-tag">Stage 3</span><span class="stage-title">Constrained PPO</span></div>
    <p>Optimizes task completion jointly with contact safety and trace-action fidelity online, preventing shortcut regression.</p>
  </div>
</div>
