# Claude-Style Academic Research Report Template (`claude-academic-template`)

A reusable, zero-clutter single-document editorial HTML + A4 vector PDF kit inspired by Anthropic / Claude Research publications. Use this kit for **standalone empirical audits, CoT/trace analyses, technical proposals, and bilingual research reports** (use `../blog-template/` when publishing to a full multi-page personal blog site).

## Design Specification

- **Palette**: Warm parchment background (`#FAF9F5`), pure white cards (`#FFFFFF`), hairline borders (`#E8E4DA`), deep charcoal ink (`#191918`), muted terracotta accent (`#C96442`), and sage green (`#3B6E63`) for positive contrast.
- **Typography**: Editorial serif display (`Source Serif 4` / `Noto Serif CJK SC`) paired with crisp proportional sans body (`IBM Plex Sans` / `Noto Sans CJK SC`) and monospace (`IBM Plex Mono`), with deliberate `400` vs. `600` weight contrast.
- **Minimalist Header**: Title + English academic subtitle (shared across both Chinese and English versions) + hairline divider. Zero reading-time badges, tag chips, or sidebar clutter.
- **Editorial Tone Contract**:
  - `1. TL;DR` is pure prose only (no bullet lists, callouts, or tables).
  - Calm, objective academic phrasing (`我们发现` / `实验表明` / `数据显示` / `如下`; `We observe` / `Experiments demonstrate` / `Empirical data indicate`).
  - Built-in zero-tolerance prose audit blocks AI clichés (`甚至`, `竟然`, `不是`, `而是`, `不仅`, `而且`, `not X, but Y`, `In conclusion,`, `delve`, `game-changer`) and informal slang (`瞎猜`, `伪公式`, `死顶`, `撞停`, `口不对心`, etc.).
- **Dynamic Inline CoT / Transcript Annotations**:
  - Wrap verbatim spans inside any `<blockquote>` with:
    `<span class="cot-mark bad" data-tag="Short Label" data-note="Concise diagnosis.">quoted span</span>` (use `good` instead of `bad` for positive reference patterns).
  - `scripts/build_report.py` automatically injects `[1] [2]` superscripts, a hover/click interactive bottom inspector strip, a `Show all` / `全部批注` toggle, and automatic full numbered footnotes under `@media print`.
- **Restrained All-English Animated SVG Flowcharts**:
  - Wrap your `<svg class="pv-svg">` inside `<div class="pv-diagram-wrap" data-pv-diagram data-note-all="..." data-note-<group>="...">` with `.diagram-toolbar` tabs and `.pv-node` / `.pv-edge` (`data-groups="..."`).
  - Use subtle `stroke-dashoffset` flow lines and `<animateMotion>` dots with **negative `begin` offsets** (e.g., `begin="-0.2s"`) so dots start in flight without resting at `(0, 0)`.
  - Stack `.diagram-toolbar` vertically to guarantee `0px` layout shift across tabs; animations automatically freeze cleanly under `@media print` and `prefers-reduced-motion`.
- **A4 Print / PDF Output**: Native `@page` A4 margins, bottom page counter, booktabs tables, `break-inside: avoid` on quotes/figures/equations/stage cards, and full vector SVG preservation.

## Files

- `claude_academic.css` — Master screen + A4 print stylesheet
- `template.html` — Zero-dependency HTML shell + generic diagram filter & CoT inspector JS
- `scripts/build_report.py` — Standalone Markdown → HTML (+ optional A4 PDF) builder with prose audit
- `examples/sample_zh.md`, `examples/sample_en.md`, `examples/sample_pipeline.html` — Ready-to-copy bilingual starters

## Quick Start

Requires Python 3.10+ and `markdown-it-py` (plus `playwright` + Chromium only when exporting `--pdf`):

```bash
# 1. Build Chinese HTML report
python3 scripts/build_report.py examples/sample_zh.md -o /tmp/sample_zh.html

# 2. Build English HTML + print-audited A4 PDF
python3 scripts/build_report.py examples/sample_en.md -o /tmp/sample_en.html --pdf /tmp/sample_en.pdf

# Optional: point to a custom local Chromium binary
python3 scripts/build_report.py report_en.md -o report_en.html --pdf report_en.pdf --chrome /path/to/chrome
```

## Reusable Markup Patterns

1. **External SVG / interactive diagram slot** (resolved relative to the Markdown file):
   ```markdown
   <figure>
   <!-- INCLUDE:diagrams/pipeline.html -->
   <figcaption><strong>Figure 1 · Pipeline Overview.</strong> Caption text.</figcaption>
   </figure>
   ```
2. **Positive vs. negative verbatim CoT card**:
   - Negative (default terracotta left border): standard Markdown `>` quote containing `<span class="cot-mark bad" ...>`.
   - Positive (sage left border): `<blockquote class="positive"><p>...</p><span class="quote-meta">...</span></blockquote>` containing `<span class="cot-mark good" ...>`.
3. **Stage cards**: `<div class="stage-list"><div class="stage-card"><div class="stage-head"><span class="stage-tag">Stage 1</span><span class="stage-title">...</span></div><p>...</p></div></div>`.
4. **Side-by-side image pair**: `<figure class="photo-pair"><div class="pair-grid"><div class="pair-cell"><img src="..." alt="..."><div class="pair-label">...</div></div>...</div><figcaption>...</figcaption></figure>`.
