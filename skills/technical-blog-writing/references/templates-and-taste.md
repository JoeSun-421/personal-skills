# Genre Templates, Opening Funnel & Positive Taste Spec

Use this reference alongside [SKILL.md](../SKILL.md) to match article structure to the post's job, generate sharper openings, and keep prose both rigorous and readable.

---

## 1. Opening Prototype Funnel (3–5 Lenses)

Before writing a full post, draft 3–5 short prototypes (120–150 words + H2 outline) using different entry lenses, then pick the single strongest one:

| Lens | What the first 120 words do | Best fit |
| :--- | :--- | :--- |
| **1. Concrete failure / clip** | Open on one observed breakdown with exact numbers or a replay clip, then ask what caused it. | Empirical audits, debugging posts |
| **2. Visual anchor** | Open with 3 crisp sentences that point directly into one high-clarity overview figure. | Architecture / method proposals |
| **3. Surprising metric tension** | Put two real numbers side-by-side that expose an overlooked tradeoff (e.g., 74.4% success vs. 4.3s/step). | Efficiency, RL, systems posts |
| **4. Minimal toy example** | Walk through a 5-line scenario a reader can compute in their head before naming the general framework. | Algorithms, derivations, estimators |
| **5. Contrarian diagnosis** | Name the default approach in 2 sentences, show the exact mechanism it breaks, then state your alternative. | Proposals, mechanism reviews |

---

## 2. Three Genre Skeletons

### Template A: Empirical Audit / Case-Study
*Use for: simulation/eval audits, CoT error analyses, diagnostic ablations.*

```markdown
# <Concrete, claim-bearing title>

## <Opening hook: 1 vivid failure or surprising headline number>
- 2–3 short paragraphs grounding the exact task, model revision, and evaluation boundary.
- Embed 1 headline chart or replay video showing the contrast immediately.

## <Global picture: what happened across N episodes>
- Headline summary table (metrics, sample size, cost boundary).
- Tell the reader which column or curve to inspect first.

## <Failure taxonomy: 3–4 concrete failure modes>
### <Mode 1 — crisp diagnostic name>
- 1 sentence defining the failure + prevalence (e.g., 14/40 episodes).
- Short excerpt / visual slice proving it happened.
- `<details class="deep-dive">` for full verbatim trace or extra cases.

## <Controlled ablation: what actually moves the needle>
- Matched control setup (exact variable changed, everything else fixed).
- Before/after comparison table or paired visual.

## <Limits & next falsifiable test>
- Explicitly state what this sample cannot prove and the exact test that would settle it.
```

### Template B: Research Proposal / Method
*Use for: new algorithms, training recipes, estimators, or system designs.*

```markdown
# <Clear title naming the core lever>

## <Abstract / Problem in one sharp frame>
- 1 concise paragraph (≤220 CJK chars or ≤130 words) stating: capability, unresolved gap under explicit conditions, proposed mechanism, concrete unit & falsifiable endpoint. Use proposal verbs for unexecuted work.

## <Why the default approach breaks>
- Concrete cost + real numbers from published baseline or preliminary audit.
- Name the exact mechanism failure (2 short paragraphs max).

## <Core idea in one diagram & one toy example>
- Overview pipeline figure explaining inputs, decisions, and feedback boundary.
- **Toy example (3–5 lines):** walk one concrete decision through by hand so the reader sees why the lever works *before* any equation appears.

## <Formal mechanism & estimator>
- Explain what step the equation solves → display equation → explain every new term.
- Tuck secondary proofs or variance derivations inside `<details class="deep-dive">`.

## <Training / system recipe>
- Keep each stage to 1–2 short paragraphs with explicit frozen vs. updated parameters.

## <Verification & falsification criteria>
- Compact comparison of key baselines (put exhaustive 10-baseline catalog in a table or `<details class="deep-dive">`).
- **Pre-committed falsification table:**

| Hypothesis | Condition that falsifies it |
| :--- | :--- |
| ... | ... |
```

### Template C: Mechanism Review & Transfer
*Use for: multi-paper technical reviews organized around a concrete target bottleneck.*

