# Gap map templates

## Field map

| Lever | Representative work | Signal that decides when to pull the lever | What it leaves open |
| --- | --- | --- | --- |
| Work per decision, uniform | ... | Episode outcome plus length | ... |
| Work per decision, adaptive | ... | Annotation, trigger, proxy, episode return, or measured step outcome | ... |
| Decisions per episode | ... | Interface design, compiled routines | ... |
| Time per unit of work | ... | Execution window, overlap with acting | ... |

Use one row per lever the cost depends on. Mark the cells you searched and found empty.

## Closest-work card

| Field | Content |
| --- | --- |
| Work | Title, arXiv ID and version read |
| Sees at deployment | Inputs the method has when it runs |
| Outputs | What it decides or emits |
| Supervised by | Labels, rewards or proxies, and where they come from |
| Optimized with | Loss or RL algorithm; credit unit (token, step, episode) |
| Evaluated on | Tasks, budgets, baselines |
| Stated limitation or need | One quoted or paraphrased line, with page |
| What our setting supplies | The missing signal or capability, if any |

## Gap statement

> [Closest work] decides [X] from [signal A] because [B] is unavailable in [its setting] ([page]). In [our setting], [B] is available through [mechanism], so we decide [X] from [B]. We predict [observable change] and would be wrong if [refuting outcome].

## Scoop log

| Date | Query | Source | Hit | Covers our idea? | Action |
| --- | --- | --- | --- | --- | --- |
| YYYY-MM-DD | mechanism phrasing | library, arXiv, web | title and ID | no, partly or yes | cite, differentiate or stop |

## Related-work row

| # | Paper (ID) | Role | Why it is here | Checked claim (page) |
| --- | --- | --- | --- | --- |
| 1 | ... | precedent, baseline, method we build on, cost evidence, or failure mode | one or two sentences tied to the question | number or statement with page |
