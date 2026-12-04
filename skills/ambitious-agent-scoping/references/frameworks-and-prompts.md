# Reference Frameworks, Prompts & Templates

Distilled from Addy Osmani's *"Your Ambition is your Agent's Bottleneck"* (2026). Use these tables and templates alongside [SKILL.md](../SKILL.md).

---

## 1. The 4-Layer Validation Stack

For product teams, validation means more than unit tests passing:

| Layer | What it looks like |
| :--- | :--- |
| **Automated rejection** | Tests, evals, type systems, visual diffs, performance budgets |
| **Safe exposure** | Preview environments, feature flags, staged rollouts, a kill switch |
| **Real signal** | Telemetry you trust, a short feedback loop to real users |
| **A spec written down first** | What "good" means, agreed before anything is built (the part teams usually skip) |

---

## 2. The Ambition Ladder (2x → 5x → 10x → 100x)

| Multiplier | What you're really doing | What has to change | Where the bottleneck moves | The question to ask |
| :--- | :--- | :--- | :--- | :--- |
| **2x** | The same thing, faster. The agent does the work you would have done. | Your tools | From typing to reviewing | *"What can I delegate?"* |
| **5x** | Things differently. Several streams in parallel, no waiting on handoffs. | Your process | From reviewing to coordinating | *"What am I waiting on?"* |
| **10x** | Different things. The next ten features instead of the next three; a quarter's roadmap in weeks. | Your verification | From coordinating to checking | *"What would we build if building cost a tenth?"* |
| **100x** | Different questions. Twenty experiments instead of one argument; the product you weren't sure about; the next product. | Your decisions | From checking to judgment and taste | *"What would we try if trying were nearly free?"* |

---

## 3. Earning Each Zero (Prerequisites & Arrival Signals)

| Next level | Prerequisites | You've arrived when |
| :--- | :--- | :--- |
| **2x** | You write well-defined tasks, test locally, and review diffs. | You trust the agent's diffs for well-defined, simple tasks. |
| **5x** | CI on every agent branch, a preview environment per change, small PRs, several parallel environments, and review based on evidence (test output, screenshots, data). | You can comfortably build three to five things at once and almost nothing gets reverted later. |
| **10x** | Automated evaluation and guardrails (evals, visual regression, performance budgets, contract tests), feature flags and staged rollouts, and written success criteria for product quality. | Most changes merge without anyone reviewing line by line, and your revert rate doesn't climb. |
| **100x** | An experimentation process (flags, cohorts, trusted metrics, thresholds and kill dates set in advance), weekly rather than quarterly decisions, and features killed as a matter of routine. | Experiments hit their preset thresholds and nobody argues about the results. |

**Three signals to track continuously:**
1. **Verification:** Revert rate (*slop meter* — if it rises, drop back a rung and fix checks).
2. **Deciding:** Time from evidence to decision.
3. **Killing:** Share of missed-threshold experiments actually killed on time.

---

## 4. Divide-by-30 Constraint Piles

| Pile | Sounds like | What to do with it |
| :--- | :--- | :--- |
| **Real constraints** | *"Legal has to review it."* *"The migration takes 40 hours to run."* *"Enterprise customers need two weeks' notice."* | This is your actual plan. Start these today, in parallel, before anything is built. |
| **Inherited constraints** | *"We always do a design review first."* *"QA needs a week."* *"That's a sprint's worth of work."* *"The agent said it would take a week."* | Question each one. Many were sized for human-speed work and quietly disappear. |
| **Verification constraints** | *"We wouldn't know if it worked."* *"Nobody could review that much in a day."* | Invest here. This is the real ceiling on how fast you can go. |

---

## 5. Backlog Triage Matrix (Risk × Verification)

| | Easy to verify | Hard to verify |
| :--- | :--- | :--- |
| **Low risk** | **Batch it.** Papercuts, copy edits, accessibility issues, minor performance improvements. Build with agents, gate with automated checks, ship behind flags. No meetings. | **Ship small** to a subset of users, watch, keep or roll back. |
| **High risk** | **Build with agents**, then review the **evidence** (tests, shadow runs, metrics) yourself. | **Real product work:** pricing, core UX, anything people trust you with. Spend your human time here. |

