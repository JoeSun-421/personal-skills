---
name: rua-cot-audit
description: >-
  Run bias-free, full-corpus Bad Pattern audits on Robot-Use Agent (RUA) and
  embodied VLM Chain-of-Thought (CoT) trajectories (wins AND failures), verify
  candidate detectors via within-task matched cluster-bootstrap CIs and
  >=20-hit verbatim adjudication (>=80% precision), filter dirty wins before
  SFT/RL, and convert verified failure modes into deterministic pre-execution
  guardrails. Also includes the autonomous pi-goal-x RPC recipe for running
  exhaustive Opus audits with automated verify.sh sign-off.
---

# RUA CoT & Trajectory Bad Pattern Audit (`rua-cot-audit`)

Discover **Simple-but-Work**, high-signal Bad Patterns across an entire embodied rollout corpus without confirmation bias, confound inflation, or noisy regexes. Validated on a full 400/400-episode (`5,859`-turn) PEAR-27B LIBERO audit where moving beyond legacy pixel/slam heuristics lifted failure-episode explanatory coverage from **73.3% → 97.0%** (turn coverage **8.5% → 36.0%**) with **90.9%–100%** adjudicated precision across 7 compact patterns.

---

## 1. The 4-Stage Full-Corpus Audit Protocol

Never audit only failures, never rely on raw win/fail ratios alone, and never ship a regex detector without verbatim precision adjudication.

| Stage | Goal | Mandatory Gate |
| --- | --- | --- |
| **S1. 100% Deterministic Telemetry & Residual Scan** | Scan `100%` of episodes and turns (`wins` + `non-wins`) into a fixed-seed reproducible script (`scan_corpus.py`) outputting `results.json` + `episode_coverage.tsv`. Separate known patterns from **unexplained residual failures and dirty wins**. | `episodes_scanned == disk_count`, `turns_scanned == sum(rounds)`, byte-identical re-run. |
| **S2. Open-Ended Verbatim Reading** | Build compact state-action-reasoning traces (`episode_id, round, state_in -> action -> state_out, outcome, width, tokens, conclusion`) and read **100% of failed episodes** plus anomalous/long wins before locking candidate hypotheses. | Reading notes cover all failure regimes; hypotheses come from observed behavior, not only prior checklists. |
| **S3. Statistical Confound Control & Verbatim Adjudication** | For every candidate detector, compute: (1) episode & turn rates (win vs. fail + Fail/Win ratio), (2) **within-task matched** `Fail − Win` delta (pp) with task-clustered bootstrap 95% CI on mixed-outcome tasks, and (3) **adjudicate ≥20 matched hits** (or 100% if `<20`) in `adjudication.tsv`. | **Precision ≥ 80%** required to enter the accepted catalog; otherwise tighten and re-adjudicate, or explicitly move to **Rejected Candidates**. |
| **S4. Clean-Win Filtering, Guardrails & `verify.sh`** | Audit winning episodes for hidden bad habits before SFT/RL, map each accepted pattern to deterministic pre-execution guardrails / prompt / RL levers, and lock every claim behind `verify.sh`. | `verify.sh` exits `0`: byte-identical re-run, 100% episode coverage, all quoted substrings verified verbatim in raw JSONL. |

---

## 2. Seven High-Signal Embodied Bad Pattern Archetypes

Prioritize compact, physically grounded behavioral patterns over sprawling lexical taxonomies. Reference benchmark: PEAR-27B LIBERO-400 (`299` wins, `101` non-wins, `5,859` turns).

