---
name: ambitious-agent-scoping
description: Reframes conservative plans, timelines, and roadmaps for 10x-100x validated production with AI agents. Use when scoping or pushing an ambitious project, auditing human-era estimates with the "Divide by 30" exercise, diagnosing why agentic output feels like slop (missing verification, slow decisions, or failure to kill), organizing a backlog by risk and verifiability, choosing prototypes over meetings, or tracking agent capability frontiers in IMPOSSIBLE.md.
---

# Ambitious Agent Scoping

## Overview

The bottleneck in agentic engineering is rarely the agent's ability to produce code—it is your ambition in setting the target, paired with your infrastructure for **verifying**, **deciding**, and **killing** the output. Both humans and models anchor on pre-agent timelines and cautious scopes. Putting an agent inside a human-speed workflow yields a modest 2x–3x speedup; redesigning the workflow around cheap building unlocks **10x validated production** without scaling up slop.

> **Core rule:** Ambition sets the target; validation proves you hit it. Only add zeros (2x → 5x → 10x → 100x) as fast as your checks, decision cadence, and kill discipline can keep up.

Based on Addy Osmani's *"Your Ambition is your Agent's Bottleneck"* (2026). Full reference tables, prompts, and templates live in [references/frameworks-and-prompts.md](references/frameworks-and-prompts.md).

## When to Use

- Scoping a new project, quarterly roadmap, or intimidating backlog item that feels "too big"
- Challenging a conservative timeline ("30 days instead of 90") or a model's own modest estimate
- Teams stuck at 2x speed complaining that "AI just produces slop"
- Deciding whether to hold another product/design debate or prototype multiple variants instead
- Launching speculative/discovery features without drowning in maintenance debt
- Calibrating what current models can and cannot reliably do via an `IMPOSSIBLE.md` log

**When NOT to use:** Small, single-file bugfixes with obvious scope; writing detailed line-by-line specs or task checklists after scope and checks are already settled (use `spec-driven-development` or `planning-and-task-breakdown`); auditing code-level quality gates (`constraint-driven-development`).

## How It Works

Select the step(s) that match the user's immediate problem, or run the full sequence when rewriting a roadmap or starting an ambitious initiative.

### Step 1: Diagnose the Current Rung & Check Health Signals

Before pushing scope higher, identify where the team or workflow actually sits on the **2x → 5x → 10x → 100x** ladder (see full ladder and prerequisites in [references/frameworks-and-prompts.md](references/frameworks-and-prompts.md)):

