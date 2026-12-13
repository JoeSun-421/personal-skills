#!/usr/bin/env python3
"""Standalone Claude-style academic report builder (bilingual HTML + A4 vector PDF).

Renders Markdown with YAML frontmatter (`title`, `subtitle`, `lang`) into a
self-contained single-file HTML document using `claude_academic.css` and
`template.html`, with:
  - Interactive inline transcript/CoT annotations (`<span class="cot-mark ...">`)
    that automatically render as numbered footnotes in A4 PDF print;
  - Clean external diagram embedding via `<!-- INCLUDE:path/to/diagram.html -->`
    or `<!-- SVG:path/to/diagram.svg -->`;
  - Vector-safe inline & display math (`$...$`, `$$...$$`);
  - Strict zero-tolerance prose hygiene checks against AI clichés and slang;
  - Optional A4 PDF export via Playwright + headless Chromium (`--pdf`).

Usage:
    python3 scripts/build_report.py report_zh.md -o report_zh.html
    python3 scripts/build_report.py report_en.md -o report_en.html --pdf report_en.pdf
"""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import sys
from pathlib import Path

from markdown_it import MarkdownIt

BANNED_ZH = [
    "甚至",
    "竟然",
    "不是",
    "而是",
    "不仅",
    "而且",
    "与其说",
    "不如说",
    "值得注意的是",
    "需要指出的是",
    "总而言之",
    "综上所述",
    "明目张胆",
    "理直气壮",
    "打脸",
    "怀疑人生",
    "刺眼",
    "硬砸",
    "瞎猜",
    "伪公式",
    "免费刹车",
    "死顶",
    "撞停",
    "口不对心",
    "蹭分",
    "兜圈",
    "痛点",
    "赋能",
    "抓手",
    "全链路",
]

BANNED_EN_PATTERNS = [
    (r"\bnot\s+[^,.;\n]{2,40},\s+but\b", "corrective crutch `not X, but Y`"),
    (r"\b(?:In conclusion|To summarize|In summary),", "generic closing transition"),
    (r"\bIt is worth noting\b", "filler transition `It is worth noting`"),
    (
        r"\b(?:delve|tapestry|game-changer|blatantly|shockingly|surprisingly)\b",
        "sensational or AI-cliche word",
    ),
    (r"\beven more strikingly\b", "sensational intensifier"),
]