| Pattern ID | Behavior & Core Mechanism | Deterministic Signal | Actionable Lever |
| --- | --- | --- | --- |
| **`P_EMPTY_REGRASP`** | Repeatedly closing empty jaws at nearly the same 3D point without changing grasp strategy (height, yaw, offset). Highest failure discriminator (`×65.1`, `+13.8 pp` matched, `22/22` TP). | `close` yields `width <= 0.5 cm` within `xy <= 3 cm, z <= 3 cm` of a prior empty grasp. | **Pre-exec guard**: block repeat close within `3 cm` after empty grasp unless `yaw` or `z` changes; reward first-close grasp (`98.3%` win vs `61.5%` fail). |
| **`P_EMPTY_CARRY`** | Executing a large transport/pull while closed on air. Usually **not** state blindness (`79/90` CoTs acknowledge empty jaws) — **action disobeys acknowledged state** (`15/15` TP, `0` wins). | Next turn after empty grasp keeps gripper closed and commands `xy >= 8 cm`. | **Pre-exec guard**: reject closed-gripper large horizontal moves when `width <= 0.5 cm`. |
| **`P_STALL_REPEAT`** | Treating `controller_outcome == "stopped"` as "didn't move far enough" and slamming into the same contact point again (`48.5%` fail eps, `20/22` TP). | `cmd >= 3 cm`, `stopped`, progress `< 30%`, and a prior same-direction (`cos >= 0.8`) stall within `<= 2 cm` in last 6 turns. | **Pre-exec guard**: after 2 collinear stalls within `2 cm`, require lift or lateral clearance before retrying. |
| **`P_MACRO_LOOP`** | Multi-step cyclic back-and-forth with zero net progress and no gripper change (`×13.0`, `20/22` TP). | Returns within `<= 2 cm` of a pose from `<= 6` turns ago after `>= 12 cm` cumulative path with no gripper command. | **RL / Loop breaker**: penalize cyclic displacement loops; prompt explicit hypothesis change on failed push/pull. |
| **`P_FRAME_SPIRAL`** | Repeatedly re-deriving camera/world axes from pixels until self-contradiction (`8,011` med comp tok vs `685` normal; `+38.1 pp` ep / `+8.5 pp` turn matched, `22/22` TP). Under `preserve_thinking=true`, drives **52.4%** of final prompt tokens in 131k context-exhaustion deaths. | `>= 3` explicit frame-confusion / surrender markers in one turn (or multi-turn axis flip + length spike). | **Context hygiene + SFT**: do not retain full CoT history across all turns (keep last action decision or sliding window `k`); drop/truncate spiral turns from SFT; penalize cumulative CoT tokens in RL. |
| **`P_ROT_PARASITIC`** | Large wrist rotation (`roll/pitch/yaw`) triggering unintended `5–69 cm` end-effector translation when the policy assumes in-place fingertip rotation (`×20.7`, `12/12` TP after excluding knob-twist tasks). | `max(|Δr|, |Δp|, |Δy|) >= 0.3 rad` and `||actual_xyz - cmd_xyz|| >= 5 cm` (excluding task-required knob twists). | **Safety guard**: lift to safe clearance before rotating, cap per-step rotation `<= 0.5 rad`, abort/recover if drift `> 5 cm`. |
| **`P_GRIP_NOOP`** | Entire turn wasted on zero motion or saturated gripper commands (`×17.8`, `+12.2 pp` matched, `8/8` TP). | Zero arm delta + (`cmd == 0` OR open when `width >= 7.5 cm` OR close when `width <= 0.6 cm`). | **Pre-exec guard**: zero-cost deterministic validator rejecting saturated or all-zero commands. |

---

## 3. Eight Proven False-Positive & Confound Traps

Always check these before claiming a pattern or training reward:

1. **Bowl-rim pinch fools drop detectors (`P_DROP_BLIND` trap)**: Post-lift `width = 0.4–0.5 cm` is frequently a valid rim grasp on thin bowls (`4/22` TP; fired MORE in wins `22.4%` than fails `11.9%`). Require `width <= 0.2 cm` plus subsequent regrasp/visual confirmation before labeling a drop.
2. **Future-step plans fool CoT-vs-JSON regexes (`P_COT_JSON` trap)**: Scanning whole CoT text for action numbers catches multi-step plans (`"Action 2: ..."`) and pixel arithmetic (`3/22` TP). Parse only the final committed action sentence or skip lexical heuristics.
3. **Self-doubt that resolves correctly fools wrong-target regexes (`P_WRONG_TARGET` trap)**: `4/22` TP; most genuine hits trace to task-specific wording ambiguity (e.g. `"back compartment"`).
4. **Universal habits have zero failure discrimination (`OLD_PIXEL` trap)**: A behavior appearing in `98.7%` of wins and `100%` of failures cannot explain failure rate — evaluate it on efficiency/generalization, not win-rate causality.
5. **Raw ratios hide task confounding (`OLD_ZSLAM` trap)**: Oversized `-z` contact stops show `×2.3` raw fail/win ratio, yet within-task matched Δ can be flat (`+0.7 pp [-18.1, +17.4]`) when driven by task geometry. Treat physical safety hacks as **safety constraints**, not necessarily primary win-rate predictors.
6. **`parse:no json` often hides cumulative context exhaustion, not single-turn runaway**: Always inspect `prompt_tokens + completion_tokens` against `max_model_len`! On LIBERO-400, `43/44` `parse:no json` failures hit the `131,072` total context ceiling (`88.9%` median prompt share from retained history CoT), while only `1/44` hit the `32,768` per-turn cap.
7. **Task-required rotations fool parasitic-rotation checks**: Exclude explicit knob/dial-twisting tasks when scoring unintended rotation drift.
8. **Never train SFT on unaudited wins**: On LIBERO-400, `122/299` wins still contained ≥1 bad pattern (only `177/299` were clean; even a curated `standard` subset had `5` wins leaking `P_FRAME_SPIRAL`). Always cross-filter winning trajectories with the verified detector suite before SFT.

---

## 4. Reference Detectors, Guardrails & Autonomous `pi-goal-x` Recipe

Read [references/detectors-and-guards.md](references/detectors-and-guards.md) for:
- Exact mathematical definitions of the 7 detectors & within-task cluster-bootstrap CI recipe
- Drop-in pre-execution deterministic guardrail specification
- Mandatory `verify.sh` verification contract checklist
- Running an isolated, zero-bias full-corpus audit autonomously using **Opus in `pi` (`pi-goal-x` RPC mode)**
