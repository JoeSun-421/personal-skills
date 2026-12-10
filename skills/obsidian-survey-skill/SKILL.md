---
name: obsidian-survey-skill
description: Build evidence-linked research surveys as native Obsidian Canvas mind maps, with grouped taxonomy, source notes, comparisons and falsifiable research directions. Use when the user asks for a literature survey or research landscape in Obsidian, especially a block-structured canvas.
---

# Obsidian research survey

Make the requested research landscape understandable on the canvas itself. Companion notes provide evidence and detail; a folder of summaries or a Mermaid diagram alone does not satisfy a request for an Obsidian canvas.

## Establish the research contract

Infer the goal, seed works, comparison dimensions and language from the request and destination conventions. Ask only for material missing information, while starting independent source discovery. Anchor “recent” to the client date, record a primary time window, and label older lineage sources separately. Check destination AGENTS.md and existing vault settings before writing. Preserve existing notes and settings; use a clearly named new survey folder when working inside a repository.

## Build a primary-source evidence matrix

Resolve ambiguous project names using full title, authors, institution, date and canonical URL. Search the seed works, their references and newer neighbors; prioritize author reports, original papers, lab blogs and code. Roundups are discovery aids, not independent confirmation. A model evaluated by an outside team is not a training report from the model's company.

Inspect methods, algorithm appendices and evaluation definitions before filling classifications. Keep missing details as undisclosed or unverified. For source records use [references/evidence-schema.md](references/evidence-schema.md). Do not copy full reports into the vault unless redistribution is authorized.

For agent/robotics surveys, separate these easily confused axes:

- Model output syntax, action semantics and physical executor. Python may still call EEF+IK.
- Artifact updated: language policy, motor policy, code/skills, memory or drafter.
- Robot-specific SFT, RL and base-model training. Record the advantage estimator, reward granularity, clipping and critic separately; PPO-style clipping does not establish actor-critic PPO.
- Spatial learning versus external geometry. Tool-removal transfer needs a matched information contract; weights cannot recover unobservable calibration or scale.
- Generated-token latency, complete decision latency, tool time, physical motion and feedback. Distinguish live timing, paused simulation and re-timed replay; retain hardware, context, denominator and mean/median definitions.

Mark author-reported facts, local measurements, interpretation, hypotheses and plans distinctly. Never turn an unrun experiment into a result or rank incompatible benchmark numbers.

## Synthesize a canvas-first argument

Choose the main organizing axis that explains the field, then place other requested dimensions in cross-cutting panels. Avoid an unreadable all-to-all graph. Use labeled edges for inheritance, contrast, dependency or proposed transfer; do not imply historical influence without a source.

Each work card should state its mechanism, trained artifact, action/control path, bottleneck, limitation and a link to its evidence note. Order dated work within a branch. Make core requested works easy to find. Connect the user's idea to closest existing approaches and specify which controlled experiment could disprove its proposed advantage.

Use native `.canvas` JSON with stable node/edge IDs, relative vault paths and readable text cards. For a mind map, prefer a central topic branching left and right, unless another layout is requested. Keep small cards to a linked title and one or two short sentences; move detailed axes and numbers into evidence notes. Size cards to content rather than repeating tall rectangles with empty interiors. Add restrained group colors, keep nodes inside their groups, and avoid overlaps. Include an entry note linking the canvas, comparison matrix and source register. Supplementary concept notes should have a short first definition, a concrete example and links back to the works that use them. If vaultcraft tools are available, use their new-vault configuration, relevant note template and final vault check.

## Validate and deliver

When overview titles must remain readable, read [references/native-overview.md](references/native-overview.md). Use one primary taxonomy in the main tree; separate orthogonal training, sensing and efficiency axes into tags or a second map.

Run `python3 scripts/check_canvas.py <vault-directory>` for JSON, links, endpoints, containment and overlap checks. Review the visual at fit-to-screen and reading zoom; structural checks cannot prove text fit or factual correctness. If a renderer is unavailable, state the narrower verification performed. Check Mermaid syntax separately if used. Recheck each key numerical claim's denominator and source locator.

Deliver the editable `.canvas` and vault at the requested destination, with a portable archive when useful. Lead the chat reply with the canvas, not a long literature summary. Do not silently update a formal proposal, launch experiments, operate hardware or publish the survey. On later updates retain stable links and record source revisions and changed conclusions.
