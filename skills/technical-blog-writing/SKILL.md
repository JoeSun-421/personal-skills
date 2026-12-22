---
name: technical-blog-writing
description: Turn papers, mathematical methods, empirical audits, and experiments into crisp, high-craft technical reports and interactive single-viewport showcase decks using the bundled `showcase-deck-template` (GPU-composited 3D page-turn animations, sky-blue torn-paper spotlight sheets with peel transitions, Apple Liquid Glass surfaces, 3D extruded floating titles, zero bottom cue bar or right-edge dot rail, dynamic N slides, grounded openings, intuition-before-formula toy examples, strict source verification, and automated readability linting). Use for technical report/blog/deck writing and rewriting, not ordinary chat answers or direct website deployment.
---

# Technical Blog Writing

Write research-grade technical stories and interactive showcase decks that are **both paper-rigorous and genuinely pleasurable to navigate**. Combine the **Anthropic Engineering + Physical Intelligence** backbone (concrete behavior or failure first, visual continuity, restrained authoritative tone, short scannable sections) with **Karpathy's rule** (concrete failure and a hand-computable toy example before abstraction).

Remove redundancy and walls of text while retaining every derivation, causal link, and falsifiable boundary that changes a reader's judgment.

## 1. Choose a Narrative Structure First

Do not force every topic into one flat academic outline. Pick the structure that matches the deliverable before configuring slides (complete skeletons in [templates-and-taste.md](references/templates-and-taste.md)):

- **Template A — Empirical Audit / Case-Study** (e.g., rollout audits, CoT failure taxonomies, controlled ablations): open with one vivid failure or replay clip, show the global distribution, classify failure modes with verbatim slices, run minimal matched controls, state falsifiable next steps.
- **Template B — Research Proposal / Method** (e.g., new objective, allocator, or training recipe): state the concrete cost in ≤150 words, anchor with one end-to-end pipeline diagram, give a 3–5 line hand-computable intuition example *before* the core equation, keep secondary baselines/derivations compact or expandable, and close with a pre-committed falsification table.
- **Template C — Mechanism Review & Transfer** (multi-paper synthesis): define the target interface and bottleneck first, align all methods on one comparison diagram, unpack each paper as a reconstructable recipe, and consolidate target-domain transfer plus falsification at the end. Also read [research-reviews.md](references/research-reviews.md).
- **Template D — Meeting / Lab Note**: start with topic, materials, and actual progress, followed by key discussion, decisions, and open questions; omit missing fields and link derivations instead of copying them.

## 2. Run the Opening Prototype Funnel

For any substantial report or deck, do not commit to the first linear outline. Draft **3–5 brief opening + section-skeleton prototypes** (~120–150 words each) using distinct entry lenses (see [templates-and-taste.md](references/templates-and-taste.md)):

1. **Concrete failure / clip** (a specific observed breakdown with real numbers)
2. **Visual anchor** (one diagram that exposes the exact bottleneck)
3. **Surprising metric tension** (two numbers that should not coexist)
4. **Minimal toy example** (a 5-line scenario readers can trace mentally)
5. **Contrarian diagnosis** (naming why the standard fix targets the wrong lever)

Pick the single sharpest hook and discard the rest before writing the full deck.

## 3. Positive Taste Spec (What "Good" Looks Like)

Rigor alone produces a condensed PDF, not a compelling technical presentation. Enforce both **clarity** and **strict honesty**:

- **One judgment per slide/section, scannable from titles + captions alone.** Reading only the slide titles, figure captions, and key tables should reconstruct the entire argument arc.
- **Intuition before formula.** Before any key equation, state the exact step it solves and give a concrete numerical or physical toy example (3–5 lines). After the equation, explain why each new term appears and define every symbol at first use with consistent indices.
- **Breathing room & scannability.** Avoid 350+ CJK-character (or 150+ English-word) solid prose walls. Break dense lists of baselines, extended algebraic derivations, or verbatim CoT logs into scannable tables, concise callouts, or interactive cards/drawers so every single-viewport slide stays crisp and unclipped.
- **Standalone research abstract (when included).** Establish the capability/observation, name the unresolved question under explicit conditions, state the method or sources, and specify a concrete unit and falsifiable endpoint. Use proposal verbs for unexecuted work; never report anticipated gains as results.
- **Zero AI-slop voice.** Never pose rhetorical questions only to answer them; avoid corrective crutches ("not X, but Y" / "不是……而是……"); cut empty transitions, repeated disclaimers, closing slogans, and meta-commentary about the writing process. Place limitations directly beside the claims they qualify.

Read [editorial-patterns.md](references/editorial-patterns.md) when choosing structural techniques across references (borrow ordering and evidence habits, never copy voice or signature phrasing).

