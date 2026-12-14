# Personal Skills

Personal agent skills for workspace organization, research, and technical writing.

| Skill | Purpose | Entry point |
| --- | --- | --- |
| workspace | Create and maintain a workspace root containing projects, papers, isolated environments, experiments, weekly reports, and blog drafts. | [SKILL.md](skills/workspace/SKILL.md) |
| research-idea-scout | Check research questions, closest work, and baselines; design falsifiable experiments and refine proposals using evidence. | [SKILL.md](skills/research-idea-scout/SKILL.md) |
| technical-blog-writing | Turn papers, equations, empirical audits, and experiments into crisp Anthropic+PI-style technical blogs, standalone reports, and interactive product-showcase decks using 3 genre templates, an opening prototype funnel, progressive disclosure, automated readability/source/KaTeX checks, and bundled reusable template kits (`assets/blog-template/` for Nocturne/Node.js multi-page sites, `assets/joesun-blog-template/` for zero-dependency offline Python 3 editorial blog sites, `assets/claude-academic-template/` for standalone Claude-style HTML + A4 PDF reports with interactive CoT annotations and animated SVG pipelines, and `assets/showcase-deck-template/` for standalone offline Apple Liquid Glass single-viewport scroll-resistance product-showcase decks with sky-blue torn-paper video/CoT cards). | [SKILL.md](skills/technical-blog-writing/SKILL.md) |
| research-review-template | Expand a supplied Markdown review into mechanism groups with faithful training recipes, original figures and one final transfer section. | [SKILL.md](skills/research-review-template/SKILL.md) |
| research-gap-map | Find an idea: map a field by the levers it optimizes and the signals its methods decide from, check recent scoops, and state the gap in the closest work's own terms. | [SKILL.md](skills/research-gap-map/SKILL.md) |
| idea-validation-ladder | Validate an idea with the cheapest decisive evidence first, from replaying existing logs to a small pilot, and scale only by agreement. | [SKILL.md](skills/idea-validation-ladder/SKILL.md) |
| ambitious-agent-scoping | Reframe conservative plans and estimates for 10x–100x validated production with AI agents using Divide-by-30 audits, validation gates, kill criteria, and IMPOSSIBLE.md. | [SKILL.md](skills/ambitious-agent-scoping/SKILL.md) |
| obsidian-survey-skill | Build evidence-linked literature surveys as native Obsidian Canvas mind maps, with compact grouped taxonomy, readable overview titles, source notes and validation. | [SKILL.md](skills/obsidian-survey-skill/SKILL.md) |
| rua-cot-audit | Run bias-free, 100% full-corpus Bad Pattern audits on Robot-Use Agent (RUA) & embodied VLM CoT trajectories (wins + failures) with within-task matched cluster-bootstrap CIs, >=20-hit verbatim precision adjudication (>=80%), dirty-win SFT filtering, deterministic pre-execution guardrails, `verify.sh` contracts, and the autonomous `pi-goal-x` RPC recipe. | [SKILL.md](skills/rua-cot-audit/SKILL.md) |

## One-prompt installation for Agent

Copy the following prompt into Agent, or another agent that supports directory-based `SKILL.md` skills and can download and write local files:

```text
Install all skills from https://github.com/JoeSun-421/personal-skills into this agent's supported user-level skills directory.

1. Determine the correct skills directory from this agent's local documentation or configuration. Use an existing explicit user preference if available. If the destination cannot be determined, ask me for it rather than guessing an agent-specific path.
2. Download or clone the repository's default branch into a temporary staging directory, using existing GitHub authentication if needed. If access is denied, stop and explain how I can authorize access; never request that I paste a password, token, or private key into chat.
3. Inspect README.md and discover each direct subdirectory of skills/ that contains SKILL.md. The current skills are workspace, research-idea-scout, technical-blog-writing, research-review-template, research-gap-map, idea-validation-ladder, ambitious-agent-scoping, obsidian-survey-skill, and rua-cot-audit.
4. Install each complete skill directory, including its references/, scripts/, assets/, and agents/ files, directly under the supported skills directory. Do not install the repository root or introduce an extra skills/ nesting level. Preserve the published instructions and relative paths.
5. If a skill already exists, leave identical copies in place. Before replacing a differing copy, preserve it in a timestamped backup outside the discovery directory and report the backup location. Leave unrelated skills unchanged.
6. Verify that every installed skill has valid name and description frontmatter, that its name matches its directory, and that all bundled relative file references resolve. Use the agent's existing skill validator if available.
7. Refresh skill discovery using the agent's documented mechanism if available. Report the installed names, absolute paths, source commit when available, and verification results. Distinguish files installed successfully from skills actually discovered by the agent; explain any reload or restart still required.

Complete the download, installation, and verification within the permissions already available. Do not modify unrelated agent settings or publish anything.
```

Example requests:

```text
Use $workspace to create a new workspace root at my chosen location, keeping projects, papers, isolated environments, models, data, runs, weekly reports, and blog drafts inside it.

Use $research-idea-scout to assess this research question against the closest work and design the smallest fair experiment that could refute the hypothesis.

Use $workspace to draft this week's research report from the workspace's actual papers, code changes, and experiment records, separating completed results from plans.

Use $technical-blog-writing to turn these notes and verified results into a clear blog draft with checked sources, figures, and equations.

Use $research-gap-map to map how the field cuts this cost, check the last three months for scoops, and write a gap statement against the closest work.

Use $idea-validation-ladder to validate this idea from my existing logs upward and stop at a small pilot; ask me before any longer run.

Use $ambitious-agent-scoping to audit this roadmap with Divide by 30, identify verification and decision bottlenecks, and define upfront keep/kill criteria.

Use $obsidian-survey-skill to survey this research area in my Obsidian vault as a compact English Canvas mind map, with source-linked work cards, a clear taxonomy and readable titles at Zoom to fit.
```

```text
Use $research-review-template to expand my annotated Markdown into 6–8 source-checked papers in 3–4 mechanism classes, retaining my required papers and consolidating transfer at the end.

Use $rua-cot-audit to scan all trajectories (wins and failures), separate true failure/safety Bad Patterns from task-confounded noise via within-task matched CIs and >=20-hit verbatim adjudication, filter dirty wins, and output deterministic guardrails plus verify.sh.
```
