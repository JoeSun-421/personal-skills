#!/usr/bin/env python3
"""Zero-dependency static site generator for JoeSun's Editorial Blog Template.

Reads `site.config.json`, `posts/*.md`, and `assets/` -> generates a complete,
offline-first, responsive static site inside `dist/`.

Usage:
    python3 build.py
"""
from __future__ import annotations

import datetime
import html
import json
import math
import re
import shutil
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "site.config.json"
POSTS_DIR = ROOT / "posts"
ASSETS_DIR = ROOT / "assets"
DIST_DIR = ROOT / "dist"


# ---------------------------------------------------------------------------
# Frontmatter & Bilingual Reading Time
# ---------------------------------------------------------------------------
def parse_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    m = re.match(r"^---\s*\n([\s\S]*?)\n---\s*\n([\s\S]*)$", raw)
    if not m:
        return {}, raw
    meta_block, body = m.group(1), m.group(2)
    meta: dict[str, Any] = {}
    for line in meta_block.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            try:
                meta[k] = json.loads(v)
            except Exception:
                inner = v[1:-1].strip()
                meta[k] = [x.strip().strip("\"'") for x in inner.split(",") if x.strip()]
        elif v.lower() in ("true", "false"):
            meta[k] = v.lower() == "true"
        elif (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            meta[k] = v[1:-1]
        else:
            meta[k] = v
    return meta, body.strip()


def estimate_reading_minutes(md_text: str) -> int:
    clean = re.sub(r"```[\s\S]*?```", " ", md_text)
    clean = re.sub(r"[#>*`|_\[\]()\-]", " ", clean)
    cjk = len(re.findall(r"[\u4e00-\u9fff]", clean))
    latin = len(re.findall(r"[A-Za-z0-9]+", clean))
    mins = (cjk / 340.0) + (latin / 220.0)
    return max(1, int(math.ceil(mins)))


def format_date_human(iso_date: str) -> str:
    try:
        dt = datetime.date.fromisoformat(iso_date)
        return dt.strftime("%b %d, %Y")
    except Exception:
        return iso_date


def format_date_rfc822(iso_date: str) -> str:
    try:
        dt = datetime.datetime.fromisoformat(iso_date).replace(tzinfo=datetime.timezone.utc)
        return dt.strftime("%a, %d %b %Y 00:00:00 +0000")
    except Exception:
        return "Mon, 14 Dec 2026 00:00:00 +0000"


# ---------------------------------------------------------------------------
# Clean Zero-Dependency Markdown -> HTML Renderer (with TOC & Callouts)
# ---------------------------------------------------------------------------
def slugify_heading(text: str, seen: dict[str, int]) -> str:
    plain = re.sub(r"`([^`]+)`", r"\1", text)
    plain = re.sub(r"\*\*([^*]+)\*\*", r"\1", plain)
    plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", plain)
    slug = re.sub(r"[^\w\u4e00-\u9fff\- ]+", "", plain).strip().lower()
    slug = re.sub(r"\s+", "-", slug) or "section"
    cnt = seen.get(slug, 0)
    seen[slug] = cnt + 1
    return slug if cnt == 0 else f"{slug}-{cnt}"


def render_inline(text: str, prefix: str = "") -> str:
    # 1. Extract inline code spans first so formatting inside code is untouched
    code_slots: list[str] = []

    def stash_code(m: re.Match[str]) -> str:
        code_slots.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(code_slots) - 1}\x00"

    s = re.sub(r"`([^`\n]+)`", stash_code, text)
    s = html.escape(s)

    # 2. Markdown links [label](href)
    def repl_link(m: re.Match[str]) -> str:
        label, href = m.group(1), m.group(2)
        if not href.startswith(("http://", "https://", "mailto:", "#", "/")):
            href = prefix + href
        ext = ' target="_blank" rel="noopener noreferrer"' if href.startswith(("http://", "https://")) else ""
        return f'<a href="{href}"{ext}>{label}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", repl_link, s)

    # 3. Bold & italic
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", s)

    # 4. Restore inline code spans
    for idx, code_html in enumerate(code_slots):
        s = s.replace(f"\x00CODE{idx}\x00", code_html)
    return s


def is_table_sep(line: str) -> bool:
    s = line.strip()
    if "|" not in s:
        return False
    cells = [c.strip() for c in s.strip("|").split("|")]
    return bool(cells) and all(re.match(r"^:?-{2,}:?$", c) for c in cells)


