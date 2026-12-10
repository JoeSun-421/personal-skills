# Research evidence records

For each work, keep enough structure to regenerate the canvas and audit the comparison:

| Field | Meaning |
| --- | --- |
| Identity | Short name, full title, authors/team, canonical URL; resolve homonyms |
| Dates | First publication, inspected revision and retrieval date; source timezone |
| Source depth | Abstract, selected full-text sections, technical appendix, code inspected; no implied full reading |
| Mechanism | What actually changes the system's behavior |
| Control contract | Output syntax → action semantics → controller; sensor/calibration access |
| Trained artifact | Planner weights, motor policy, drafter, code, memory or none |
| Training | Robot-specific SFT / RL sequence; algorithm, advantage estimator, clipping, critic, reward |
| Spatial enhancement | Internal representation/supervision, external tools, memory or controller geometry |
| Harness | Perception, execution, context, skill, recovery and scheduling responsibilities |
| Efficiency | Bottleneck addressed, timing boundary, hardware/context, live versus reconstructed |
| Evidence | Claim + section/table/figure locator + denominator + author/local status |
| Boundary | Mismatched protocols, missing ablations, deployment limits and undisclosed details |
| Research implication | Clearly labeled interpretation or hypothesis, never mixed into the fact |

Keep one maintained comparison record per work; canvas summaries and table rows should agree with it. A successful replay certifies the executed action sequence, not a rewritten chain of thought's observability or causal faithfulness.

Useful minimal counterfactuals for spatial/efficiency claims: same-state branches, same sensors, same controller, same training data and rollout budget, unseen geometry/camera, tool-present versus tool-removed, fixed versus adaptive reasoning, and full episode cost including failures. Use only the controls needed to distinguish the proposed explanation.