- **2x (Tools):** Same work, faster. Bottleneck shifts from typing → reviewing.
- **5x (Process):** Parallel streams, preview environments, evidence-based review. Bottleneck shifts from reviewing → coordinating.
- **10x (Verification):** Different plan (10 features instead of 3; quarter's roadmap in weeks). Automated evals, flags, written "good" criteria. Bottleneck shifts from coordinating → checking.
- **100x (Decisions):** Different questions (20 experiments instead of 1 argument; next product). Preset thresholds, weekly decisions, routine kills. Bottleneck shifts from checking → judgment and taste.

Audit the **three constraint signals**:
1. **Verification → Revert rate** (*your slop meter* — watch this first)
2. **Decision-making → Time from evidence to decision** (watch for lean "inventory" piling up unshipped)
3. **Killing/Pruning → Share of missed-threshold experiments killed on time**

**Hard rule:** You can skip rungs, but you **cannot skip checks**. If revert rate is climbing, drop back a level and build the missing verification layer before adding another zero.

### Step 2: Run the "Divide by 30" Constraint Audit

Estimates are recollections of how long humans used to take to type. Break anchoring on any project or roadmap item:

1. **Divide the timeline by 30** (e.g., 3 months → 3 days; 3 weeks → tomorrow). Frame it strictly as a **diagnostic experiment**, not a delivery commitment.
2. Ask: *"What would have to be true to ship this by [compressed date]?"*
3. Sort every blocker into **three piles**:
   - **Real constraints** (legal review, 40-hour migration, enterprise IT coordination) → *This is your real critical path. Start these today, in parallel, before writing code.*
   - **Inherited constraints** (two-round design doc written for unprototypable code, 1-week manual QA buffer, "the agent said it would take a week") → *Question and strip every step that only existed because building used to be slow.*
   - **Verification constraints** ("we wouldn't know if it worked", "nobody can review that much in a day") → *Build these automated checks first—they set your true speed ceiling.*

Remember: speed is not the goal by itself. Shipping in a day instead of a month trades a month of speculating for a month of real user evidence.

### Step 3: Choose the Right Product Ambition Play

Match the user's situation to one of the four 10x–100x plays:

#### Play A: Clear the Agreed-Upon Backlog (Risk × Verification 2×2)
Instead of *"which 3 items next sprint?"*, ask *"what would it take to clear the top 50 in a month?"* Sort backlog items into four buckets:
- **Low risk + Easy to verify:** Batch nightly with agents, gate on automated checks, ship behind flags. No meetings.
- **Low risk + Hard to verify:** Ship small to a subset of users, watch telemetry, keep or roll back.
- **High risk + Easy to verify:** Build with agents, then personally review the *evidence* (tests, shadow runs, metrics) rather than every line.
- **High risk + Hard to verify:** Pricing, core UX, high-trust flows — spend your saved human judgment here.

#### Play B: Prototype Funnel Instead of Meetings ("Experiment 20×, Don't Argue 1×")
**Rule:** When `build time < meeting time`, skip the meeting. You do not need massive A/B traffic—filter ideas through a progressively cheaper funnel:
1. Build **~10 real working prototypes** (real UI + sandbox backend, not static wireframes).
2. **Dogfood all 10 for a day** → typically kills ~5 immediately for reasons wireframes hide.
3. Run **5-user usability tests** on the survivors.
4. Run **fake-door or small-cohort tests** on the top 2–3 with early metrics.
5. **A/B test the final 1** against production with existing traffic.

*The prototype is your spec. The learning log is your PRD.*

#### Play C: Build to Learn vs. Build to Maintain
*Code is cheap. Promises aren't.* Every shipped feature adds support, docs, edge cases, and cognitive load. Whenever building a speculative or "competitor has it" feature, require all four guardrails before launch:
1. **Upfront keep metric:** Dated and written *before* launch (e.g., *"Keep if ≥15% of requesters use it weekly after 30 days"*).
2. **Default kill date:** If it has not earned a keep decision by `[date]`, it is deleted by default.
3. **Minimal blast radius:** Feature-flagged, cohort-gated, explicitly labeled `experimental`.
4. **Celebrated kills:** Make killing a missed-threshold experiment a routine win, not a failure.

#### Play D: The 100x "New CEO" / Disruption Prototype
Ask the Andy Grove question: *"If a 2-person AI-native startup attacked our users today, what would they build, what would they deliberately omit, and what pain would they erase?"*
- Mine **internal tools** that are secretly products and **customer workarounds** (manual CSV exports, Zapier glue, human data-porting).
- Spend 1–2 weeks prototyping that competitor with real code—not a slide deck—and run it against your current product.

### Step 4: Write the Superintelligence Brief & Validation Stack

Overcome both your own caution and the model's inherited modesty: **pretend the agent is a superintelligence** and run the ambitious version of the task.

Do **not** script step-by-step micro-instructions. Give the agent:
1. **The bigger goal** (the 10x outcome, not an intern-sized slice)
2. **Explicit guardrails** (boundaries, budgets, blast radius, non-goals)
3. **A written Definition of "Good" first** (agreed before building so the agent isn't guessing)
4. **The 4-layer validation loop:**
   - *Automated rejection:* tests, evals, type checks, visual diffs, performance budgets
   - *Safe exposure:* preview environments, feature flags, staged rollouts, kill switch
   - *Real signal:* trusted telemetry and a short loop to real users
   - *Written spec:* explicit pass/fail criteria

**Token-budget reality check:** You do not need to burn unlimited tokens everywhere. Pick **one ambitious task** on the current plan that will teach you the most about what your agent and checks can handle, and run it end-to-end.

### Step 5: Audit 10x/100x Scale Walls & Update `IMPOSSIBLE.md`

When pushing past 10x, explicitly check the five non-coding constraints agents do not automatically solve:
- **Customer attention:** Ship coherent releases; use agents to polish and prune, not flood users.
- **Decision cadence:** Move decisions closer to the work; pre-agree cutoffs so finished code does not rot as "inventory."
- **Rest of the company:** Have agents draft docs, support macros, and enablement alongside code so downstream teams aren't stuck at 1x.
- **Collisions:** Define explicit ownership/interfaces and run continuous integration checks across parallel streams.
- **Taste:** *"The stuff you choose not to build is the product."* Spend saved time on taste and pruning.

When an ambitious agent run **fails**, diagnose whether the failure was:
1. Vague goal / missing spec of "good"
2. Missing automated check or harness
3. Genuine current model capability limit

Fix (1) and (2) immediately. Log (3) in **`IMPOSSIBLE.md`** at the repo root (using the template in [references/frameworks-and-prompts.md](references/frameworks-and-prompts.md)) with the task, prompt, context, and failed check. Re-run `IMPOSSIBLE.md` with improved prompts and checks whenever models upgrade—let your ambition rise empirically with the results.

## Common Rationalizations

| Rationalization | Why It's Wrong |
| :--- | :--- |
| *"With AI we can do this in 30 days instead of 90."* | A polite 3x discount on a human-typing plan ("electric motor in a steam factory"). Run Divide-by-30 to see if the real work is 3 days + 2 weeks of external dependencies. |
| *"AI just produces slop."* | Almost always a symptom of missing written criteria for "good" or trying 10x output with 2x manual review. Check revert rate and build automated rejection first. |
| *"The agent estimated this will take two weeks."* | Models learned human effort estimates from training data. Push past both your estimate and the model's estimate; let a real check decide. |
| *"We don't have enough traffic to test 20 ideas."* | You don't A/B test 20 ideas. Use the prototype funnel: dogfooding + 5-user tests cut 80% of ideas before traffic is ever needed. |
| *"It's already built—let's just leave it shipped."* | Code is cheap; maintenance and user confusion are expensive. Default-kill anything that misses its preset keep metric by its kill date. |
| *"Agents are only good for small, bounded tasks."* | Self-fulfilling ceiling: if you only assign intern-sized tasks, you never discover larger capability. Test the frontier and log real limits in `IMPOSSIBLE.md`. |

## Red Flags

Stop and correct course if you notice any of these during scoping or execution:

- **No verification plan:** Raising output volume without naming the automated checks and revert-rate baseline.
- **Inventory buildup:** Completed agent PRs or features piling up waiting for quarterly or committee approval.
- **Open-ended experiments:** Shipping an "experimental" feature with no dated keep threshold or kill date.
- **Micromanaged agent prompts:** Scripting every implementation step instead of defining the goal, guardrails, and verification loop.
- **Static "AI can't do X" claims:** Treating a 6-month-old failure as permanent truth without logging and re-testing it in `IMPOSSIBLE.md`.

## Verification

Before finalizing a reframed roadmap, Divide-by-30 audit, experiment funnel, or ambitious agent brief, confirm:

- [ ] **Current rung & bottleneck named:** Clearly states whether the constraint is review, coordination, verification, or decision/killing—not coding speed.
- [ ] **Three constraint piles separated:** Real constraints (started immediately), inherited human-speed habits (cut), and verification gaps (built first) are distinct.
- [ ] **Validation stack specified:** Concrete automated checks, safe exposure (flags/previews), and written "good" criteria exist before scaling volume.
- [ ] **Kill/keep discipline built in:** Any discovery or prototype work has a pre-written keep metric, blast-radius limit, and default kill date.
- [ ] **Next single bold test identified:** Respects budget by picking one high-learning ambitious task (plus `IMPOSSIBLE.md` logging if it fails) rather than boiling the ocean.
