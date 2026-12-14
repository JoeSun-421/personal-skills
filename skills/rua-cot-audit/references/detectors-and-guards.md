# Reference: Detectors, Guardrails, `verify.sh` & Autonomous `pi-goal-x` Audit

## 1. Deterministic Detector Specifications

Use these exact, zero-LLM-cost predicates when building `scan_corpus.py` over per-turn JSONL records containing `state_in`, `parsed_action`, `state_out`, `controller_outcome`, `tokens`, and `reasoning`:

1. **`P_EMPTY_REGRASP`**
   - Gripper closes (`action.gripper < 0`) and `state_out.gripper.width <= 0.5 cm`.
   - Within the same episode, a prior empty grasp (`width_out <= 0.5 cm`) occurred at `(x', y', z')` with `hypot(x - x', y - y') <= 3.0 cm` and `|z - z'| <= 3.0 cm`.
2. **`P_EMPTY_CARRY`**
   - Previous turn `t-1` was an empty grasp (`action.gripper < 0` and `width_out <= 0.5 cm`).
   - Current turn `t` keeps gripper closed (`width_in <= 0.5 cm` and `action.gripper <= 0`) while commanding horizontal displacement `hypot(dx, dy) >= 8.0 cm`.
3. **`P_STALL_REPEAT`**
   - Current turn commands `||cmd_xyz|| >= 3.0 cm`, `controller_outcome == "stopped"`, and realized progress along commanded direction is `< 30%`.
   - Within the previous 6 turns, another stalled turn stopped within `<= 2.0 cm` of current `state_out` with cosine similarity `cos(cmd_t, cmd_prev) >= 0.8`.
4. **`P_MACRO_LOOP`**
   - Within a window of `<= 6` turns with **zero gripper commands**, cumulative path length `sum(||Δxyz||) >= 12.0 cm`, yet net displacement `||pos_t - pos_{t-k}|| <= 2.0 cm`.
5. **`P_FRAME_SPIRAL`**
   - Turn `reasoning` contains `>= 3` explicit coordinate-confusion / circular-doubt / surrender markers (e.g., `"back and forth"`, `"geometry again"`, `"I give up"`, `"getting confused"`, `"opposite of what"`, `"???"`, `";?;?"`, `"Argh"`, `"Ugh"`).
   - Pair with context-accumulation check: inspect `prompt_tokens + completion_tokens` vs `max_model_len` (separate cumulative context exhaustion from single-turn completion cap).
6. **`P_ROT_PARASITIC`**
   - `max(|Δroll|, |Δpitch|, |Δyaw|) >= 0.3 rad` AND `||actual_xyz - cmd_xyz|| >= 5.0 cm`.
   - Exclude tasks where in-contact knob twisting is the task primitive (e.g., `"turn on the stove"` while gripper closed on knob).
7. **`P_GRIP_NOOP`**
   - Arm command norm `== 0` (all `x, y, z, roll, pitch, yaw == 0`) AND one of:
     - `action.gripper == 0`, OR
     - `action.gripper > 0` while `width_in >= 7.5 cm` (already fully open), OR
     - `action.gripper < 0` while `width_in <= 0.6 cm` (already closed).

### Confound-Controlled Statistics (Fixed Seed)
- Restrict paired inference to **mixed-outcome tasks** (tasks having both `>= 1` win and `>= 1` non-win).
- For each mixed task `g`, compute `delta_g = mean(fail_g) - mean(win_g)` (both episode-level and turn-level).
- Report the unweighted mean across mixed tasks `mean(delta_g)` (in `pp`) and a **task-clustered bootstrap 95% CI** (`B = 2000`, `seed = 42`, resampling tasks with replacement).
- Never treat an unstratified pooled Fail/Win ratio as causal if the within-task CI crosses `0`.

---

## 2. Pre-Execution Deterministic Guardrails (Simple-but-Work Runtime)

Before executing any VLM action on simulator or physical hardware, apply four zero-cost checks:

