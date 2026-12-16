---
name: technical-blog-writing
description: Turn papers, mathematical methods, empirical audits, and experiments into crisp, high-craft technical blog posts, proposals, reviews, or meeting notes in an Anthropic Engineering + Physical Intelligence editorial style (grounded openings, intuition-before-formula toy examples, 3 genre templates, progressive disclosure, strict source/figure/KaTeX verification, and automated readability linting). Use for article writing and rewriting, not ordinary chat answers or direct website deployment.
---

# Technical Blog Writing

Write research-grade technical blogs that are **both paper-rigorous and genuinely pleasurable to read**. Combine the **Anthropic Engineering + Physical Intelligence** backbone (concrete behavior or failure first, visual continuity, restrained authoritative tone, short scannable sections) with **Karpathy's rule** (concrete failure and a hand-computable toy example before abstraction).

Remove redundancy and walls of text while retaining every derivation, causal link, and falsifiable boundary that changes a reader's judgment.

## 1. Choose a Genre Template First

Do not force every article into one flat academic tone. Pick the template that matches the post's job before outlining (complete skeletons in [templates-and-taste.md](references/templates-and-taste.md)):

- **Template A — Empirical Audit / Case-Study** (e.g., rollout audits, CoT failure taxonomies, controlled ablations): open with one vivid failure or replay clip, show the global distribution, classify failure modes with verbatim slices, run minimal matched controls, state falsifiable next steps.
- **Template B — Research Proposal / Method** (e.g., new objective, allocator, or training recipe): state the concrete cost in ≤150 words, anchor with one end-to-end pipeline diagram, give a 3–5 line hand-computable intuition example *before* the core equation, keep secondary baselines/derivations in collapsible deep-dives, and close with a pre-committed falsification table.
- **Template C — Mechanism Review & Transfer** (multi-paper synthesis): define the target interface and bottleneck first, align all methods on one comparison diagram, unpack each paper as a reconstructable recipe, and consolidate target-domain transfer plus falsification at the end. Also read [research-reviews.md](references/research-reviews.md).
- **Template D — Meeting / Lab Note**: start with topic, materials, and actual progress, followed by key discussion, decisions, and open questions; omit missing fields and link derivations instead of copying them.

## 2. Run the Opening Prototype Funnel

For any substantial blog post, do not commit to the first linear outline. Draft **3–5 brief opening + H2-skeleton prototypes** (~120–150 words each) using distinct entry lenses (see [templates-and-taste.md](references/templates-and-taste.md)):

1. **Concrete failure / clip** (a specific observed breakdown with real numbers)
2. **Visual anchor** (one diagram that exposes the exact bottleneck)
3. **Surprising metric tension** (two numbers that should not coexist)
4. **Minimal toy example** (a 5-line scenario readers can trace mentally)
5. **Contrarian diagnosis** (naming why the standard fix targets the wrong lever)

Pick the single sharpest hook and discard the rest before drafting the full body.

## 3. Positive Taste Spec (What "Good" Looks Like)

Rigor alone produces a condensed PDF, not a great blog. Enforce both **clarity** and **strict honesty**:

- **One judgment per section, scannable from H2 + captions alone.** Reading only the H2 headings, figure captions, and key tables should reconstruct the entire argument arc.
- **Intuition before formula.** Before any key equation, state the exact step it solves and give a concrete numerical or physical toy example (3–5 lines). After the equation, explain why each new term appears and define every symbol at first use with consistent indices.
- **Breathing room & progressive disclosure.** Avoid 350+ CJK-character (or 150+ English-word) solid prose walls. Break dense lists of baselines, extended algebraic derivations, or verbatim CoT logs into scannable tables, concise callouts, or collapsible `<details class="deep-dive">` blocks so the primary narrative stays crisp while full technical detail remains one click away.
- **Standalone research abstract (when included).** Establish the capability/observation, name the unresolved question under explicit conditions, state the method or sources, and specify a concrete unit and falsifiable endpoint. Use proposal verbs for unexecuted work; never report anticipated gains as results.
- **Zero AI-slop voice.** Never pose rhetorical questions only to answer them; avoid corrective crutches ("not X, but Y" / "不是……而是……"); cut empty transitions, repeated disclaimers, closing slogans, and meta-commentary about the writing process. Place limitations directly beside the claims they qualify.
- **Clean attribution.** Naturally separate published results, your own derivations, toy teaching examples, and unexecuted transfer proposals. Resolve shared terms with different meanings before comparing methods.

Read [editorial-patterns.md](references/editorial-patterns.md) when choosing structural techniques across references (borrow ordering and evidence habits, never copy voice or signature phrasing).

## 4. Evidence, Figures & Visual Presentation