def parse_table_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render_markdown(md_text: str, prefix: str = "../") -> tuple[str, list[dict[str, Any]]]:
    lines = md_text.splitlines()
    n = len(lines)
    i = 0
    out: list[str] = []
    toc: list[dict[str, Any]] = []
    seen_slugs: dict[str, int] = {}

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip() or "text"
            i += 1
            code_lines: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            code_escaped = html.escape("\n".join(code_lines))
            out.append(
                '<div class="code-block">'
                '<div class="code-block__header">'
                f'<span>{html.escape(lang)}</span>'
                '<button class="code-block__copy" type="button" data-copy-code>Copy</button>'
                "</div>"
                f"<pre><code>{code_escaped}</code></pre>"
                "</div>"
            )
            continue

        # Horizontal rule
        if re.match(r"^([-*_])\1{2,}$", stripped):
            out.append("<hr>")
            i += 1
            continue

        # Headings (## and ###; h1 is reserved for page title)
        hm = re.match(r"^(#{2,4})\s+(.*)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            raw_title = hm.group(2).strip()
            hid = slugify_heading(raw_title, seen_slugs)
            if lvl in (2, 3):
                toc.append({"level": lvl, "id": hid, "text": re.sub(r"[`*]", "", raw_title)})
            out.append(f'<h{lvl} id="{hid}">{render_inline(raw_title, prefix)}</h{lvl}>')
            i += 1
            continue

        # Standalone figure image: ![caption](src)
        im = re.match(r"^!\[([^\]]*)\]\(([^)\s]+)\)$", stripped)
        if im:
            alt, src = im.group(1), im.group(2)
            if not src.startswith(("http://", "https://", "data:", "/")):
                src = prefix + src
            cap = f"<figcaption>{html.escape(alt)}</figcaption>" if alt else ""
            out.append(f'<figure><img src="{html.escape(src)}" alt="{html.escape(alt)}" loading="lazy">{cap}</figure>')
            i += 1
            continue

        # GFM Table
        if "|" in stripped and i + 1 < n and is_table_sep(lines[i + 1]):
            headers = parse_table_row(lines[i])
            seps = parse_table_row(lines[i + 1])
            aligns: list[str] = []
            for sep in seps:
                if sep.startswith(":") and sep.endswith(":"):
                    aligns.append(' style="text-align:center"')
                elif sep.endswith(":"):
                    aligns.append(' style="text-align:right"')
                else:
                    aligns.append("")
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(parse_table_row(lines[i]))
                i += 1
            th_html = "".join(
                f"<th{aligns[idx] if idx < len(aligns) else ''}>{render_inline(cell, prefix)}</th>"
                for idx, cell in enumerate(headers)
            )
            body_html = ""
            for row in rows:
                tds = "".join(
                    f"<td{aligns[idx] if idx < len(aligns) else ''}>{render_inline(cell, prefix)}</td>"
                    for idx, cell in enumerate(row)
                )
                body_html += f"<tr>{tds}</tr>"
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead>'
                f"<tbody>{body_html}</tbody></table></div>"
            )
            continue

        # Callout or Blockquote
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            cm = re.match(r"^\[!(NOTE|IMPORTANT|WARNING|TIP)\]\s*$", q_lines[0], re.I) if q_lines else None
            if cm:
                kind = cm.group(1).lower()
                label = cm.group(1).upper()
                body_txt = " ".join(l for l in q_lines[1:] if l.strip())
                out.append(
                    f'<aside class="callout callout--{kind}" role="note">'
                    f'<div class="callout__title">{label}</div>'
                    f"<p>{render_inline(body_txt, prefix)}</p>"
                    "</aside>"
                )
            else:
                paras = [p.strip() for p in "\n".join(q_lines).split("\n\n") if p.strip()]
                inner = "".join(f"<p>{render_inline(p.replace(chr(10), ' '), prefix)}</p>" for p in paras)
                out.append(f"<blockquote>{inner}</blockquote>")
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^[-*]\s+", lines[i].strip()):
                items.append(re.sub(r"^[-*]\s+", "", lines[i].strip()))
                i += 1
            li_html = "".join(f"<li>{render_inline(it, prefix)}</li>" for it in items)
            out.append(f"<ul>{li_html}</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip()))
                i += 1
            li_html = "".join(f"<li>{render_inline(it, prefix)}</li>" for it in items)
            out.append(f"<ol>{li_html}</ol>")
            continue

        # Paragraph
        p_lines: list[str] = []
        while i < n:
            cur = lines[i].strip()
            if (
                not cur
                or cur.startswith(("```", "#", ">"))
                or re.match(r"^[-*]\s+", cur)
                or re.match(r"^\d+\.\s+", cur)
                or re.match(r"^([-*_])\1{2,}$", cur)
                or (("|" in cur) and i + 1 < n and is_table_sep(lines[i + 1]))
            ):
                break
            p_lines.append(cur)
            i += 1
        out.append(f"<p>{render_inline(' '.join(p_lines), prefix)}</p>")

    return "\n".join(out), toc


# ---------------------------------------------------------------------------
# Shared Layout Shell (Header, Mobile Drawer, Iconic Yellow Footer)
# ---------------------------------------------------------------------------
def render_shell(
    cfg: dict[str, Any],
    *,
    page_title: str,
    description: str,
    active_nav: str,
    prefix: str,
    body_html: str,
    hero_header: bool = False,
    extra_top: str = "",
) -> str:
    site = cfg["site"]
    author = site["author"]
    footer = cfg["footer"]
    nav_items = [
        ("journal", "Journal", f"{prefix}journal.html"),
        ("projects", "Projects", f"{prefix}projects.html"),
        ("about", "About", f"{prefix}about.html"),
    ]
    nav_links = "\n".join(
        f'<li><a class="site-nav__link" href="{href}"'
        + (' aria-current="page"' if key == active_nav else "")
        + f">{label}</a></li>"
        for key, label, href in nav_items
    )
    mobile_links = "\n".join(
        f'<li><a class="mobile-drawer__link" href="{href}">{label}</a></li>'
        for _, label, href in nav_items
    )
    header_cls = "site-header site-header--hero" if hero_header else "site-header"
    esc_title = html.escape(page_title)
    esc_desc = html.escape(description)
    brand_name = html.escape(site["name"])
    monogram = html.escape(site.get("monogram", "JS"))
    github_url = html.escape(author["github"])
    email_href = f"mailto:{html.escape(author['email'])}"

    return f"""<!DOCTYPE html>
<html lang="{html.escape(site.get('lang', 'zh-CN'))}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <meta name="description" content="{esc_desc}">
  <meta property="og:title" content="{esc_title}">
  <meta property="og:description" content="{esc_desc}">
  <meta property="og:type" content="website">
  <title>{esc_title}</title>
  <link rel="alternate" type="application/rss+xml" title="{brand_name} Journal RSS" href="{prefix}feed.xml">
  <link rel="stylesheet" href="{prefix}assets/css/fonts.css">
  <link rel="stylesheet" href="{prefix}assets/css/tokens.css">
  <link rel="stylesheet" href="{prefix}assets/css/base.css">
  <link rel="stylesheet" href="{prefix}assets/css/pages.css">
</head>
<body>
  <a class="skip-link" href="#main-content">Skip to main content</a>

  <header class="{header_cls}">
    <div class="container site-header__inner">
      <a class="brand" href="{prefix}index.html" aria-label="{brand_name} home">
        <span class="brand__mark" aria-hidden="true">{monogram}</span>
        <span>{brand_name}</span>
      </a>

      <nav class="site-nav" aria-label="Primary navigation">
        <ul class="site-nav__list">
          {nav_links}
        </ul>
        <a class="site-nav__cta" href="{github_url}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
      </nav>

      <button class="nav-toggle" type="button" aria-label="Toggle navigation menu" aria-expanded="false" aria-controls="mobile-drawer" data-nav-toggle>
        <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
          <path d="M3 6h14M3 10h14M3 14h14" stroke="currentColor" stroke-width="1.6" stroke-linecap="square"/>
        </svg>
      </button>
    </div>
  </header>

  <div id="mobile-drawer" class="mobile-drawer" data-mobile-drawer>
    <nav aria-label="Mobile navigation">
      <ul class="mobile-drawer__list">
        <li><a class="mobile-drawer__link" href="{prefix}index.html">Home</a></li>
        {mobile_links}
        <li><a class="mobile-drawer__link" href="{github_url}" target="_blank" rel="noopener noreferrer">GitHub ↗</a></li>
      </ul>
    </nav>
  </div>

  {extra_top}

  <main id="main-content">
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div class="site-footer__top">
        <ul class="site-footer__links">
          <li><a class="site-footer__link" href="{prefix}index.html">Home</a></li>
          <li><a class="site-footer__link" href="{prefix}journal.html">Journal</a></li>
          <li><a class="site-footer__link" href="{prefix}projects.html">Projects</a></li>
          <li><a class="site-footer__link" href="{prefix}about.html">About</a></li>
          <li><a class="site-footer__link" href="{prefix}feed.xml">RSS</a></li>
          <li><a class="site-footer__link" href="{github_url}" target="_blank" rel="noopener noreferrer">GitHub</a></li>
          <li><a class="site-footer__link" href="{email_href}">Email</a></li>
        </ul>
        <p class="site-footer__copyright">{html.escape(footer['copyright'])}</p>
      </div>
      <div class="site-footer__wordmark-wrap" aria-hidden="true">
        <p class="site-footer__wordmark">{html.escape(footer['wordmark'])}</p>
      </div>
    </div>
  </footer>

  <script src="{prefix}assets/js/main.js" defer></script>
</body>
</html>
"""


def render_article_card(post: dict[str, Any], prefix: str, include_filter_attrs: bool = False) -> str:
    href = f"{prefix}article/{post['slug']}.html"
    cover = f"{prefix}{post['cover']}"
    tags_csv = ",".join(post["tags"])
    search_blob = f"{post['title']} {post['subtitle']} {post['excerpt']} {post['category']} {tags_csv}"
    attrs = (
        f' data-article-card data-tags="{html.escape(tags_csv)}" data-search="{html.escape(search_blob)}"'
        if include_filter_attrs
        else ""
    )
    return f"""
    <article class="article-card"{attrs}>
      <a class="article-card__cover-link" href="{href}" tabindex="-1" aria-hidden="true">
        <img class="article-card__cover" src="{html.escape(cover)}" alt="{html.escape(post['title'])}">
      </a>
      <div class="article-card__meta">
        <span>{html.escape(post['category'])}</span>
        <span aria-hidden="true">·</span>
        <span>{post['reading_min']} min read</span>
        <span aria-hidden="true">·</span>
        <time datetime="{html.escape(post['date'])}">{html.escape(post['date_human'])}</time>
      </div>
      <h3 class="article-card__title"><a href="{href}">{html.escape(post['title'])}</a></h3>
      <p class="article-card__excerpt">{html.escape(post['excerpt'])}</p>
    </article>"""


# ---------------------------------------------------------------------------
# Individual Pages
# ---------------------------------------------------------------------------
def build_home(cfg: dict[str, Any], posts: list[dict[str, Any]]) -> str:
    hero = cfg["hero"]
    desk = hero["deskCard"]
    pillars = cfg["pillars"]
    stmt = cfg["statement"]
    spot = cfg["spotlight"]

    stats_html = "\n".join(
        f"""
        <div>
          <div class="hero-stat__k">{html.escape(s['label'])}</div>
          <div class="hero-stat__v">{html.escape(s['value'])}</div>
          <div class="hero-stat__desc">{html.escape(s['desc'])}</div>
        </div>"""
        for s in desk["stats"]
    )

    pillars_html = "\n".join(
        f"""
        <div class="pillar-row">
          <h3 class="pillar-row__title">{html.escape(p['title'])}</h3>
          <p class="pillar-row__desc">{html.escape(p['desc'])}</p>
          <span class="pillar-row__num">{html.escape(p['num'])}</span>
        </div>"""
        for p in pillars["items"]
    )

    principles_html = "\n".join(
        f"""
        <div class="principle-card">
          <div class="principle-card__num">{html.escape(p['num'])}</div>
          <h3 class="principle-card__title">{html.escape(p['title'])}</h3>
          <p class="principle-card__text">{html.escape(p['text'])}</p>
        </div>"""
        for p in stmt["principles"]
    )

    latest_cards = "\n".join(render_article_card(p, "") for p in posts[:3])

    body = f"""
    <section class="hero">
      <div class="container hero__inner">
        <div class="hero__eyebrow">{html.escape(hero['eyebrow'])}</div>
        <h1 class="hero__title">
          <span class="hero__title-serif">{html.escape(hero['titleSerif'])}</span>
          <span class="hero__title-sans">{html.escape(hero['titleSans'])}</span>
        </h1>
        <p class="hero__subtitle">{html.escape(hero['subtitle'])}</p>
        <div class="hero__actions">
          <a class="btn btn--primary" href="{html.escape(hero['primaryCta']['href'])}">{html.escape(hero['primaryCta']['label'])}</a>
          <a class="btn btn--secondary" href="{html.escape(hero['secondaryCta']['href'])}">{html.escape(hero['secondaryCta']['label'])}</a>
        </div>

        <div class="hero-card" aria-label="Research overview metrics">
          <div class="hero-card__top">
            <span class="hero-card__badge"><span class="hero-card__dot" aria-hidden="true"></span>{html.escape(desk['badge'])}</span>
            <span class="mono-meta">{html.escape(desk['updated'])}</span>
          </div>
          <div class="hero-card__grid">
            {stats_html}
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header">
          <h2 class="section-title">{html.escape(pillars['heading'])}</h2>
          <p class="section-subtitle">{html.escape(pillars['subtitle'])}</p>
        </div>
        <div class="pillars-list">
          {pillars_html}
        </div>
      </div>
    </section>

    <section class="statement-band">
      <div class="container">
        <h2 class="statement-band__heading">
          <span class="statement-band__serif">{html.escape(stmt['serif'])}</span>
          <span class="statement-band__sans">{html.escape(stmt['sans'])}</span>
        </h2>
        <div class="principles-grid">
          {principles_html}
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="spotlight">
          <div class="spotlight__media">
            <img src="{html.escape(spot['image'])}" alt="{html.escape(spot['title'])}">
          </div>
          <div>
            <div class="spotlight__eyebrow">{html.escape(spot['eyebrow'])}</div>
            <h2 class="spotlight__title">{html.escape(spot['title'])}</h2>
            <p class="spotlight__desc">{html.escape(spot['desc'])}</p>
            <a class="btn btn--primary" href="{html.escape(spot['ctaHref'])}">{html.escape(spot['ctaLabel'])}</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section section--tight">
      <div class="container">
        <div class="section-header section-header--left">
          <div>
            <h2 class="section-title">Latest from the journal</h2>
          </div>
          <a class="text-link" href="journal.html">View all articles</a>
        </div>
        <div class="articles-grid">
          {latest_cards}
        </div>
      </div>
    </section>
    """
    return render_shell(
        cfg,
        page_title=cfg["site"]["title"],
        description=cfg["site"]["description"],
        active_nav="home",
        prefix="",
        body_html=body,
        hero_header=True,
    )


def build_journal(cfg: dict[str, Any], posts: list[dict[str, Any]]) -> str:
    jcfg = cfg["journal"]
    cardinals = jcfg["cardinals"]
    tag_counts = Counter(t for p in posts for t in p["tags"])
    sorted_tags = [t for t, _ in tag_counts.most_common()]

    pills = ['<button class="filter-pill" type="button" data-filter-tag="all" aria-pressed="true">All ({})</button>'.format(len(posts))]
    for t in sorted_tags:
        pills.append(
            f'<button class="filter-pill" type="button" data-filter-tag="{html.escape(t)}" aria-pressed="false">'
            f"{html.escape(t)} ({tag_counts[t]})</button>"
        )

    cards_html = "\n".join(render_article_card(p, "", include_filter_attrs=True) for p in posts)

    body = f"""
    <section class="journal-masthead-wrap">
      <div class="container">
        <div class="stamp-banner">
          <div class="stamp-banner__frame">
            <div class="stamp-banner__diamond">
              <svg class="stamp-banner__diamond-svg" viewBox="0 0 860 260" preserveAspectRatio="none" aria-hidden="true">
                <polygon points="430,8 846,130 430,252 14,130" fill="none" stroke="rgba(25,42,66,0.52)" stroke-width="1.6" stroke-linejoin="round"/>
              </svg>
              <span class="stamp-banner__cardinal stamp-banner__cardinal--top">{html.escape(cardinals['top'])}</span>
              <span class="stamp-banner__cardinal stamp-banner__cardinal--left">{html.escape(cardinals['left'])}</span>
              <span class="stamp-banner__cardinal stamp-banner__cardinal--right">{html.escape(cardinals['right'])}</span>
              <span class="stamp-banner__cardinal stamp-banner__cardinal--bottom">{html.escape(cardinals['bottom'])}</span>
              <h1 class="stamp-banner__title">{html.escape(jcfg['stampTitle'])}</h1>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section section--tight" data-journal-root>
      <div class="container">
        <div class="journal-controls">
          <div class="filter-pills" role="group" aria-label="Filter articles by topic">
            {''.join(pills)}
          </div>
          <div class="journal-search">
            <label class="sr-only" for="journal-search-input">Search articles</label>
            <input id="journal-search-input" class="journal-search__input" type="search" placeholder="Filter by title or topic..." data-journal-search>
          </div>
        </div>

        <p class="journal-status" role="status" aria-live="polite" data-journal-status>Showing all {len(posts)} articles</p>

        <div class="articles-grid">
          {cards_html}
        </div>

        <div class="empty-state" data-journal-empty hidden>
          <h2 class="empty-state__title">No matching articles</h2>
          <p class="empty-state__text">Try another keyword or clear the active topic filter.</p>
          <button class="btn btn--primary" type="button" data-journal-reset>Reset filters</button>
        </div>
      </div>
    </section>
    """
    return render_shell(
        cfg,
        page_title=f"Journal — {cfg['site']['name']}",
        description=f"All research essays and technical audits by {cfg['site']['name']}.",
        active_nav="journal",
        prefix="",
        body_html=body,
    )


def build_article(cfg: dict[str, Any], post: dict[str, Any], all_posts: list[dict[str, Any]], idx: int) -> str:
    author = cfg["site"]["author"]
    tags_html = "".join(
        f'<a class="tag-pill" href="../journal.html?tag={html.escape(t)}">{html.escape(t)}</a>'
        for t in post["tags"]
    )
    toc_html = ""
    if post["toc"]:
        items = "\n".join(
            f'<li><a class="toc__link{" toc__link--h3" if item["level"] == 3 else ""}" '
            f'href="#{html.escape(item["id"])}" data-toc-link>{html.escape(item["text"])}</a></li>'
            for item in post["toc"]
        )
        toc_html = f"""
        <nav class="toc" aria-label="Table of contents">
          <div class="meta-block__label">On this page</div>
          <ul class="toc__list">{items}</ul>
        </nav>"""

    prev_post = all_posts[idx + 1] if idx + 1 < len(all_posts) else None
    next_post = all_posts[idx - 1] if idx - 1 >= 0 else None
    pager_parts = []
    if prev_post:
        pager_parts.append(
            f'<a class="pager-card" href="{prev_post["slug"]}.html">'
            '<div class="pager-card__label">← Previous</div>'
            f'<div class="pager-card__title">{html.escape(prev_post["title"])}</div>'
            "</a>"
        )
    else:
        pager_parts.append("<div></div>")
    if next_post:
        pager_parts.append(
            f'<a class="pager-card pager-card--next" href="{next_post["slug"]}.html">'
            '<div class="pager-card__label">Next →</div>'
            f'<div class="pager-card__title">{html.escape(next_post["title"])}</div>'
            "</a>"
        )
    else:
        pager_parts.append("<div></div>")

    related = [p for p in all_posts if p["slug"] != post["slug"]][:3]
    related_html = "\n".join(render_article_card(p, "../") for p in related)

    subtitle_html = (
        f'<p class="article-hero__subtitle">{html.escape(post["subtitle"])}</p>'
        if post.get("subtitle")
        else ""
    )

    body = f"""
    <article>
      <header class="article-hero">
        <div class="container">
          <div class="article-hero__eyebrow">
            <span>{html.escape(post['category'])}</span>
            <span aria-hidden="true">·</span>
            <span>{post['reading_min']} min read</span>
          </div>
          <h1 class="article-hero__title">{html.escape(post['title'])}</h1>
          {subtitle_html}
          <div class="article-hero__cover">
            <img src="../{html.escape(post['cover'])}" alt="{html.escape(post['title'])}">
          </div>
        </div>
      </header>

      <div class="container">
        <div class="article-layout">
          <aside class="article-rail" aria-label="Article metadata and navigation">
            <div>
              <div class="meta-block__label">Published</div>
              <div class="meta-block__value"><time datetime="{html.escape(post['date'])}">{html.escape(post['date_human'])}</time></div>
            </div>
            <div>
              <div class="meta-block__label">Author</div>
              <div class="meta-block__value">{html.escape(author['name'])}</div>
            </div>
            <div>
              <div class="meta-block__label">Topics</div>
              <div class="meta-tags">{tags_html}</div>
            </div>
            {toc_html}
          </aside>

          <div class="prose" data-article-body>
            {post['html']}
            <nav class="article-pager" aria-label="Adjacent articles">
              {''.join(pager_parts)}
            </nav>
          </div>
        </div>
      </div>
    </article>

    <section class="related-shelf">
      <div class="container">
        <div class="section-header section-header--left">
          <h2 class="section-title">Recent articles</h2>
          <a class="text-link" href="../journal.html">View all articles</a>
        </div>
        <div class="articles-grid">
          {related_html}
        </div>
      </div>
    </section>
    """
    return render_shell(
        cfg,
        page_title=f"{post['title']} — {cfg['site']['name']}",
        description=post["excerpt"] or post["subtitle"],
        active_nav="journal",
        prefix="../",
        body_html=body,
        extra_top='<div class="reading-progress" aria-hidden="true" data-reading-progress></div>',
    )


def build_projects(cfg: dict[str, Any]) -> str:
    rows = []
    for p in cfg["projects"]:
        ext = ' target="_blank" rel="noopener noreferrer"' if p["href"].startswith(("http://", "https://")) else ""
        rows.append(
            f"""
            <div class="project-row">
              <div class="project-row__num">{html.escape(p['num'])}</div>
              <div>
                <h2 class="project-row__title">{html.escape(p['name'])}</h2>
                <div class="mono-meta">{html.escape(p['tag'])} · {html.escape(p['status'])}</div>
              </div>
              <p class="project-row__desc">{html.escape(p['desc'])}</p>
              <div>
                <a class="btn btn--outline" href="{html.escape(p['href'])}"{ext}>{html.escape(p['cta'])}</a>
              </div>
            </div>"""
        )

    body = f"""
    <section class="section">
      <div class="container">
        <div class="mono-meta" style="margin-bottom:0.75rem;">RESEARCH &amp; OPEN SOURCE</div>
        <h1 class="page-title">Projects &amp; artifacts</h1>
        <p class="page-lead" style="max-width:62ch;">Codebases, curated datasets, evaluation harnesses, and reusable agent skills maintained by {html.escape(cfg['site']['author']['name'])}.</p>
        <div class="project-list">
          {''.join(rows)}
        </div>
      </div>
    </section>
    """
    return render_shell(
        cfg,
        page_title=f"Projects — {cfg['site']['name']}",
        description=f"Research repositories, datasets, and tooling by {cfg['site']['name']}.",
        active_nav="projects",
        prefix="",
        body_html=body,
    )


def build_about(cfg: dict[str, Any]) -> str:
    ab = cfg["about"]
    author = cfg["site"]["author"]
    paras = "\n".join(f"<p>{html.escape(p)}</p>" for p in ab["paragraphs"])
    principles_html = "\n".join(
        f"""
        <div class="principle-card">
          <div class="principle-card__num">{html.escape(p['num'])}</div>
          <h3 class="principle-card__title">{html.escape(p['title'])}</h3>
          <p class="principle-card__text">{html.escape(p['text'])}</p>
        </div>"""
        for p in cfg["statement"]["principles"]
    )

    body = f"""
    <section class="container">
      <div class="about-hero">
        <div class="about-visual">
          <div class="about-card">
            <span class="about-card__tag">{html.escape(ab['badge'])}</span>
            <h2 class="about-card__headline">{html.escape(ab['cardHeadline'])}</h2>
            <p class="about-card__meta">{html.escape(ab['cardMeta'])}</p>
          </div>
        </div>
        <div>
          <h1 class="page-title">{html.escape(ab['title'])}</h1>
          <p class="page-lead">{html.escape(ab['lead'])}</p>
          <div class="prose" style="font-size:1.05rem;">
            {paras}
          </div>
          <div class="contact-grid">
            <a class="contact-card" href="{html.escape(author['github'])}" target="_blank" rel="noopener noreferrer">
              <div class="meta-block__label">GitHub</div>
              <div class="meta-block__value">@{html.escape(author['handle'])} ↗</div>
            </a>
            <a class="contact-card" href="mailto:{html.escape(author['email'])}">
              <div class="meta-block__label">Email</div>
              <div class="meta-block__value">{html.escape(author['email'])}</div>
            </a>
            <div class="contact-card">
              <div class="meta-block__label">Affiliation</div>
              <div class="meta-block__value">{html.escape(author['affiliation'])}</div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="statement-band">
      <div class="container">
        <h2 class="statement-band__heading">
          <span class="statement-band__serif">Research principles</span>
          <span class="statement-band__sans">in practice</span>
        </h2>
        <div class="principles-grid">
          {principles_html}
        </div>
      </div>
    </section>
    """
    return render_shell(
        cfg,
        page_title=f"About — {cfg['site']['name']}",
        description=author["bioShort"],
        active_nav="about",
        prefix="",
        body_html=body,
    )


def build_rss(cfg: dict[str, Any], posts: list[dict[str, Any]]) -> str:
    base = cfg["site"]["baseUrl"].rstrip("/")
    items = []
    for p in posts:
        link = f"{base}/article/{p['slug']}.html"
        items.append(
            f"""    <item>
      <title>{html.escape(p['title'])}</title>
      <link>{html.escape(link)}</link>
      <guid>{html.escape(link)}</guid>
      <pubDate>{format_date_rfc822(p['date'])}</pubDate>
      <description>{html.escape(p['excerpt'])}</description>
    </item>"""
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>{html.escape(cfg['site']['title'])}</title>
    <link>{html.escape(base)}</link>
    <description>{html.escape(cfg['site']['description'])}</description>
{chr(10).join(items)}
  </channel>
</rss>
"""


def build_sitemap(cfg: dict[str, Any], posts: list[dict[str, Any]]) -> str:
    base = cfg["site"]["baseUrl"].rstrip("/")
    urls = [
        f"{base}/",
        f"{base}/journal.html",
        f"{base}/projects.html",
        f"{base}/about.html",
    ] + [f"{base}/article/{p['slug']}.html" for p in posts]
    nodes = "\n".join(f"  <url><loc>{html.escape(u)}</loc></url>" for u in urls)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{nodes}
</urlset>
"""


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    # Load and parse all non-draft Markdown posts
    posts: list[dict[str, Any]] = []
    for md_path in sorted(POSTS_DIR.glob("*.md")):
        if md_path.name.startswith("_"):
            continue
        meta, body = parse_frontmatter(md_path.read_text(encoding="utf-8"))
        if meta.get("draft"):
            continue
        slug = str(meta.get("slug") or md_path.stem).strip()
        title = str(meta.get("title") or slug).strip()
        subtitle = str(meta.get("subtitle") or "").strip()
        date_str = str(meta.get("date") or "2026-12-14").strip()
        category = str(meta.get("category") or "Notes").strip()
        tags = meta.get("tags") if isinstance(meta.get("tags"), list) else []
        cover = str(meta.get("cover") or "assets/img/cover-cot.svg").strip()
        excerpt = str(meta.get("excerpt") or subtitle).strip()
        rendered_html, toc = render_markdown(body, prefix="../")
        posts.append(
            {
                "slug": slug,
                "title": title,
                "subtitle": subtitle,
                "date": date_str,
                "date_human": format_date_human(date_str),
                "category": category,
                "tags": [str(t) for t in tags],
                "cover": cover,
                "excerpt": excerpt,
                "featured": bool(meta.get("featured")),
                "reading_min": estimate_reading_minutes(body),
                "html": rendered_html,
                "toc": toc,
                "source_file": md_path.name,
            }
        )

    # Sort newest first (featured tie-breaker, then filename)
    posts.sort(key=lambda p: (p["date"], p["featured"], p["source_file"]), reverse=True)

    # Clean & rebuild dist/
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    (DIST_DIR / "article").mkdir(parents=True, exist_ok=True)
    shutil.copytree(ASSETS_DIR, DIST_DIR / "assets")

    (DIST_DIR / "index.html").write_text(build_home(cfg, posts), encoding="utf-8")
    (DIST_DIR / "journal.html").write_text(build_journal(cfg, posts), encoding="utf-8")
    (DIST_DIR / "projects.html").write_text(build_projects(cfg), encoding="utf-8")
    (DIST_DIR / "about.html").write_text(build_about(cfg), encoding="utf-8")

    for idx, post in enumerate(posts):
        (DIST_DIR / "article" / f"{post['slug']}.html").write_text(
            build_article(cfg, post, posts, idx), encoding="utf-8"
        )

    (DIST_DIR / "feed.xml").write_text(build_rss(cfg, posts), encoding="utf-8")
    (DIST_DIR / "sitemap.xml").write_text(build_sitemap(cfg, posts), encoding="utf-8")

    print(f"BUILD_OK: {len(posts)} posts -> {DIST_DIR}")
    for p in posts:
        print(f"  - article/{p['slug']}.html ({p['date']}, {p['reading_min']} min, {len(p['toc'])} TOC items)")


if __name__ == "__main__":
    main()