## 4. Evidence, Figures & Visual Presentation

- **Primary sources first.** Verify original papers, fixed versions, and official code. Keep citations beside claims (with section/equation numbers when needed) and separate paper claims from code differences.
- **Figures as arguments.** Tell readers which exact relationship to inspect in a figure *before* drawing conclusions from it. For systems or methods decks, plan an overview diagram, a matched comparison, and a training-to-evaluation link when each answers a distinct question.
- **Clean figure hygiene.** Keep local assets with stable relative paths; crop unrelated text while preserving labels, axes, and legends; honor clean-figure requests by keeping provenance, URLs, and licenses in a separate asset record rather than visible overlays. Never present generative redraws as original figures.
- **Mandatory motion & reduced-motion safety.** Keep the deck's GPU-composited 3D page-turn animations, torn-paper peel transitions, and Liquid Glass surfaces crisp without clipping or scrollbars, and verify graceful degradation under `prefers-reduced-motion`.

Read [math-and-assets.md](references/math-and-assets.md) whenever equations, plots, or local figures are involved.

## 5. Single Mandatory Template (`showcase-deck-template`) & Pre-Flight Gate

Store prose/config, figure assets, and source notes separately using stable relative paths. Building HTML does not authorize automatic publication or live site deployment.

- **Never rebuild HTML/CSS/JS from scratch, and do not substitute flat scrolling/dark-blog layouts.** This skill keeps **one canonical template kit**:
  - **Interactive Liquid Glass PPT-Style Showcase Deck (Zero-Dependency Python 3)** — [assets/showcase-deck-template/README.md](assets/showcase-deck-template/README.md): copy `assets/showcase-deck-template/` into the target directory, edit `deck.config.json`, compile to a standalone offline single-file HTML via `python3 build.py deck.config.json -o dist/index.html` (add `--embed-media` for local videos/posters), and preview with `python3 serve.py --port 4322`.
- **Non-negotiable visual, torn-paper, and dynamic-effect constraints** (must be preserved in every generated deck — do not strip or simplify them away):
  1. **Dynamic 3D page-turn animations on every slide:** preserve GPU-composited 3D directional depth flips on regular slides and **torn-paper peel transitions (`rotateZ` / `rotateY` peel)** on `spotlight` slides in `assets/css/deck.css` and `assets/js/deck.js`, displaying strictly one slide at a time.
  2. **Sky-blue torn-paper spotlight sheets (`spotlight` archetype):** feature key papers, mechanisms, or case studies on white torn-paper cards with jagged top/bottom edges (`.torn-edge--top` / `.torn-edge--bot`) over the sky-blue backdrop with grouped floating pill bars.
  3. **Unified Liquid Glass aesthetic:** retain the sky-to-cream hero gradient, ice-blue data cards, halftone texture (`band_halftone.png`), Apple Liquid Glass translucent surfaces, 3D extruded floating titles, and bundled offline `.woff2` fonts (zero external CDN links).
  4. **Zero bottom cue bar & zero right-edge dot rail/scrollbars:** navigate solely via the minimal topbar `‹ 01/N ›` pager, 2px top progress bar, arbitrary named `group` floating pill bars, keyboard (`←`/`→`/`PageUp`/`PageDown`), wheel/trackpad, and mobile touch swipe.
  5. **Dynamic `N` slides & diverse layout archetypes:** derive slide count `N` strictly from `deck.config.json`'s `scenes[]` (never hardcode a fixed count) and mix layout archetypes (`hero`, `bento`, `benchmarks`, `regimes`, `spotlight`, `audit`, `synthesis`, `timeline_sweep`, `custom`) so consecutive slides never look repetitive.

Before delivering any finished deck, run two checks:

1. **Automated readability & hygiene lint:** when drafting Markdown source notes, run `python3 scripts/check_blog.py <path-to-notes.md>` (bundled with this skill) to catch dense prose walls, missing scan-test headings/captions, cliché patterns, unescaped table math pipes (`|`), and broken local asset paths.
2. **Real rendering & independent read-through:** compile with `python3 build.py deck.config.json -o dist/index.html` and inspect rendered slides on desktop and mobile. Verify: every slide fits inside one viewport with zero scrollbars/overflow, 3D page-turns and torn-paper peel transitions fire cleanly (`.torn-edge` intact), no bottom bar or right dot rail exists, readers can follow problem → intuition → mechanism → evidence, and all claims stay strictly inside evidence.

## 6. Meeting Notes

Start meeting notes with the actual topic, materials, and progress, followed by key discussion, decisions, and open questions. Separate paper claims, group observations, and new proposals. Record owners, deadlines, results, and decisions only when supplied; link to finished decks/reports for full derivations.
