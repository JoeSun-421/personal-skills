---
name: idea-validation-ladder
description: "Validate a research idea with the cheapest decisive evidence first: replay and recount existing logs, paired comparisons on dense ground-truth metrics, controlled-state pilots, a prompt-versus-interface diagnosis, an oracle check of any new interface, then a small pilot of the real system, and only then scale with the user's agreement. Use when an idea needs evidence before training or large runs, when success rates sit at a floor, or when the user asks for a survey with small-scale validation."
---

# Idea Validation Ladder

Climb from evidence that costs nothing to evidence that costs a run. Each rung answers one question, has a cost, a gate and a result that would refute the idea. Stop at the rung the user asked for and report; moving to a costlier rung is a new agreement, not a default.

## Ground rules

- Agree on the validation scale first. "Survey and small-scale validation" means existing data, a few episodes and smoke tests, not a full data generation or training run. Ask before any job longer than a few minutes, any shared service beyond its protocol, any download above the agreed size, and anything published.
- Change one factor per comparison and keep the unit of analysis (task, initial state, episode) paired across arms.
- Write the gate before running the rung. Record command, version, seed, resources and result next to the data, and keep negative results.
- Tag every claim: measured, published, hypothesis or plan. Never let a pilot's number stand for a claim it did not test.

## The rungs

[validation-recipes.md](references/validation-recipes.md) has a concrete recipe for each rung.

| Rung | Question | Typical cost | Gate before moving on |
| --- | --- | --- | --- |
| R0 Fidelity | Can the existing records be replayed or recomputed exactly? | Minutes of CPU | Every record used later reproduces, or the unfaithful ones are excluded and reported |
| R1 Recount | Do the numbers in the documents still match the data? | Minutes | Stale numbers corrected from a committed script |
| R2 Dense paired comparison | When terminal success is near zero, does the intervention move a ground-truth progress measure on the same starts? | Minutes to an hour, no new model calls | A paired test on discordant pairs; confounds such as rounds or budget checked |
| R3 Controlled-state pilot | From identical states the system cannot reach on its own, does the intervention change the next sub-step? | Tens of model calls | Mechanism-level observations; descriptive counts only |
| R4 Diagnosis | Is the failure fixed by telling the system the rule, or is it built into the interface? | Tens of calls | If the prompt fix fails, change the interface instead of the prompt |
| R5 Oracle gate | Can a privileged scripted expert solve the task through the new interface or environment? | CPU and rendering, no model calls | Expert success above a preset threshold, per-task coverage reported, geometry and units checked |
| R6 Small pilot | Does the real pipeline run end to end on a handful of cases? | A few episodes or a short smoke run | Loss falls, memory and speed measured, outputs parse; stop and report |
| R7 Scale | Does the effect hold at the pre-registered size? | Hours to days | Only with the user's agreement and locked criteria |

## Reading results

- A floor effect hides value. If both arms almost never succeed, success cannot rank them; use the dense measure and say that success was uninformative.
- A pilot from expert-built states removes history the system would have had. Report that confound with the result.
- If a fix in the prompt leaves the error in place, the error is a habit or an interface property; changing the interface removes a whole error class.
- When an oracle fails on a subset of tasks, report the subset and its cause; do not drop it silently.

## Reporting

For each rung reached, write one line each: question, cost, result with numbers, gate status, next step and what the user needs to decide. End with what is still unknown and the cheapest rung that would resolve it.

## Pitfalls

- Running a full generation or training job when the user asked for a survey.
- Building a toy environment when the user wants evidence on the real task.
- Widening a shared service's concurrency or batch size without approval; record any deviation.
- Treating a training-loss curve as validation of the behavior it is meant to produce.
