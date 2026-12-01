---
name: research-gap-map
description: "Find a research idea by mapping a field along the levers it optimizes and the signals its methods decide from, checking for scoops in recent months, and stating what is still undone in the closest work's own terms. Use when choosing a direction, positioning a proposal against near neighbors, or cutting related work to a short list where every paper has a reason to be there. Pair with $research-idea-scout for baselines and experiment design and with $idea-validation-ladder for cheap validation."
---

# Research Gap Map

Turn a broad interest into one defensible idea: a measurable cost or failure, a map of how the field attacks it, a gap that the closest work itself concedes, and a reason your setting can fill that gap now. Write the map and the gap statement before any training or large run. Use the user's language for discussion and English for files that live in a repository.

## 1. Pin the cost or failure

State who pays what, under which conditions, in numbers: tokens per decision, calls per episode, latency per step, success at a budget, error in centimetres. Prefer a number you measured or can recount from existing logs over a number quoted from a paper. When the user's own data contradicts a document, the data wins and the document gets fixed.

## 2. Build the map

Draw one table before reading deeply. Rows are the levers a method can pull to change the cost, for example work per decision, decisions per episode and time per unit of work. Columns are the signal each method uses to decide when to pull the lever: annotation, heuristic trigger, proxy agreement or likelihood, episode-level reward, uncertainty, or the measured outcome of the step. Put representative works in the cells. [gap-map-template.md](references/gap-map-template.md) has the table and the other templates.

Empty or thin cells are candidate gaps. A cell counts as empty only after you searched for it with mechanism words rather than your own coined term.

## 3. Read the closest work for what it cannot do

Pick the two or three works nearest by mechanism, not by name or benchmark. For each, read the method, assumptions and limitations, and write one line on what it needs but does not have. The strongest gap statement uses that need: a router trained from episode-level returns because its tasks offer no per-step label leaves an opening for any setting that can produce per-step labels.

Compare along what the method sees at deployment, what it outputs, what supervises it, how it is optimized and what it was evaluated on. A shared name or dataset is not a shared mechanism.

## 4. Check for scoops

On top of any curated library, search the last one to three months with three to five phrasings of the mechanism, the cost and the setting. Fetch the abstract or first page of every hit that could cover the idea, and record date, queries and hits in the scoop log. Watch for terminology collisions: if a recent paper already uses your name for a quantity, cite it and say what differs.

## 5. Say what your setting uniquely provides

A good gap pairs a missing signal or capability with something your setting supplies: exact state resets in a simulator, privileged ground truth used only for supervision, a verifier, a cheap teacher, or a hardware budget that forces a small model. Write the idea as: the closest work does X from signal A because B is unavailable; in our setting B is available, so we do X from B and predict Y. Then list what the combination adds over each neighbor taken alone.

Treat inherited design choices as variables. If the measured failure comes from the interface, the data format or the evaluation protocol, changing that choice can be part of the idea. Write down why the alternative still serves the user's goal.

## 6. Curate a short related-work list

Keep only works that bear on the decision, usually 15 to 20. Give each a role (direct precedent, baseline, method we build on, cost evidence, failure mode to guard against), one line of mechanism, one or two sentences on why it is here, and one checked claim with a page or section. Method references that are not about the question, such as an optimizer or a benchmark, belong in the proposal and do not count toward the list. Archive the rest with an index line instead of deleting it.

## 7. Pressure-test before committing

Write three ways the idea could already exist or be worthless, and the evidence that would show each. Ask whether a simpler baseline could produce the same gain at equal cost. If the idea survives, hand it to $research-idea-scout for baselines and pre-registered criteria and to $idea-validation-ladder for the cheapest decisive evidence.

## Pitfalls

- Citing a claim from secondary notes when the PDF is available; verify the page and the number.
- Trusting an index whose IDs, titles or numbers drifted from the sources.
- Letting the related-work list grow to cover the field instead of the question.
- Coined labels standing in for the mechanism.
- Keeping an inherited interface or protocol after the data shows it causes the failure.
