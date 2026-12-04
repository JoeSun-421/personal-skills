#!/usr/bin/env python3
"""
Lightweight pre-flight readability & hygiene linter for technical blog Markdown posts.
Zero external dependencies. Usage:
    python3 scripts/check_blog.py path/to/source.md
"""

import os
import re
import sys
from pathlib import Path


def strip_frontmatter(text: str) -> str:
    return re.sub(r"^---\n[\s\S]*?\n---\n", "", text, count=1)


def is_cjk_dominant(text: str) -> bool:
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin = len(re.findall(r"[A-Za-z]+", text))
    return cjk > latin * 0.6


def check_post(md_path: Path) -> int:
    raw = md_path.read_text(encoding="utf-8")
    body = strip_frontmatter(raw)
    cjk_mode = is_cjk_dominant(body)
    lines = body.splitlines()

    warnings = []
    errors = []

    # 1. Extract H2 headings & figure captions for Scan Test
    h2s = []
    captions = []
    for idx, line in enumerate(lines, 1):
        m_h2 = re.match(r"^##\s+(.+)$", line.strip())
        if m_h2:
            h2s.append((idx, m_h2.group(1).strip()))
        for m_img in re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", line):
            cap, src = m_img.group(1).strip(), m_img.group(2).strip()
            captions.append((idx, cap, src))
            if not re.match(r"^(https?:|data:|#)", src):
                target = (md_path.parent / src).resolve()
                if not target.exists():
                    errors.append(f"L{idx}: Missing local asset `{src}` (resolved: {target})")

    # Also check HTML <video>/<source> src attributes
    for idx, line in enumerate(lines, 1):
        for m_src in re.finditer(r'<(?:video|source|img)\b[^>]*\bsrc="([^"]+)"', line):
            src = m_src.group(1).strip()
            if not re.match(r"^(https?:|data:|#)", src):
                target = (md_path.parent / src).resolve()
                if not target.exists():
                    errors.append(f"L{idx}: Missing local media `{src}`")

    # 2. Check unescaped vertical bars inside inline math inside Markdown tables
    for idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            for m_math in re.finditer(r"(?<!\\)\$([^\$\n]+?)(?<!\\)\$", stripped):
                tex = m_math.group(1)
                if re.search(r"(?<!\\)\|", tex):
                    errors.append(
                        f"L{idx}: Unescaped `|` inside table inline math `${tex}$` — use `\\mid`, `\\lVert`, `\\rVert`."
                    )

    # 3. Check prose paragraph walls (skip code fences, display math, tables, lists, blockquotes, HTML)
    in_code = False
    in_math = False
    in_details = False
    para_lines = []
    para_start = 1

    def flush_para():
        nonlocal para_lines
        if not para_lines:
            return
        joined = " ".join(para_lines).strip()
        # Clean markdown links & inline math for fair length estimation
        plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", joined)
        plain = re.sub(r"\$[^$]+\$", "MATH", plain)
        if cjk_mode:
            cjk_len = len(re.findall(r"[\u4e00-\u9fff]", plain))
            total_chars = len(re.sub(r"\s+", "", plain))
            if cjk_len >= 280 or total_chars >= 420:
                warnings.append(
                    f"L{para_start}: Long prose wall ({total_chars} chars / {cjk_len} CJK). "
                    "Consider splitting, adding a table, or moving secondary details into `<details class=\"deep-dive\">`."
                )
        else:
            words = len(re.findall(r"[A-Za-z0-9]+", plain))
            if words >= 160:
                warnings.append(
                    f"L{para_start}: Long prose wall ({words} words). "
                    "Consider breaking into shorter paragraphs, a table, or `<details class=\"deep-dive\">`."
                )
        para_lines = []

    for idx, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith("```"):
            flush_para()
            in_code = not in_code
            continue
        if in_code:
            continue
        if s == "$$":
            flush_para()
            in_math = not in_math
            continue
        if in_math:
            continue
        if s.startswith("<details"):
            flush_para()
            in_details = True
            continue
        if s.startswith("</details>"):
            in_details = False
            continue
        if in_details:
            continue
        if (
            not s
            or s.startswith("#")
            or s.startswith(">")
            or s.startswith("|")
            or s.startswith("!")
            or s.startswith("<")
            or re.match(r"^\[[^\]]+\]:\s+", s)
            or re.match(r"^[-*+]\s+", s)
            or re.match(r"^\d+\.\s+", s)
        ):
            flush_para()
            continue
        if not para_lines:
            para_start = idx
        para_lines.append(s)
    flush_para()

    # 4. Check AI-slop / banned corrective patterns
    cliche_patterns = [
        (r"不是[^，。；\n]{2,24}[，,]而是", "Corrective crutch `不是...而是...`"),
        (r"\bnot\s+[^,.;\n]{2,32},\s+but\b", "Corrective crutch `not X, but Y`"),
        (r"(?:In conclusion|To summarize|In summary),", "Generic closing transition"),
        (r"(?:总而言之|综上所述)[，,]", "Generic closing transition"),
    ]
    for idx, line in enumerate(lines, 1):
        if line.strip().startswith(">") or line.strip().startswith("```"):
            continue
        for pat, desc in cliche_patterns:
            if re.search(pat, line, re.IGNORECASE):
                warnings.append(f"L{idx}: Style check — {desc}")

    # 5. Summary & Scan Test Output
    display_math_count = len(re.findall(r"(?m)^\s*\$\$", body)) // 2
    print(f"=== Blog Pre-Flight Report: {md_path} ===")
    print(
        f"Language: {'CJK-dominant' if cjk_mode else 'English-dominant'} | "
        f"H2 sections: {len(h2s)} | Figures: {len(captions)} | Display equations: ~{display_math_count}"
    )

    print("\n--- 30-Second Scan Test (H2 + Figure Captions) ---")
    if not h2s:
        warnings.append("No H2 sections found — long posts need claim-bearing H2 landmarks.")
    for idx, h in h2s:
        print(f"  [H2 L{idx}] {h}")
    for idx, cap, src in captions:
        short_cap = (cap[:90] + "...") if len(cap) > 90 else cap
        print(f"  [Fig L{idx}] {short_cap or '(empty alt)'} ({src})")

    print(f"\n--- Errors ({len(errors)}) ---")
    for e in errors:
        print(f"  [ERROR] {e}")

    print(f"\n--- Warnings ({len(warnings)}) ---")
    for w in warnings:
        print(f"  [WARN]  {w}")

    if not errors and not warnings:
        print("\nPASS: Clean on all automated checks.")
    elif not errors:
        print("\nPASS WITH WARNINGS: Review warnings above before publishing.")
    else:
        print("\nFAIL: Fix errors before publishing.")

    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/check_blog.py <path-to-markdown>", file=sys.stderr)
        sys.exit(2)
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(2)
    sys.exit(check_post(path))