def tex_to_html(expr: str) -> str:
    """Convert common inline/display LaTeX expressions into vector-safe serif HTML."""
    s = html.escape(expr.strip())
    s = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1/\2)", s)
    s = re.sub(r"\\hat\{\\Delta\}", "&Delta;&#x0302;", s)
    s = re.sub(r"\\hat\{([^{}]+)\}", r"\1&#x0302;", s)
    s = re.sub(r"\\tilde\{([^{}]+)\}", r"\1&#x0303;", s)
    s = re.sub(r"\\bar\{([^{}]+)\}", r"\1&#x0304;", s)
    s = re.sub(
        r"\\mathcal\{([A-Za-z])\}",
        r'<i style="font-style:italic;font-weight:600">\1</i>',
        s,
    )
    s = re.sub(
        r"\\mathbb\{I\}",
        '<strong style="font-style:normal;font-weight:700">1</strong>',
        s,
    )
    s = re.sub(
        r"\\mathbb\{([A-Za-z])\}",
        r'<strong style="font-style:normal;font-weight:600">\1</strong>',
        s,
    )
    replacements = [
        (r"^\circ", "&deg;"),
        (r"^{\circ}", "&deg;"),
        (r"\{", "{"),
        (r"\}", "}"),
        (r"\!\left[", "["),
        (r"\left[", "["),
        (r"\right]", "]"),
        (r"\left(", "("),
        (r"\right)", ")"),
        (r"\land", "&and;"),
        (r"\lor", "&or;"),
        (r"\sum", "&sum;"),
        (r"\prod", "&prod;"),
        (r"\infty", "&infin;"),
        (r"\alpha", "&alpha;"),
        (r"\beta", "&beta;"),
        (r"\gamma", "&gamma;"),
        (r"\delta", "&delta;"),
        (r"\epsilon", "&epsilon;"),
        (r"\varepsilon", "&epsilon;"),
        (r"\theta", "&theta;"),
        (r"\lambda", "&lambda;"),
        (r"\mu", "&mu;"),
        (r"\pi", "&pi;"),
        (r"\sigma", "&sigma;"),
        (r"\tau", "&tau;"),
        (r"\phi", "&phi;"),
        (r"\omega", "&omega;"),
        (r"\Delta", "&Delta;"),
        (r"\Sigma", "&Sigma;"),
        (r"\Omega", "&Omega;"),
        (r"\tan", "tan"),
        (r"\sin", "sin"),
        (r"\cos", "cos"),
        (r"\log", "log"),
        (r"\exp", "exp"),
        (r"\min", "min"),
        (r"\max", "max"),
        (r"\times", "&times;"),
        (r"\cdot", "&middot;"),
        (r"\pm", "&plusmn;"),
        (r"\circ", "&deg;"),
        (r"\,", "&thinsp;"),
        (r"\approx", "&approx;"),
        (r"\neq", "&ne;"),
        (r"\ge", "&ge;"),
        (r"\le", "&le;"),
        (r"\in", "&isin;"),
        (r"\to", "&rarr;"),
        (r"\rightarrow", "&rarr;"),
        (r"\leftarrow", "&larr;"),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    s = re.sub(r"\\text\{([^{}]+)\}", r'<span style="font-style:normal">\1</span>', s)
    for _ in range(3):
        s = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", s)
        s = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"_([A-Za-z0-9])", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([A-Za-z0-9+\-])", r"<sup>\1</sup>", s)
    return s


def audit_prose(md_text: str, lang: str) -> list[str]:
    """Enforce zero-tolerance banned phrasing checks outside quotes, HTML comments, and code."""
    issues: list[str] = []
    in_code = False
    is_zh = lang.lower().startswith("zh")
    for idx, line in enumerate(md_text.splitlines(), 1):
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code or s.startswith(">") or s.startswith("<!--"):
            continue
        if is_zh:
            for w in BANNED_ZH:
                if w in s:
                    issues.append(f"L{idx}: banned Chinese phrase `{w}` in: {s[:80]}")
        else:
            for pat, desc in BANNED_EN_PATTERNS:
                if re.search(pat, s, re.IGNORECASE):
                    issues.append(f"L{idx}: banned English phrase ({desc}) in: {s[:80]}")
    return issues


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
    m = re.match(r"^---\n([\s\S]*?)\n---\n([\s\S]*)$", raw)
    if not m:
        raise ValueError("Markdown source must start with YAML frontmatter (title, subtitle, lang)")
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    if "title" not in meta:
        raise ValueError("Frontmatter missing required key: `title`")
    meta.setdefault("subtitle", "")
    meta.setdefault("lang", "en")
    return meta, m.group(2).strip()


def _extract_attr(attrs: str, name: str) -> str:
    m = re.search(rf'\b{re.escape(name)}="([^"]*)"', attrs)
    if m:
        return m.group(1)
    m = re.search(rf"\b{re.escape(name)}='([^']*)'", attrs)
    return m.group(1) if m else ""


def enhance_cot_annotations(rendered_html: str, lang: str) -> str:
    """Auto-index inline .cot-mark spans and attach interactive inspector + print footnotes."""
    lbl_all = "全部批注" if lang.lower().startswith("zh") else "Show all"
    lbl_one = "单条视图" if lang.lower().startswith("zh") else "Compact"
    span_rx = re.compile(r"<span\b([^>]*)>([\s\S]*?)</span>")

    def upgrade_bq(m: re.Match[str]) -> str:
        attrs, inner = m.group(1), m.group(2)
        if "cot-mark" not in inner:
            return m.group(0)
        notes: list[tuple[int, str, str, str]] = []

        def repl_span(mm: re.Match[str]) -> str:
            span_attrs, text = mm.group(1), mm.group(2)
            cls = _extract_attr(span_attrs, "class")
            classes = cls.split()
            if "cot-mark" not in classes:
                return mm.group(0)
            kind = "good" if "good" in classes else "bad"
            tag = _extract_attr(span_attrs, "data-tag")
            note = _extract_attr(span_attrs, "data-note")
            idx = len(notes) + 1
            notes.append((idx, kind, tag, note))
            return (
                f'<span class="cot-mark {kind}" tabindex="0" data-idx="{idx}" '
                f'data-tag="{tag}" data-note="{note}">{text}'
                f'<sup class="cot-idx">[{idx}]</sup></span>'
            )

        updated = span_rx.sub(repl_span, inner)
        if not notes:
            return m.group(0)

        first_idx, first_kind, first_tag, first_note = notes[0]
        inspector = (
            '<div class="cot-inspector">'
            '<div class="cot-inspector-main">'
            f'<span class="cot-tag {first_kind}">[{first_idx}] {first_tag}</span>'
            f'<span class="cot-text">{first_note}</span>'
            "</div>"
            f'<button type="button" class="cot-toggle-all">{lbl_all}</button>'
            "</div>"
        )
        all_items = "".join(
            f'<div class="cot-note-item">'
            f'<span class="cot-tag {k}">[{i}] {t}</span>'
            f"<span>{n}</span>"
            "</div>"
            for i, k, t, n in notes
        )
        notes_block = (
            '<div class="cot-notes-all">'
            f"{all_items}"
            '<div style="text-align:right;margin-top:0.25rem">'
            f'<button type="button" class="cot-toggle-all cot-collapse-all">{lbl_one}</button>'
            "</div></div>"
        )

        if 'class="' in attrs:
            attrs = re.sub(r'class="([^"]*)"', r'class="\1 cot-annotated"', attrs, count=1)
        else:
            attrs = attrs + ' class="cot-annotated"'

        return f"<blockquote{attrs}>{updated}{inspector}{notes_block}</blockquote>"

    return re.sub(r"<blockquote([^>]*)>([\s\S]*?)</blockquote>", upgrade_bq, rendered_html)


def compile_markdown(body_md: str, lang: str, base_dir: Path) -> str:
    placeholders: dict[str, str] = {}

    def stash(snippet: str) -> str:
        key = f"PHBLOCK{len(placeholders)}ENDPH"
        placeholders[key] = snippet
        return key

    # Inject external HTML/SVG diagrams via <!-- INCLUDE:path --> or <!-- SVG:path -->
    def repl_include(m: re.Match[str]) -> str:
        rel = m.group(1).strip()
        target = (base_dir / rel).resolve()
        if not target.is_file():
            raise FileNotFoundError(f"Included diagram not found: {rel} (resolved: {target})")
        return "\n\n" + stash(target.read_text(encoding="utf-8").strip()) + "\n\n"

    text = re.sub(r"<!--\s*(?:INCLUDE|SVG):([^\s>]+)\s*-->", repl_include, body_md)

    # Protect display math
    def repl_display(m: re.Match[str]) -> str:
        return "\n\n" + stash(f'<div class="math-block">{tex_to_html(m.group(1))}</div>') + "\n\n"

    text = re.sub(r"(?m)^[ \t]*\$\$\s*\n([\s\S]*?)\n[ \t]*\$\$\s*$", repl_display, text)

    # Protect inline math outside code spans/fences
    parts = re.split(r"(```[\s\S]*?```|`[^`\n]+`)", text)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(
            r"(?<!\\)\$([^\$\n]+?)(?<!\\)\$",
            lambda m: stash(f'<span class="math-inline">{tex_to_html(m.group(1))}</span>'),
            parts[i],
        )
    text = "".join(parts)

    md = MarkdownIt("commonmark", {"html": True, "typographer": False}).enable("table")
    rendered = md.render(text)

    for key, val in placeholders.items():
        rendered = rendered.replace(f"<p>{key}</p>", val).replace(key, val)

    # Upgrade standalone images to framed <figure>
    rendered = re.sub(
        r'<p><img src="([^"]+)" alt="([^"]*)"\s*/?></p>',
        r'<figure><img src="\1" alt="\2"><figcaption>\2</figcaption></figure>',
        rendered,
    )
    rendered = rendered.replace("<table>", '<div class="table-wrap"><table>').replace(
        "</table>", "</table></div>"
    )
    rendered = enhance_cot_annotations(rendered, lang)
    return rendered


def render_document(
    src_md: Path,
    out_html: Path,
    template_dir: Path,
    *,
    skip_prose_check: bool = False,
) -> None:
    raw = src_md.read_text(encoding="utf-8")
    meta, body_md = parse_frontmatter(raw)
    lang = meta["lang"]

    if not skip_prose_check:
        issues = audit_prose(body_md, lang)
        if issues:
            msg = "\n".join(issues)
            raise ValueError(f"Prose audit failed for {src_md}:\n{msg}")

    css = (template_dir / "claude_academic.css").read_text(encoding="utf-8")
    tpl = (template_dir / "template.html").read_text(encoding="utf-8")
    body_html = compile_markdown(body_md, lang, src_md.resolve().parent)

    doc = (
        tpl.replace("{{ lang }}", html.escape(lang))
        .replace("{{ title }}", html.escape(meta["title"]))
        .replace("{{ subtitle }}", html.escape(meta["subtitle"]))
        .replace("{{ css }}", css)
        .replace("{{ body }}", body_html)
    )
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding="utf-8")


