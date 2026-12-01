# Validation recipes

Concrete procedures for each rung of the ladder. Adapt names to the project; keep the gates.

## R0 Fidelity: replay before you trust

1. Rebuild each episode from its own record (task, initial state, seed, budget).
2. Re-execute the recorded actions through the same controller and compare every step's recorded state with the replayed one, plus the controller outcome and step count.
3. Mark the first mismatch per episode. Metrics computed after a mismatch are flagged, not used.
4. Report the share of faithful episodes per source. A source that no longer replays (for example hand-authored demonstrations recorded under an older controller) must be re-recorded before reuse.

## R1 Recount

Re-run the audit script on the current export and diff its totals against every document that quotes them. Fix the documents, cite the script, and store the regenerated summary next to the evidence.

## R2 Dense paired comparison

1. Pair episodes that share the initial state and budget across the two arms.
2. Choose a ground-truth progress measure that is monotone in task progress and invisible to the agent, for example the closest approach of the tool to the target, two-finger contact, lift height, distance to the destination, or a satisfied predicate. Define a stage ladder if useful: none, near, grasped, lifted, placed, success.
3. Count pairs where arm A beats arm B by more than a noise threshold and the reverse. Use an exact two-sided sign test on the discordant pairs: p = min(1, 2 * sum_{i <= min(w, l)} C(n, i) / 2^n) with n = w + l.
4. Check confounds: number of rounds, steps and tokens per arm, truncation, and whether the measure saturates.

## R3 Controlled-state pilot (handover or fork)

1. Use a privileged scripted expert to drive the task to defined phases (for example hover, ready to grasp, lifted, above the destination), and save the exact simulator state.
2. From each root, run each arm for a short fixed horizon. Arms differ only in the factor under test. Use identical seeds where sampling is involved.
3. Score the sub-step each root requires (grasp from hover, lift from ready, place from lifted).
4. Keep it small: a few scenes and one sample per cell is a description, not an inference. Look for mechanisms in the transcripts, for example the agent not recognizing that it already holds the object.

## R4 Prompt-versus-interface diagnosis

Re-run the failing roots with one added sentence that states the rule the agent broke. If the error persists (for example small positive gripper-width changes that the controller executes as a full opening), the fix belongs in the interface: replace the continuous quantity with discrete commands, or move the conversion into code.

## R5 Oracle gate for a new interface or environment

1. Implement the interface and the executor, then a privileged expert that acts only through that interface.
2. Unit checks: projection of a known object point lands on its segmentation mask; a commanded move reaches its target within tolerance; a vertical move ends within tolerance.
3. Run the expert on the training split. Report success per task and the cause of each failing task (for example an object inside a drawer). Gate on a preset threshold such as 80%.

## R6 Small pilot of the real system

1. Load the model and run one generation per mode; record latency, tokens and peak memory.
2. Run a short training smoke (tens of steps): the loss falls, outputs parse, memory stays inside the budget.
3. Run a handful of closed-loop episodes and report them as a pilot. Stop and ask before scaling.

## What to record for every rung

Command, code version, configuration, seed, model and sampling parameters, hardware and peak memory, start and end time, termination reason, and the data path. One manifest per run; no result enters evidence without one.