```python
# 1. No-op guard (blocks P_GRIP_NOOP)
if arm_norm == 0 and (g == 0 or (g > 0 and w_in >= 7.5) or (g < 0 and w_in <= 0.6)):
    reject("No-op or saturated gripper command; specify a valid motion or state change.")

# 2. Empty-grasp guard (blocks P_EMPTY_CARRY & P_EMPTY_REGRASP)
if last_turn_was_empty_grasp and w_in <= 0.5:
    if g <= 0 and hypot(dx, dy) >= 8.0:
        reject("Gripper is empty (width <= 0.5 cm); open and re-grasp instead of transporting.")
    if g < 0 and near_prior_empty_grasp(xyz, xy_tol=3.0, z_tol=3.0) and abs(dyaw) < 0.15 and abs(dz) < 1.5:
        reject("Repeated close at prior empty-grasp pose; adjust height, yaw, or offset first.")

# 3. Collinear stall guard (blocks P_STALL_REPEAT)
if consecutive_collinear_stalls(pos, cmd_xyz, cos_min=0.8, dist_max=2.0) >= 2:
    reject("Repeated contact stop at same point; lift or move laterally to clear obstacle.")

# 4. Safe rotation guard (blocks P_ROT_PARASITIC)
if max(abs(droll), abs(dpitch), abs(dyaw)) > 0.3:
    enforce_safe_z_clearance()
    clamp_rotation_step(max_rad=0.5)
    # Post-step: trigger recovery if ||actual_xyz - cmd_xyz|| > 5.0 cm
```

And for **context hygiene** (eliminating `51/101` 131k exhaustion deaths):
- Do **not** replay full multi-turn `<think>` CoT history (`cot_history_mode="all"`). Retain only the last `k` turns or each prior turn's concise action-decision sentence (`state_in -> action -> outcome`).

---

## 3. Mandatory `verify.sh` Verification Contract

Every audit run must ship a `verify.sh` (exit code `0`) that checks:
1. **Byte-identical reproducibility**: re-run `scan_corpus.py` into a temp directory and diff `results.json` and `episode_coverage.tsv`.
2. **100% disk coverage**: unique `episode_id` set in `episode_coverage.tsv` equals the exact set of episode folders on disk, and sum of rounds equals exact JSONL line count.
3. **Adjudication precision gate**: every accepted pattern has `>= min(20, hits)` adjudicated rows in `adjudication.tsv`, precision matches `results.json`, and precision `>= 0.80`; rejected candidates record explicit reasons.
4. **Verbatim quote verification**: every excerpt in `results.json["verified_excerpts"]` AND every quoted passage in `report.md` is an exact substring of the cited `(episode_id, round)` raw JSONL field (`bad == 0`).
5. **Context audit hygiene**: verifies `prompt_tokens + completion_tokens` against `max_model_len` so 131k cumulative exhaustion is never misreported as a 32k single-turn cap.

---

## 4. Autonomous Full-Corpus Audit via `pi` (`pi-goal-x`) + Opus RPC

To delegate an exhaustive, multi-turn, self-verified corpus scan to Claude Opus inside `pi`'s `goal` mode without blocking on interactive TUI prompts:

1. **Create an isolated workspace** (e.g., `/mnt/nvme0/<user>/tmp/opus_audit/`) and configure `.pi/pi-goal-x-settings.json`:
   ```json
   {
     "provider": "kiro",
     "model": "claude-opus-5.5",
     "thinkingLevel": "high",
     "maxIdleTurns": 6,
     "maxAutonomousRuns": 35,
     "maxGoalMinutes": 90,
     "auditorTimeoutMinutes": 15,
     "auditorMaxToolCalls": 40,
     "disableTasks": false,
     "disableContracts": false
   }
   ```
2. **Use `pi --mode rpc` (not `pi -p`)** so Node's event loop stays open across `pi-goal-x`'s `.unref()` auto-continuation timers:
   - Unset `all_proxy`, `ALL_PROXY`, `KIRO_API_KEY`; set `http_proxy` / `https_proxy` if needed and `CUDA_VISIBLE_DEVICES=""` (CPU only).
   - Send `{"id":"start","type":"prompt","message":"/goal-direct <objective with Verification contract: ... Verify command: \`bash <workdir>/verify.sh\`>"}` over stdin.
   - Monitor `.pi/goals/goal_events.jsonl` for terminal events (`goal_archived` / `goal_completed` vs. `goal_paused` / `goal_aborted`).
3. **Backup off local NVMe**: once `goal_archived` fires and `verify.sh` passes independently, copy final artifacts (`report.md`, `results.json`, `scan_corpus.py`, `episode_coverage.tsv`, `adjudication.tsv`, `verify.sh`) to persistent storage or Git.