---

## 6. What Actually Stops You at 10x and 100x

| Constraint | Why agents don't fix it | What to do about it |
| :--- | :--- | :--- |
| **Customer attention** | People can only take in so much. Ten times the features isn't worth ten times as much, and is often worth less. | Ship in coherent releases, not a constant stream. Use agents to polish and prune, not just produce. |
| **Decision cadence** | If your org decides quarterly, building faster just means more finished work waiting for approval ("inventory"). | Move decisions closer to the work. Agree cut-off criteria in advance and let experiments decide. |
| **The rest of the company** | Engineering at 10x with support, docs, sales, and legal at 1x just moves the bottleneck down the line. | Bring those functions along. Agents can draft docs, support macros, and enablement with the feature. |
| **Collisions** | Twenty parallel streams on the same surface will step on each other. | Be explicit about ownership and interfaces. Run integration checks constantly, not at the end. |
| **Taste** | Knowing what not to build doesn't get easier. It gets more valuable. | Spend the time you save on the decisions only people can make. |

---

## 7. Ready-to-Use Prompts to Push a Plan

### Prompt A: Rewrite the Roadmap for 10x Cheaper Building
```text
Here's our roadmap for next quarter: [roadmap]. Here's our prioritized backlog: [backlog].

Assume it's now 10x cheaper to build things, but we have the same review capacity, the same amount of user attention and the same decision-making process. Taking that seriously, how would you rewrite the roadmap? What could we try that isn't on it? Divide each estimate by 30. What would have to be true to hit that, sorted into real constraints, inherited constraints and verification gaps? Which decisions are we debating that we should test instead, and what's the cheapest test, with success criteria and kill dates? What would we need to ship safely at this pace? What should we stop doing? Don't water the answer down to fit our current pace.
```

### Prompt B: The 2-Person AI Startup Disruption Test (100x)
```text
If you were a two-person startup starting today with the latest AI tools, going after our product's customers, where would you start, what would you deliberately not build, and what do our users put up with today that you'd get rid of? Which of those could we build ourselves in two weeks, and what would stop us?
```

---

## 8. Templates

### Template A: `IMPOSSIBLE.md` (Repo Frontier Log)
```markdown
# IMPOSSIBLE.md

Tasks our agent attempted and failed to complete reliably. Re-run with stronger prompts, better checks, and newer models—promote solved items to "Now Possible" with the date and what changed.

## Currently Impossible

### [YYYY-MM-DD] <Short task name>
- **Goal & Definition of Done:** <what "good" looks like>
- **Model / Agent / Harness:** <model name, tools, environment>
- **Prompt / Brief Summary:** <link or summary>
- **Context Provided:** <files, docs, sandbox access>
- **Check That Failed:** <exact test/eval/metric/review failure>
- **Diagnosis:** [ ] Vague goal  [ ] Missing check/harness  [ ] Model limit
- **Next Re-run Trigger:** <e.g., next model release or after adding sandbox X>

## Now Possible (Graduated)

### [YYYY-MM-DD] <Short task name> (Previously failed YYYY-MM-DD)
- **What Changed:** <new model, sharper spec, or new automated check>
- **Result:** <verified outcome>
```

### Template B: Build-to-Learn Experiment Card
```markdown
## Experiment: <Name>
- **Hypothesis / Question:** <what we want to learn instead of arguing>
- **Funnel Stage:** [ ] 10 sandbox prototypes  [ ] 1-day dogfood  [ ] 5-user test  [ ] Fake-door/cohort  [ ] Production A/B
- **Blast Radius:** <feature flag name, target cohort, "experimental" label>
- **Upfront Keep Metric (dated YYYY-MM-DD):** <e.g., >=15% of requesters active weekly after 30 days>
- **Default Kill Date:** <YYYY-MM-DD — deleted automatically unless metric is met>
- **Automated Checks Required:** <tests, evals, visual diff, perf budget>
- **Owner of the Kill Decision:** <name>
```