def resolve_chrome(explicit: Path | None) -> str | None:
    if explicit is not None:
        if not explicit.exists():
            raise FileNotFoundError(f"Chromium binary missing: {explicit}")
        return str(explicit)
    env_bin = os.environ.get("CHROME_BIN")
    if env_bin and Path(env_bin).exists():
        return env_bin
    for name in ("chromium", "chromium-browser", "google-chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None  # Fall back to Playwright's bundled Chromium


def print_pdf(html_path: Path, pdf_path: Path, chrome_bin: Path | None = None) -> None:
    from playwright.sync_api import sync_playwright

    exec_path = resolve_chrome(chrome_bin)
    launch_kwargs: dict[str, object] = {"args": ["--no-sandbox"]}
    if exec_path:
        launch_kwargs["executable_path"] = exec_path

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        page = browser.new_page(viewport={"width": 1240, "height": 1754})
        page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        broken = page.evaluate(
            "() => [...document.images].filter(i => !i.complete || i.naturalWidth === 0).length"
        )
        if broken != 0:
            browser.close()
            raise RuntimeError(f"{broken} broken image(s) in {html_path}")
        page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            prefer_css_page_size=True,
        )
        browser.close()


def main(argv: list[str] | None = None) -> int:
    default_tpl_dir = Path(__file__).resolve().parent.parent
    p = argparse.ArgumentParser(description="Render Claude-style academic Markdown to HTML/PDF.")
    p.add_argument("input", type=Path, help="Input Markdown file with YAML frontmatter.")
    p.add_argument("-o", "--output", type=Path, default=None, help="Output HTML file path.")
    p.add_argument("--pdf", type=Path, default=None, help="Optional A4 PDF output path.")
    p.add_argument(
        "--template-dir",
        type=Path,
        default=default_tpl_dir,
        help="Directory containing claude_academic.css and template.html.",
    )
    p.add_argument(
        "--chrome",
        type=Path,
        default=None,
        help="Optional Chromium executable path (falls back to $CHROME_BIN, PATH, or Playwright).",
    )
    p.add_argument(
        "--skip-prose-check",
        action="store_true",
        help="Skip strict banned-phrase prose audit.",
    )
    args = p.parse_args(argv)

    out_html = args.output or args.input.with_suffix(".html")
    render_document(
        args.input,
        out_html,
        args.template_dir,
        skip_prose_check=args.skip_prose_check,
    )
    print(f"Wrote {out_html}")
    if args.pdf:
        print_pdf(out_html, args.pdf, args.chrome)
        print(f"Wrote {args.pdf}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