```markdown
# <Target problem + mechanism focus>

## <Target interface & bottleneck>
- State the exact decision interface, cost boundary, and what counts as transferable.
- Overview comparison diagram aligning all selected mechanism classes on the same observation/feedback boundary.

## <Mechanism Class 1: e.g., Pre-decode budget allocation>
### <Paper Name — exact core lever>
*<Year · Venue/arXiv · Code status>*
- **Problem:** 2–3 sentences.
- **Mechanism & training recipe:** traceable chain + only equations that clarify an update or gate.
- **Evidence & boundary:** reported numbers within original scope + failure modes.

## <Mechanism Class 2: ...>

## <Transfer to <target domain> & decisive experiment>
- Consolidate target-domain transfer here (if requested at the end).
- For each transferred lever: what assumption changes + what result would falsify the transfer.
```

---

## 3. Progressive Disclosure & Visual Rhythm Patterns

Your blog stylesheet (`blog.css`) natively supports crisp progressive disclosure and editorial callouts. Use them to keep main prose airy without deleting technical depth:

### Collapsible Deep-Dive Drawer
Use for full baseline lists, extended derivations, hyperparameter tables, or verbatim CoT traces:

```html
<details class="deep-dive">
  <summary>完整基线清单与对照目的（10 个 Baseline）</summary>
  <div class="deep-dive-body">
    ...tables, derivations, or verbatim logs...
  </div>
</details>
```

### Editorial Takeaway / Boundary Callout
Use sparingly (at most 1 per major section) to anchor a key judgment or explicit scope boundary:

```markdown
> **关键判断。** 均匀 length penalty 奖励的是更短的成功，却分辨不出哪一轮推理改变了物理结果；损失往往集中在训练罕见状态与异常恢复阶段。
```

---

## 4. Positive Taste Spec: Before vs. After

### Density & Scannability Rules
1. **Paragraph ceiling:** aim for 120–260 CJK characters (60–120 English words) per paragraph. If a paragraph exceeds ~350 CJK characters or ~150 English words, split by logical step or convert lists of 4+ items into a compact table or `<details class="deep-dive">`.
2. **H2 + Caption Scan Test:** copy out only the `# / ##` headings and figure captions. If a reader cannot tell what the problem is, what your lever is, and how you test it, rewrite the headings to carry claims (e.g., use *"均匀压缩为什么会误伤关键决策点"* instead of *"背景"*).
3. **Intuition-before-symbol:** never drop a multi-term equation cold. Give 1 concrete mental trace first (e.g., *"Suppose step 4 is grasping a tilted bowl where skipping thought drops success from 0.72 to 0.15, while step 9 is a straight lift where both succeed at 0.95..."*).

### Concrete Rewrite Example (Turning a 10-Baseline Prose Wall into Scannable Precision)

**Before (dense 320-char wall — hard to scan, hides why each baseline matters):**
> 每个 baseline 的选择标准是：它一旦追平 allocator，结论的某一部分就不再成立。包括固定档位；PEAR-Fast；按 allocator 自身思考比例随机分配，用来检验"在哪里想"是否重要；事件触发规则……；uncertainty gate……；StreamStop……；RACE……；TAB……；ERVLA……；以及 oracle……

**After (crisp main claim + structured table or deep-dive — zero facts lost, 5× faster to parse):**
> 每个 baseline 对应一条独立证伪线：只要它追平 allocator，对应主张即告失效。核心对照组如下（完整 10 项配置见下方展开）：
>
> | 对照组 | 代表方法 | 若追平 allocator，证伪哪条主张 |
> | :--- | :--- | :--- |
> | 均匀压缩 | PEAR-Fast | 逐点分配优于全局 length penalty |
> | 同预算随机分配 | Matched-rate random | “在哪里想”比“想多少”更重要 |
> | 代理标签 / 轨迹级 RL | RACE / TAB | 执行结果标签与同状态 baseline 必要 |
> | 测试期上限 | Fork Oracle | 可预测性与策略优化还有多少剩余空间 |