- **Primary sources first.** Verify original papers, fixed versions, and official code. Keep citations beside claims (with section/equation numbers when needed) and separate paper claims from code differences.
- **Figures as arguments.** Tell readers which exact relationship to inspect in a figure *before* drawing conclusions from it. For systems or methods posts, plan an overview diagram, a matched comparison, and a training-to-evaluation link when each answers a distinct question.
- **Clean figure hygiene.** Keep local assets with stable relative paths; crop unrelated text while preserving labels, axes, and legends; honor clean-figure requests by keeping provenance, URLs, and licenses in a separate asset record rather than visible overlays. Never present generative redraws as original figures.
- **Theme & motion compatibility.** Ensure figures, tables, callouts, and `<details class="deep-dive">` blocks remain crisp across light, monochrome, and dark (`Paper` / `Ink` / `Nocturne`) themes and degrade cleanly under `prefers-reduced-motion`.

Read [math-and-assets.md](references/math-and-assets.md) whenever equations, plots, or local figures are involved.

## 5. Markdown to Blog, Reusable Templates & Pre-Flight Gate

Store prose, figure assets, and source notes separately using stable relative paths. Writing Markdown does not authorize automatic publication or live site deployment.

- **Never rebuild blog or report HTML/CSS/JS from scratch.** This skill bundles four complementary reusable template kits:
  1. **Multi-page Personal Blog Site (Nocturne / Node.js)** — [assets/blog-template/README.md](assets/blog-template/README.md): `Nocturne` dark default + `Paper` / `Ink` / `Grid` themes, interactive starfield hero, KaTeX 0.19.1 builder, `⌘K` palette, bilingual index, and 6 genre starter files. Scaffold a bilingual post with `node scripts/new-post.cjs --slug <slug> --type <audit|proposal|review>` and compile via `node scripts/build-blogs.cjs`.
  2. **Multi-page Editorial Research Blog (JoeSun / Zero-Dependency Python 3)** — [assets/joesun-blog-template/README.md](assets/joesun-blog-template/README.md): Aetherfield-inspired bright editorial layout (sky-to-cream horizon hero, bundled offline `Radio Canada Big` + `Source Serif Pro` + `Geist Mono` `.woff2` fonts, sawtooth Journal header, `#F6F8FB` cards, `#FFF546` footer, tag filtering, search, sticky TOC, RSS 2.0, and sitemap) configured via `site.config.json`. Copy `posts/_template.md`, compile via `python3 build.py`, and preview with `python3 serve.py`.
  3. **Standalone Claude-Style Academic Report (HTML + A4 PDF)** — [assets/claude-academic-template/README.md](assets/claude-academic-template/README.md): single-document warm-parchment (`#FAF9F5`) Anthropic/Claude Research style with serif/sans contrast, minimalist header (title + English subtitle across both ZH and EN, zero reading-time/tag clutter), pure-text `1. TL;DR`, interactive inline CoT/transcript annotations (`.cot-mark` hover/click inspector + automatic A4 PDF numbered footnotes), restrained all-English animated SVG flowcharts (`data-pv-diagram`, `0px` layout shift, clean print freeze), and a zero-tolerance anti-cliché/anti-slang prose audit. Render via `python3 assets/claude-academic-template/scripts/build_report.py <input.md> -o <out.html> [--pdf <out.pdf>]`.
  4. **Interactive Liquid Glass PPT-Style Showcase Deck (Zero-Dependency Python 3)** — [assets/showcase-deck-template/README.md](assets/showcase-deck-template/README.md): standalone offline single-slide PPT report with GPU-composited 3D page-turn animations on every slide, flexible dynamic slide count (`N` scenes driven by `deck.config.json`), zero bottom cue bar and zero right-edge dot rail/scrollbars (clean topbar `‹ 01/N ›` pager + 2px progress bar + arbitrary named `group` floating pill bars + keyboard/wheel/touch-swipe navigation), Apple Liquid Glass surfaces, 3D extruded floating titles, sky-blue torn-paper spotlight cards, and diverse topic-driven layout archetypes (`hero`, `bento`, `benchmarks`, `regimes`, `spotlight`, `audit`, `synthesis`, `timeline_sweep`, `custom` — keep visual tone and page-turns consistent while varying slide layouts to fit the topic). Configure `deck.config.json`, compile via `python3 build.py`, and preview with `python3 serve.py`.
- **To start a new site, report, or showcase deck**, copy the matching kit from `assets/` into the target repo and follow its README.

Before delivering any finished post or report, run two checks:

1. **Automated readability & hygiene lint:** run `python3 scripts/check_blog.py <path-to-post.md>` (bundled with this skill) to catch dense prose walls, missing scan-test headings/captions, cliché patterns, unescaped table math pipes (`|`), and broken local asset paths. Standalone Claude-style reports additionally enforce `build_report.py`'s strict banned-phrase audit.
2. **Real rendering & independent read-through:** compile with `node scripts/build-blogs.cjs`, `python3 build.py`, or `python3 scripts/build_report.py` and inspect rendered desktop, mobile, and (when exported) A4 PDF pages. Verify: can a reader follow problem → intuition → mechanism → evidence, do figures explain equations, can training signals be traced to parameter updates, and do all claims stay strictly inside evidence?

## 6. Meeting Notes

Start meeting notes with the actual topic, materials, and progress, followed by key discussion, decisions, and open questions. Separate paper claims, group observations, and new proposals. Record owners, deadlines, results, and decisions only when supplied; link to blog posts for full derivations.
