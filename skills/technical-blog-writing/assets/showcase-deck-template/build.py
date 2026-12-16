#!/usr/bin/env python3
"""Zero-dependency Python 3 compiler for showcase-deck-template.

Compiles a JSON deck configuration (default: deck.config.json) into a single
standalone, offline-ready, Apple Liquid Glass interactive PPT-style HTML
deck with GPU-composited 3D page-turns, dynamic N slides, zero bottom/right
rails, sky-blue torn-paper spotlight cards, synchronized video/quote panels,
diverse layout archetypes, and responsive single-page fallback.

Usage:
    python3 build.py
    python3 build.py my_deck.config.json -o dist/index.html
    python3 build.py my_deck.config.json -o dist/index.html --embed-media
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import re
from pathlib import Path
from typing import Any

KIT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = KIT_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
HALFTONE_PNG = ASSETS_DIR / "img" / "band_halftone.png"
TEMPLATE_HTML = KIT_DIR / "template.html"
DECK_CSS = ASSETS_DIR / "css" / "deck.css"
DECK_JS = ASSETS_DIR / "js" / "deck.js"

TRIAD_FONTS: list[tuple[str, int, str]] = [
    ("Source Serif 4", 400, "source-serif-4-400-latin.woff2"),
    ("Radio Canada Big", 400, "radio-canada-big-400.woff2"),
    ("Radio Canada Big", 500, "radio-canada-big-500.woff2"),
    ("Radio Canada Big", 600, "radio-canada-big-600.woff2"),
    ("Radio Canada Big", 700, "radio-canada-big-700.woff2"),
    ("Geist Mono", 400, "geist-mono-400.woff2"),
    ("Geist Mono", 500, "geist-mono-500.woff2"),
    ("Geist Mono", 600, "geist-mono-600.woff2"),
]

SVG_PLAY = '<svg width="10" height="10" viewBox="0 0 12 12" fill="currentColor" style="vertical-align:-1px" aria-hidden="true"><path d="M2.5 1.5l8 4.5-8 4.5z"/></svg>'
SVG_PLAY_LG = '<svg width="16" height="16" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><path d="M2.5 1.5l8 4.5-8 4.5z"/></svg>'
SVG_REPLAY = '<svg width="10" height="10" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="vertical-align:-1px" aria-hidden="true"><path d="M2.5 8a5.5 5.5 0 1 1 1.6 3.9"/><path d="M2.5 4v4h4"/></svg>'

TORN_TOP_SVG = (
    '<svg class="torn-edge torn-edge--top" viewBox="0 0 1200 18" preserveAspectRatio="none" aria-hidden="true">'
    '<path fill="#FFFFFF" d="M0,18 L0,11 L26,6 L58,12 L94,4 L132,10 L176,5 L218,13 L264,7 L312,3 '
    'L356,11 L402,6 L448,12 L496,4 L544,9 L592,5 L638,13 L686,6 L734,11 L782,3 L828,9 L874,5 '
    'L922,12 L968,6 L1016,11 L1062,4 L1110,10 L1156,5 L1200,11 L1200,18 Z"/></svg>'
)

TORN_BOT_SVG = (
    '<svg class="torn-edge torn-edge--bot" viewBox="0 0 1200 18" preserveAspectRatio="none" aria-hidden="true">'
    '<path fill="#FFFFFF" d="M0,0 L1200,0 L1200,7 L1164,13 L1120,6 L1076,14 L1030,8 L982,13 L936,5 '
    'L888,12 L840,7 L792,15 L744,8 L698,13 L650,5 L604,12 L556,7 L508,14 L462,6 L414,13 L366,8 '
    'L318,14 L272,6 L224,12 L178,7 L130,14 L84,6 L38,12 L0,7 Z"/></svg>'
)


def esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def inline_md(text: str) -> str:
    """Lightweight safe inline formatter: **bold**, `code`, and non-breaking hyphen."""
    s = esc(text)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    return s


def build_font_css() -> str:
    rules = []
    for fam, weight, fname in TRIAD_FONTS:
        p = FONTS_DIR / fname
        if not p.exists():
            continue
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        rules.append(
            f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{weight};"
            f"font-display:swap;src:url(data:font/woff2;base64,{b64}) format('woff2');}}"
        )
    return "\n".join(rules)


def data_uri(path: Path, mime: str) -> str:
    if not path.exists():
        return ""
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_needle_svgs(chart: dict[str, Any]) -> tuple[str, str]:
    points = chart.get("points", [])
    if not points:
        return "", ""
    max_val = float(chart.get("maxValue", max(p["value"] for p in points) or 1))
    y_top_lbl = chart.get("topLabel", str(int(max_val)))
    y_mid_lbl = chart.get("midLabel", str(int(max_val / 2)))
    aria_lbl = chart.get("ariaLabel", "Interactive trajectory chart. Use Left and Right arrow keys to inspect steps.")
    n = len(points)

    def _render(svg_id: str, cls: str, vw: int, vh: int, x0: float, x1: float, y_top: float, y_bot: float, font_sz: float) -> str:
        span_y = y_bot - y_top
        step_x = (x1 - x0) / max(1, n - 1)
        coords = []
        for i, pt in enumerate(points):
            x = x0 + i * step_x
            y = y_bot - (float(pt["value"]) / max(1e-6, max_val)) * span_y
            coords.append((x, y, pt))

        poly_d = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y, _) in enumerate(coords))
        out = [
            f'<svg class="hero-needle-svg {cls}" id="{svg_id}" viewBox="0 0 {vw} {vh}" role="listbox" '
            f'aria-orientation="horizontal" aria-label="{esc(aria_lbl)}">',
            '<g aria-hidden="true">',
            f'<line x1="{x0 - 6:.1f}" y1="{y_top:.1f}" x2="{x1 + 10:.1f}" y2="{y_top:.1f}" stroke="#C96442" stroke-opacity="0.45" stroke-width="1" stroke-dasharray="4 4"/>',
            f'<line x1="{x0 - 6:.1f}" y1="{(y_top + y_bot) / 2:.1f}" x2="{x1 + 10:.1f}" y2="{(y_top + y_bot) / 2:.1f}" stroke="#E6E9F0" stroke-width="1"/>',
            f'<line x1="{x0 - 6:.1f}" y1="{y_bot:.1f}" x2="{x1 + 10:.1f}" y2="{y_bot:.1f}" stroke="#CFD5E0" stroke-width="1"/>',
            f'<text x="{x0 - 12:.1f}" y="{y_top + 4:.1f}" text-anchor="end" fill="#585C65" font-size="{font_sz}">{esc(y_top_lbl)}</text>',
            f'<text x="{x0 - 12:.1f}" y="{(y_top + y_bot) / 2 + 4:.1f}" text-anchor="end" fill="#585C65" font-size="{font_sz}">{esc(y_mid_lbl)}</text>',
            f'<text x="{x0 - 12:.1f}" y="{y_bot + 4:.1f}" text-anchor="end" fill="#585C65" font-size="{font_sz}">0</text>',
            f'<path class="needle-curve" d="{poly_d}" fill="none" stroke="#1F53BD" stroke-opacity="0.30" stroke-width="1.5" stroke-dasharray="3 3"/>',
        ]
        # Axis step ticks (first, middle, last)
        tick_indices = sorted({0, n // 2, n - 1})
        for ti in tick_indices:
            tx, _, tpt = coords[ti]
            out.append(f'<text x="{tx:.1f}" y="{y_bot + 16:.1f}" text-anchor="middle" fill="#585C65" font-size="{font_sz}">{esc(tpt["label"])}</text>')
        out.append("</g>")

        hit_w = max(16.0, step_x)
        for i, (x, y, pt) in enumerate(coords):
            is_last = i == n - 1
            is_alert = bool(pt.get("alert", is_last))
            stroke_c = "#C96442" if is_alert else "#3F4A59"
            cap_r = "4.2" if is_alert else "3.1"
            sel_cls = " is-selected" if is_last else ""
            tab_i = "0" if is_last else "-1"
            aria_sel = "true" if is_last else "false"
            probe = pt.get("probe", f'{pt["label"]} · {pt["value"]}')
            out.append(
                f'<g class="needle-hit{sel_cls}" role="option" tabindex="{tab_i}" aria-selected="{aria_sel}" '
                f'aria-label="{esc(probe)}" data-probe="{esc(probe)}">'
                f'<rect x="{x - hit_w / 2:.1f}" y="{y_top - 10:.1f}" width="{hit_w:.1f}" height="{span_y + 22:.1f}" fill="transparent"/>'
                f'<line x1="{x:.1f}" y1="{y_bot:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="{stroke_c}" stroke-width="2" stroke-opacity="0.72"/>'
                f'<circle class="needle-cap" cx="{x:.1f}" cy="{y:.1f}" r="{cap_r}" fill="{stroke_c}"/>'
                f"</g>"
            )
        out.append("</svg>")
        return "".join(out)

    desk = _render("heroNeedleSvg", "svg-desktop", 920, 104, 62.0, 892.0, 22.0, 78.0, 12.5)
    mob = _render("heroNeedleSvgMob", "svg-mobile", 360, 128, 48.0, 342.0, 20.0, 96.0, 11.5)
    return desk, mob


def render_hero_scene(scene: dict[str, Any], idx: int, total: int, scene_id_to_idx: dict[str, int]) -> str:
    ctas_html = []
    for cta in scene.get("ctas", []):
        target_id = cta.get("target", "")
        t_idx = scene_id_to_idx.get(target_id, 0)
        ghost = " is-ghost" if cta.get("style") == "ghost" else ""
        ctas_html.append(
            f'<a class="af-btn{ghost}" href="#{esc(target_id)}" data-goto-scene="{t_idx}">{esc(cta["label"])}</a>'
        )

    win = scene.get("window", {})
    tiles_html = []
    for tile in win.get("tiles", []):
        kind = tile.get("kind", "stat")
        if kind == "split_yellow":
            rows = "".join(
                f'<span>{esc(r["label"])}<strong>{esc(r["value"])}</strong></span>'
                for r in tile.get("yellowItems", [])
            )
            big_attr = f' data-count="{esc(tile["count"])}" data-suffix="{esc(tile.get("suffix", ""))}"' if "count" in tile else ""
            tiles_html.append(
                f'<div class="hw-tile float-card"><div class="hw-tile-split">'
                f'<div class="hw-tile-col"><span class="hw-label">{esc(tile["label"]).replace(chr(10), "<br>")}</span>'
                f'<div class="hw-big"{big_attr}>{esc(tile["big"])}</div></div>'
                f'<div class="hw-yellow-block">{rows}</div>'
                f"</div></div>"
            )
        elif kind == "alert":
            tiles_html.append(
                f'<div class="hw-tile float-card"><div class="hw-tile-col">'
                f'<span class="hw-pill-yellow">{esc(tile.get("pill", "Focus"))}</span>'
                f'<p class="hw-alert-copy">{esc(tile["headline"])}</p>'
                f'<div class="hw-alert-sub">{esc(tile.get("sub", ""))}</div>'
                f"</div></div>"
            )
        else:
            big_attr = f' data-count="{esc(tile["count"])}" data-suffix="{esc(tile.get("suffix", ""))}"' if "count" in tile else ""
            unit = f'<span class="hw-big-unit">{esc(tile["unit"])}</span>' if tile.get("unit") else ""
            tiles_html.append(
                f'<div class="hw-tile float-card"><div class="hw-tile-split">'
                f'<div class="hw-tile-col"><span class="hw-label">{esc(tile["label"]).replace(chr(10), "<br>")}</span>'
                f'<div class="hw-big"><span{big_attr}>{esc(tile["big"])}</span>{unit}</div></div>'
                f'<div class="hw-meta-right">'
                f'<svg class="hero-asterisk" width="22" height="22" viewBox="0 0 26 26" aria-hidden="true">'
                f'<g stroke="#1D1E20" stroke-width="1.3" stroke-linecap="round">'
                f'<line x1="13" y1="2" x2="13" y2="24"/><line x1="2" y1="13" x2="24" y2="13"/>'
                f'<line x1="5.2" y1="5.2" x2="20.8" y2="20.8"/><line x1="20.8" y1="5.2" x2="5.2" y2="20.8"/>'
                f"</g></svg>"
                f'<span class="hw-delta-blue">{esc(tile.get("delta", ""))}</span>'
                f"</div></div></div>"
            )

    chart_html = ""
    if win.get("chart"):
        ch = win["chart"]
        desk_svg, mob_svg = build_needle_svgs(ch)
        init_probe = ch["points"][-1].get("probe", "") if ch.get("points") else ""
        chart_html = (
            f'<div class="hw-chart-box">'
            f'<div class="hw-chart-head">'
            f'<span class="hw-chart-title">{inline_md(ch.get("title", ""))}</span>'
            f'<span class="hw-chart-probe" id="needleProbe">{esc(init_probe)}</span>'
            f"</div>{desk_svg}{mob_svg}</div>"
        )

    tldr_html = ""
    if scene.get("tldr"):
        lis = "".join(f'<li class="float-card">{inline_md(item)}</li>' for item in scene["tldr"])
        tldr_html = f'<div class="tldr-card glass-card glass-sheen" data-depth="3"><ul class="tldr-list">{lis}</ul></div>'

    return f"""  <section class="deck-scene is-hero-scene{' is-active' if idx == 0 else ''}" id="{esc(scene['id'])}" data-scene="{idx}" data-bg-key="{esc(scene.get('bg', 'hero'))}" data-label="{idx + 1:02d} of {total:02d}: {esc(scene.get('cueLabel', 'Cover'))}" data-nav="{esc(scene.get('navKey', scene['id']))}" aria-label="{esc(scene.get('ariaLabel', 'Overview'))}">
    <div class="container">
      <div class="hero-shell">
        <div class="hero-copy" data-depth="1">
          <h1 class="hero-title" tabindex="-1" lang="en">
            <span class="hero-line-serif">{esc(scene.get('titleSerif', ''))}</span>
            <span class="hero-line-sans">{esc(scene.get('titleSans', ''))}</span>
          </h1>
          <div class="hero-ctas" lang="en">{"".join(ctas_html)}</div>
        </div>
        <div class="hero-window glass-sheen" data-depth="2" lang="en">
          <div class="hw-head">
            <div>
              <h2 class="hw-greet">{esc(win.get('title', ''))}</h2>
              <p class="hw-sub">{esc(win.get('subtitle', ''))}</p>
            </div>
            <span class="hw-scope-pill">{esc(win.get('scopePill', ''))}</span>
          </div>
          <div class="hw-tiles">{"".join(tiles_html)}</div>
          {chart_html}
        </div>
        {tldr_html}
      </div>
    </div>
  </section>"""


def render_benchmarks_scene(scene: dict[str, Any], idx: int, total: int, scene_id_to_idx: dict[str, int]) -> str:
    subcards = []
    for card in scene.get("cards", []):
        parts = [f'<h3 class="card-h3">{esc(card["title"])}</h3>']
        for row in card.get("bars", []):
            pct = float(row.get("pct", 0))
            tiny = " is-tiny" if 0 < pct < 2.0 else ""
            clay = " is-clay" if row.get("tone") == "clay" else ""
            sub_span = f' <span class="bm-sub">{esc(row["sub"])}</span>' if row.get("sub") else ""
            note = f'<p class="bm-note" lang="zh-CN">{inline_md(row["note"])}</p>' if row.get("note") else ""
            pools = ""
            if row.get("pools"):
                ptiles = "".join(
                    f'<div class="pool-tile"><div class="pool-name">{esc(p["name"])}</div>'
                    f'<div class="pool-num">{esc(p["num"])} <span>{esc(p.get("sub", ""))}</span></div></div>'
                    for p in row["pools"]
                )
                pools = f'<div class="pool-grid">{ptiles}</div>'
            parts.append(
                f'<div class="bm-row"><div class="bm-head">'
                f'<span class="bm-name">{esc(row["name"])}{sub_span}</span>'
                f'<span class="bm-val">{esc(row["value"])}</span></div>'
                f'<div class="bar-bg"><div class="bar-val{tiny}{clay}" style="width:{pct:.2f}%"></div></div>'
                f"{note}{pools}</div>"
            )
        if card.get("suites"):
            stiles = "".join(
                f'<div class="suite-tile"><div class="suite-name">{esc(s["name"])}</div>'
                f'<div class="suite-pct">{esc(s["pctLabel"])}</div>'
                f'<div class="bar-bg"><div class="bar-val" style="width:{float(s["pct"]):.1f}%"></div></div>'
                f'<div class="suite-meta">{esc(s["meta"]).replace(chr(10), "<br>")}</div></div>'
                for s in card["suites"]
            )
            parts.append(f'<div class="suite-grid">{stiles}</div>')
        if card.get("stack"):
            st = card["stack"]
            seg_cls = ["seg-cap", "seg-env", "seg-timeout", "seg-turn"]
            segs = "".join(
                f'<div class="stack-seg {seg_cls[i % 4]}" style="width:{float(seg["pct"]):.1f}%"></div>'
                for i, seg in enumerate(st["segments"])
            )
            legs = "".join(
                f'<span class="leg-item"><span class="leg-dot {seg_cls[i % 4]}"></span>{esc(seg["label"])}</span>'
                for i, seg in enumerate(st["segments"])
            )
            parts.append(
                f'<div class="bm-head bm-head-end"><span class="is-alarm fail-stat-mono">{esc(st["headline"])}</span></div>'
                f'<div class="stack-bar" role="img" aria-label="{esc(st.get("ariaLabel", st["headline"]))}">{segs}</div>'
                f'<div class="stack-legend">{legs}</div>'
            )
        if card.get("footnote"):
            parts.append(f'<p class="footnote">{esc(card["footnote"])}</p>')
        subcards.append(f'<div class="white-subcard">{"".join(parts)}</div>')

    num_items = []
    for i, item in enumerate(scene.get("points", []), 1):
        num_items.append(
            f'<div class="num-item"><div class="num-head">'
            f'<h3 class="num-title">{esc(item["title"])}</h3>'
            f'<span class="num-idx" lang="en">{i:03d}</span></div>'
            f'<p class="num-desc">{inline_md(item["desc"])}</p></div>'
        )
    cta_html = ""
    if scene.get("cta"):
        c = scene["cta"]
        t_idx = scene_id_to_idx.get(c["target"], 0)
        cta_html = f'<div lang="en"><a class="af-btn" href="#{esc(c["target"])}" data-goto-scene="{t_idx}">{esc(c["label"])}</a></div>'

    return f"""  <section class="deck-scene" id="{esc(scene['id'])}" data-scene="{idx}" data-bg-key="{esc(scene.get('bg', 'ice'))}" data-label="{idx + 1:02d} of {total:02d}: {esc(scene.get('cueLabel', 'Benchmarks'))}" data-nav="{esc(scene.get('navKey', scene['id']))}" aria-label="{esc(scene.get('title', 'Benchmarks'))}">
    <div class="container">
      <h2 class="sec-center-title" data-depth="1" tabindex="-1" lang="en">{esc(scene['title'])}</h2>
      <div class="split-bench">
        <div class="ice-panel glass-sheen" data-depth="2" lang="en">{"".join(subcards)}</div>
        <div class="num-stack" data-depth="3">{"".join(num_items)}{cta_html}</div>
      </div>
    </div>
  </section>"""


def render_regimes_scene(scene: dict[str, Any], idx: int, total: int) -> str:
    stat_cards = []
    for c in scene.get("statCards", []):
        clay = " is-clay" if c.get("tone") == "clay" else ""
        stat_cards.append(
            f'<div class="ht-card glass-card float-card">'
            f'<div class="ht-stat{clay}" lang="en">{esc(c["stat"])}</div>'
            f'<h3 class="ht-card-h">{esc(c["title"])}</h3>'
            f'<p class="ht-card-p">{inline_md(c["desc"])}</p></div>'
        )

    strat = scene.get("stratification", {})
    strat_rows = []
    for r in strat.get("rows", []):
        clay = " is-clay" if r.get("tone") == "clay" else ""
        strat_rows.append(
            f'<div class="strat-row">'
            f'<div><div class="strat-top"><span class="strat-name">{esc(r["name"])}'
            f'<span class="strat-sub">{esc(r.get("sub", ""))}</span></span>'
            f'<span class="strat-pct">{esc(r["rateLabel"])}</span></div>'
            f'<div class="bar-bg"><div class="bar-val{clay}" style="width:{float(r["ratePct"]):.1f}%"></div></div>'
            f'<p class="strat-desc">{inline_md(r.get("desc", ""))}</p></div>'
            f'<div class="strat-fail"><div class="strat-fail-head">{esc(r["costLabel"])}<span>{esc(r.get("costSub", ""))}</span></div>'
            f'<div class="bar-bg"><div class="bar-val is-clay" style="width:{float(r.get("costPct", 0)):.1f}%"></div></div></div>'
            f"</div>"
        )

    tbl = scene.get("table", {})
    cols = tbl.get("columns", [])
    thead = "".join(
        f'<th scope="col"{" class=\"th-inst\"" if c.get("align") == "left" else ""}>{esc(c["label"])}</th>'
        for c in cols
    )
    tbody_rows = []
    for row in tbl.get("rows", []):
        cells = []
        for ci, val in enumerate(row):
            if ci == 0:
                cells.append(f'<th scope="row">{esc(val)}</th>')
            elif ci < len(cols) and cols[ci].get("align") == "left":
                cells.append(f'<td class="td-inst">{esc(val)}</td>')
            else:
                cells.append(f"<td>{esc(val)}</td>")
        tbody_rows.append(f"<tr>{''.join(cells)}</tr>")

    return f"""  <section class="deck-scene is-regimes-scene" id="{esc(scene['id'])}" data-scene="{idx}" data-bg-key="{esc(scene.get('bg', 'halftone'))}" data-label="{idx + 1:02d} of {total:02d}: {esc(scene.get('cueLabel', 'Regimes'))}" data-nav="{esc(scene.get('navKey', scene['id']))}" aria-label="{esc(scene.get('ariaLabel', 'Regimes'))}">
    <div class="container">
      <div class="regimes-shell">
        <h2 class="ht-title" data-depth="1" tabindex="-1" lang="en">
          <span class="ht-line-serif">{esc(scene.get('titleSerif', ''))}</span>
          <span class="ht-line-sans">{esc(scene.get('titleSans', ''))}</span>
        </h2>
        <div class="ht-cards" data-depth="2">{"".join(stat_cards)}</div>
        <div class="regime-grid" data-depth="3">
          <div class="clean-card">
            <div class="card-head-row card-head-tight">
              <h3 class="card-h3 card-h3-sm">{esc(strat.get('title', ''))}</h3>
              <span class="footnote is-flush">{esc(strat.get('subtitle', ''))}</span>
            </div>
            <div class="strat-col-head" lang="en"><span>{esc(strat.get('leftCol', 'Regime · Success'))}</span><span>{esc(strat.get('rightCol', 'Failure Share'))}</span></div>
            {"".join(strat_rows)}
          </div>
          <div class="clean-card" lang="en">
            <div class="card-head-row card-head-tight">
              <h3 class="card-h3 card-h3-sm">{esc(tbl.get('title', ''))}</h3>
              <span class="footnote is-flush">{esc(tbl.get('subtitle', ''))}</span>
            </div>
            <p class="mob-scroll-hint" aria-hidden="true">← Scroll table horizontally →</p>
            <div class="table-wrap">
              <table class="data-table">
                <caption class="sr-only">{esc(tbl.get('title', 'Table'))}</caption>
                <thead><tr>{thead}</tr></thead>
                <tbody>{"".join(tbody_rows)}</tbody>
              </table>
            </div>
            {f'<p class="footnote" lang="zh-CN">{inline_md(tbl["footnote"])}</p>' if tbl.get("footnote") else ""}
          </div>
        </div>
      </div>
    </div>
  </section>"""


def format_quote_text(text: str, highlights: list[str], truncated: bool = False) -> str:
    out = esc(text)
    for phrase in highlights:
        p_esc = esc(phrase)
        if p_esc and p_esc in out:
            out = out.replace(p_esc, f'<span class="cot-em">{p_esc}</span>', 1)
    if truncated:
        out += ' <span class="cot-cut">CUT</span>'
    return out


def render_media_stage(media: dict[str, Any], is_default: bool, media_refs: dict[str, set[str]]) -> str:
    mtype = media.get("type", "svg")
    if mtype == "video":
        ep = media["ep"]
        dur = float(media["duration"])
        fps = media.get("fpsLabel", "20 fps")
        chapters = media.get("chapters", [{"round": 1, "label": "r01", "start": 0.0, "end": dur}])
        rounds = media.get("rounds", [{"r": c["round"], "s": c["start"], "e": c.get("end", dur)} for c in chapters])
        first_c = chapters[0]
        first_r = int(first_c["round"])
        first_t = float(first_c["start"])
        poster = media.get("poster", f"./posters/{ep}_r{first_r:02d}.jpg")
        media_refs["videos"].add(ep)
        media_refs["posters"].add(Path(poster).name)
        preload = "metadata" if is_default else "none"

        chap_btns, chap_ticks, base_ticks = [], [], []
        for ci, c in enumerate(chapters):
            rnum, ts_s, te_s, lbl = int(c["round"]), float(c["start"]), float(c.get("end", dur)), c["label"]
            pct = round(min(98.5, max(1.5, (ts_s / max(0.01, dur)) * 100.0)), 1)
            base_ticks.append({"r": rnum, "s": ts_s, "pct": pct})
            chap_ticks.append(f'<span class="vid-tick" style="left:{pct:.1f}%" title="r{rnum:02d} ({ts_s:.2f}s)"></span>')
            cls = "vid-btn is-primary" if ci == 0 else "vid-btn"
            pressed = "true" if ci == 0 else "false"
            c_poster = c.get("poster", poster)
            media_refs["posters"].add(Path(c_poster).name)
            chap_btns.append(
                f'<button type="button" class="{cls} vid-chap" data-ep="{esc(ep)}" data-dur="{dur:.2f}" '
                f'data-seek="{ts_s:.2f}" data-end="{te_s:.2f}" data-round="{rnum}" '
                f'data-poster="{esc(c_poster)}" aria-pressed="{pressed}" '
                f'aria-label="{esc(lbl)} ({ts_s:.2f}s), seek to round {rnum}">'
                f'{SVG_PLAY} {esc(lbl)} ({ts_s:.2f}s)</button>'
            )
        cam_left = media.get("camLeft", "View A")
        cam_right = media.get("camRight", "")
        cam_tags = f'<span class="cam-tag cam-left">{esc(cam_left)}</span>'
        if cam_right:
            cam_tags += f'<span class="cam-tag cam-right">{esc(cam_right)}</span>'
        hold_note = f'<p class="video-hold-note">{esc(media["holdNote"])}</p>' if media.get("holdNote") else ""
        return f"""<div class="video-stage pane-scroll" data-region-label="Video player for {esc(ep)}" data-ep="{esc(ep)}" data-duration="{dur:.2f}" data-fps-label="{esc(fps)}" data-rounds="{esc(json.dumps(rounds, separators=(',', ':')))}" data-ticks="{esc(json.dumps(base_ticks, separators=(',', ':')))}">
              <div class="video-bar" lang="en">
                <span class="video-badge">REC · {esc(ep)}</span>
                <span class="video-meta">{esc(fps)} · {dur:.2f}s</span>
              </div>
              <div class="video-frame">
                <video class="rollout-video" loop muted playsinline preload="{preload}" poster="{esc(poster)}" data-key-time="{first_t:.2f}">
                  <source src="./videos/{esc(ep)}.mp4" type="video/mp4">
                  <source src="./videos/{esc(ep)}.webm" type="video/webm">
                </video>
                <button type="button" class="vid-center-play" aria-label="Play video {esc(ep)}">{SVG_PLAY_LG}</button>
                <div class="cam-labels" aria-hidden="true" lang="en">{cam_tags}</div>
              </div>
              <div class="vid-dock" lang="en">
                <div class="vid-transport">
                  <button type="button" class="vid-play-btn" aria-label="Play video">{SVG_PLAY} Play</button>
                  <div class="vid-scrub-wrap">
                    <input type="range" class="vid-scrub" min="0" max="{dur:.2f}" step="0.05" value="{first_t:.2f}" aria-label="Seek timeline for {esc(ep)}" aria-valuetext="{first_t:.2f} seconds, round {first_r}">
                    <div class="vid-ticks" aria-hidden="true">{"".join(chap_ticks)}</div>
                  </div>
                  <span class="vid-timecode">{first_t:.2f}s / {dur:.2f}s · <strong>r{first_r:02d}</strong></span>
                </div>
                <div class="video-controls">
                  {"".join(chap_btns)}
                  <button type="button" class="vid-btn vid-replay" data-seek="0" aria-label="Replay from start">{SVG_REPLAY} Replay</button>
                  <button type="button" class="vid-btn vid-speed" data-speed="1" aria-label="1.0x playback speed">1.0x</button>
                </div>
                <div class="vid-status" aria-live="polite"></div>
              </div>
              <p class="video-caption">{inline_md(media.get("caption", ""))}</p>
              {hold_note}
            </div>"""

    if mtype == "image":
        src = media["src"]
        caption = media.get("caption", "")
        return (
            f'<div class="video-stage pane-scroll" data-region-label="{esc(media.get("title", "Visual evidence"))}">'
            f'<div class="video-bar" lang="en"><span class="video-badge">{esc(media.get("badge", "FIG"))}</span>'
            f'<span class="video-meta">{esc(media.get("meta", ""))}</span></div>'
            f'<div class="video-frame media-img-frame"><img src="{esc(src)}" alt="{esc(media.get("alt", caption))}"></div>'
            f'<p class="video-caption">{inline_md(caption)}</p></div>'
        )

    # Default: crisp vector SVG diagram + optional reference callout box
    ref_html = ""
    if media.get("note"):
        ref_html = f'<div class="ref-box"><p>{inline_md(media["note"])}</p></div>'
    return (
        f'<div class="viz-stage pane-scroll" data-region-label="{esc(media.get("title", "Diagram"))}">'
        f'<div class="viz-well">'
        f'<div class="viz-well-head" lang="en"><strong>{esc(media.get("title", "Diagram"))}</strong>'
        f'<span>{esc(media.get("meta", ""))}</span></div>'
        f'<div class="viz-scroll">{media.get("svg", "")}</div></div>'
        f"{ref_html}</div>"
    )


def render_quote_card(q: dict[str, Any], has_video: bool, ep_id: str) -> str:
    alert_cls = " is-alert" if q.get("alert") else ""
    rds = ",".join(str(x) for x in q.get("syncRounds", [q.get("round", 1)]))
    seek_rd = int(q.get("seekRound", q.get("round", 1)))
    header_label = esc(q.get("source", ""))
    code_label = esc(q.get("ref", ""))
    if has_video and q.get("clickableSeek", True):
        head_id = (
            f'<button type="button" class="cot-seek-btn" data-cot-seek-ep="{esc(ep_id)}" data-cot-seek-round="{seek_rd}" '
            f'title="Seek video to r{seek_rd:02d}">{SVG_PLAY}'
            f'{header_label} · <code>{code_label}</code></button>'
        )
    else:
        head_id = f'<span class="cot-id">{header_label} · <code>{code_label}</code></span>'
    tele_html = f'<div class="cot-tele">{inline_md(q["telemetry"])}</div>' if q.get("telemetry") else ""
    quote_body = format_quote_text(q["quote"], q.get("highlights", []), truncated=bool(q.get("truncated")))
    return (
        f'<div class="cot-block{alert_cls}" data-cot-ep="{esc(ep_id)}" data-cot-rounds="{esc(rds)}" lang="en">'
        f'<div class="cot-head">{head_id}<span class="cot-tag-out">{esc(q.get("tag", ""))}</span></div>'
        f"{tele_html}"
        f'<p class="cot-quote">“{quote_body}”</p>'
        f'<div class="cot-human-note" lang="zh-CN">{inline_md(q.get("analysis", ""))}</div>'
        f"</div>"
    )


def render_spotlight_scene(
    scene: dict[str, Any], idx: int, total: int, is_first_spotlight: bool, spotlight_intro: dict[str, str], media_refs: dict[str, set[str]]
) -> str:
    bp_key = scene.get("key", f"sp{idx}")
    cases = scene.get("cases", [])
    tabs_html, panels_html = [], []
    for ci, case in enumerate(cases):
        active = ci == 0
        tid = f"{bp_key}-t{ci + 1}"
        pid = f"{bp_key}-p{ci + 1}"
        tabs_html.append(
            f'<button type="button" class="case-tab{" is-active" if active else ""}" id="{tid}" role="tab" '
            f'aria-selected="{str(active).lower()}" aria-controls="{pid}" tabindex="{"0" if active else "-1"}" '
            f'data-tab="c{ci + 1}">{esc(case["tabLabel"])}</button>'
        )
        media = case.get("media", {})
        has_vid = media.get("type") == "video"
        ep_id = media.get("ep", "")
        left_html = render_media_stage(media, is_default=active, media_refs=media_refs)
        quotes_html = "".join(render_quote_card(q, has_vid, ep_id) for q in case.get("quotes", []))
        strip_html = ""
        if case.get("strip"):
            strip_html = f'<div class="bp-problem-strip"><span class="issue-dot" aria-hidden="true"></span><span>{inline_md(case["strip"])}</span></div>'
        right_html = (
            f'<div class="cot-col-wrap">'
            f'<div class="cot-col{" cot-stack" if len(case.get("quotes", [])) > 1 else ""} pane-scroll" '
            f'data-region-label="{esc(case["tabLabel"])} excerpts and analysis">{quotes_html}</div>'
            f"{strip_html}</div>"
        )
        panels_html.append(
            f'<div class="case-stage{" is-active" if active else ""}" id="{pid}" role="tabpanel" '
            f'aria-labelledby="{tid}" data-panel="c{ci + 1}">{left_html}{right_html}</div>'
        )

    mob_intro = ""
    if is_first_spotlight:
        mob_intro = (
            f'<div class="bp-mobile-intro"><h2 class="patterns-h2" lang="en">'
            f'<span class="patterns-h2-serif">{esc(spotlight_intro.get("serif", "Deep Dive"))}</span>'
            f'<span class="patterns-h2-sans">{esc(spotlight_intro.get("sans", "Spotlight Cases"))}</span>'
            f"</h2></div>"
        )

    article = f"""<article class="bp-card bp-paper-sheet" id="{esc(scene.get('articleId', scene['id']))}" data-bp="{esc(bp_key)}" data-depth="2">
          {TORN_TOP_SVG}
          <div class="bp-sheet-inner">
            <div class="bp-head">
              <div class="bp-head-left">
                <span class="bp-num" lang="en">{esc(scene.get('badge', 'CASE'))}</span>
                <h3 class="bp-title" tabindex="-1">{esc(scene['title'])}</h3>
              </div>
              <span class="bp-pill" lang="en">{esc(scene.get('pill', ''))}</span>
            </div>
            <p class="bp-lead">{inline_md(scene.get('lead', ''))}</p>
            <div class="case-tabs" role="tablist" aria-label="{esc(scene.get('badge', 'Spotlight'))} cases" lang="en">{"".join(tabs_html)}</div>
            {"".join(panels_html)}
          </div>
          {TORN_BOT_SVG}
        </article>"""

    group_attr = f' data-group="{esc(scene.get("group", "spotlight"))}"'
    return f"""  <section class="deck-scene is-bp-scene has-group-chrome" id="{esc(scene['id'])}" data-scene="{idx}" data-bg-key="{esc(scene.get('bg', 'skyblue'))}" data-spotlight="true"{group_attr} data-label="{idx + 1:02d} of {total:02d}: {esc(scene.get('cueLabel', scene.get('badge', 'Spotlight')))}" data-nav="{esc(scene.get('navKey', scene['id']))}" aria-label="{esc(scene['title'])}">
    <div class="container">
      {mob_intro}
      {article}
    </div>
  </section>"""


def build_forest_svgs(rows: list[dict[str, Any]], domain: tuple[float, float]) -> tuple[str, str]:
    lo_dom, hi_dom = domain
    n = len(rows)

    def _render(svg_id: str, cls: str, vw: int, lbl_x: float, x_min: float, x_max: float, row_h: float, font_sz: float) -> str:
        top_pad = 16.0
        vh = int(top_pad + n * row_h + 26)

        def sx(v: float) -> float:
            clamped = max(lo_dom, min(hi_dom, v))
            return x_min + ((clamped - lo_dom) / max(1e-6, hi_dom - lo_dom)) * (x_max - x_min)

        x_zero = sx(0.0)
        parts = [
            f'<svg class="forest-svg {cls}" id="{svg_id}" viewBox="0 0 {vw} {vh}" role="listbox" '
            f'aria-label="Matched Fail minus Win effect sizes with 95% confidence intervals. Use Up and Down arrow keys to sync with table.">',
            '<g aria-hidden="true">',
            f'<line x1="{x_zero:.1f}" y1="{top_pad - 6:.1f}" x2="{x_zero:.1f}" y2="{top_pad + n * row_h:.1f}" stroke="#111318" stroke-width="1" stroke-dasharray="3 3" stroke-opacity="0.55"/>',
        ]
        for tick in [lo_dom, 0.0, hi_dom / 2.0, hi_dom]:
            tx = sx(tick)
            t_lbl = f"+{int(tick)}" if tick > 0 else (f"−{int(abs(tick))}" if tick < 0 else "0")
            parts.append(f'<text x="{tx:.1f}" y="{vh - 6:.1f}" text-anchor="middle" fill="#585C65" font-size="{font_sz}">{t_lbl}</text>')
        parts.append("</g>")

        for i, r in enumerate(rows):
            y = top_pad + i * row_h + row_h * 0.5
            sig = bool(r.get("sig"))
            col = "#C96442" if sig else "#66707E"
            x_lo, x_pt, x_hi = sx(float(r["ciLo"])), sx(float(r["delta"])), sx(float(r["ciHi"]))
            d_str = f'+{r["delta"]:.1f}' if r["delta"] >= 0 else f'−{abs(r["delta"]):.1f}'
            parts.append(
                f'<g class="fp-row" role="option" tabindex="{"0" if i == 0 else "-1"}" aria-selected="false" '
                f'data-metric="{esc(r["key"])}" aria-label="{esc(r["label"])}: {d_str} pp, 95% CI {r["ciLo"]:.1f} to {r["ciHi"]:.1f}">'
                f'<rect class="fp-row-bg" x="2" y="{y - row_h * 0.48:.1f}" width="{vw - 4}" height="{row_h * 0.96:.1f}" rx="4" fill="transparent"/>'
                f'<text x="{lbl_x - 8:.1f}" y="{y + 4:.1f}" text-anchor="end" fill="#1D1E20" font-size="{font_sz}">{esc(r["label"])}</text>'
                f'<line x1="{x_lo:.1f}" y1="{y:.1f}" x2="{x_hi:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="2.2" stroke-linecap="round"/>'
                f'<circle cx="{x_pt:.1f}" cy="{y:.1f}" r="4.0" fill="{col}"/>'
                f'<text x="{x_max + 8:.1f}" y="{y + 4:.1f}" text-anchor="start" fill="{col}" font-size="{font_sz}" font-weight="600">{d_str}</text>'
                f"</g>"
            )
        parts.append("</svg>")
        return "".join(parts)

    desk = _render("forestSvg", "svg-desktop", 524, 178.0, 186.0, 466.0, 28.0, 12.0)
    mob = _render("forestSvgMob", "svg-mobile", 340, 122.0, 130.0, 294.0, 26.0, 10.5)
    return desk, mob


def render_audit_scene(scene: dict[str, Any], idx: int, total: int, scene_id_to_idx: dict[str, int]) -> str:
    forest = scene.get("forest", [])
    domain = tuple(scene.get("forestDomain", [-6.0, 24.0]))
    desk_svg, mob_svg = build_forest_svgs(forest, (float(domain[0]), float(domain[1])))

    nonpp = "".join(
        f'<div class="nonpp-tile{" is-sig" if t.get("sig") else ""}">'
        f'<div class="nonpp-k"><span>{esc(t["name"])}</span><span>{esc(t["badge"])}</span></div>'
        f'<div class="nonpp-val"><span>{esc(t["val"])}</span><span class="nonpp-ci">{esc(t["ci"])}</span></div></div>'
        for t in scene.get("metricTiles", [])
    )

    tbl = scene.get("table", {})
    thead = "".join(f'<th scope="col">{esc(h)}</th>' for h in tbl.get("headers", []))
    trows = []
    for ri, r in enumerate(tbl.get("rows", [])):
        key_attr = f' data-metric="{esc(r["key"])}" tabindex="{"0" if ri == 0 else "-1"}"' if r.get("key") else ""
        cells = [f'<th scope="row">{esc(r["cells"][0])}</th>'] + [f"<td>{esc(c)}</td>" for c in r["cells"][1:]]
        trows.append(f"<tr{key_attr}>{''.join(cells)}</tr>")

    cta_html = ""
    if scene.get("cta"):
        c = scene["cta"]
        t_idx = scene_id_to_idx.get(c["target"], 0)
        cta_html = f'<a class="af-btn" href="#{esc(c["target"])}" data-goto-scene="{t_idx}" lang="en">{esc(c["label"])}</a>'

    return f"""  <section class="deck-scene" id="{esc(scene['id'])}" data-scene="{idx}" data-bg-key="{esc(scene.get('bg', 'ice'))}" data-label="{idx + 1:02d} of {total:02d}: {esc(scene.get('cueLabel', 'Audit'))}" data-nav="{esc(scene.get('navKey', scene['id']))}" aria-label="{esc(scene['title'])}">
    <div class="container">
      <div class="case-showcase pane-scroll" data-depth="2" data-region-label="{esc(scene['title'])}">
        <div class="case-top">
          <h2 class="case-h2" tabindex="-1" lang="en">{esc(scene['title'])}</h2>
          {cta_html}
        </div>
        <div class="matched-grid">
          <div class="forest-box" lang="en">
            <div class="card-head-row card-head-tight matched-head-row">
              <h3 class="card-h3 card-h3-sm">{esc(scene.get('forestTitle', 'Matched Δ (95% CI)'))}</h3>
              <span class="footnote is-flush">Arrow keys / hover sync</span>
            </div>
            {desk_svg}{mob_svg}
            {f'<div class="nonpp-grid">{nonpp}</div>' if nonpp else ""}
            {f'<div class="zh-note-box" lang="zh-CN">{inline_md(scene["note"])}</div>' if scene.get("note") else ""}
          </div>
          <div class="forest-box" id="matchedTableCard" lang="en">
            <div class="card-head-row card-head-tight matched-head-row">
              <h3 class="card-h3 card-h3-sm">{esc(tbl.get('title', 'Matched Controls'))}</h3>
              <span class="footnote is-flush">{esc(tbl.get('subtitle', ''))}</span>
            </div>
            <p class="mob-scroll-hint" aria-hidden="true">← Scroll table horizontally →</p>
            <div class="table-wrap">
              <table class="data-table matched-table" id="matchedTable">
                <caption class="sr-only">{esc(tbl.get('title', 'Audit Table'))}</caption>
                <thead><tr>{thead}</tr></thead>
                <tbody>{"".join(trows)}</tbody>
              </table>
            </div>
            {f'<p class="footnote">{esc(tbl["footnote"])}</p>' if tbl.get("footnote") else ""}
          </div>
        </div>
      </div>
    </div>
  </section>"""


def render_synthesis_scene(scene: dict[str, Any], idx: int, total: int) -> str:
    cols = scene.get("columns", [])
    rows = scene.get("rows", [])
    pills = ['<button type="button" class="mx-pill" data-mx="all" aria-controls="mxTable targetCards" aria-pressed="true">All</button>']
    for r in rows:
        pills.append(
            f'<button type="button" class="mx-pill" data-mx="{esc(r["key"])}" aria-controls="mxTable targetCards" aria-pressed="false">{esc(r["code"])}</button>'
        )

    col_heads = "".join(
        f'<th scope="col" class="col-c"><span class="mx-col-stack"><span>{esc(c["id"])}</span><span>{esc(c["short"])}</span></span></th>'
        for c in cols
    )
    row_htmls = []
    for r in rows:
        prims = set(r.get("primary", []))
        secs = set(r.get("secondary", []))
        dots = []
        for c in cols:
            cid = c["id"]
            if cid in prims:
                dots.append('<td class="mx-dot-cell"><span class="dot-solid" aria-hidden="true"></span><span class="sr-only">Primary driver</span></td>')
            elif cid in secs:
                dots.append('<td class="mx-dot-cell"><span class="dot-ring" aria-hidden="true"></span><span class="sr-only">Secondary driver</span></td>')
            else:
                dots.append('<td class="mx-dot-cell"><span aria-hidden="true">–</span><span class="sr-only">Not a driver</span></td>')
        row_htmls.append(
            f'<tr data-mx-row="{esc(r["key"])}" data-primary="{esc(" ".join(r.get("primary", [])))}" '
            f'data-secondary="{esc(" ".join(r.get("secondary", [])))}" data-announce="{esc(r.get("announce", r["name"]))}">'
            f'<th scope="row"><button type="button" class="mx-row-btn" aria-controls="targetCards" aria-pressed="false">'
            f'<span class="mx-bp-line"><span class="mx-bp-id">{esc(r["code"])}</span>'
            f'<span class="mx-bp-name" lang="zh-CN">{esc(r["name"])}</span></span>'
            f'<span class="mx-bp-sig">{esc(r.get("signal", ""))}</span></button></th>'
            f'{"".join(dots)}</tr>'
        )

    target_cards = []
    for t in scene.get("targets", []):
        focus_cls = " is-bottleneck" if t.get("featured") else ""
        pill = f'<span class="tc-pill">{esc(t["badge"])}</span>' if t.get("badge") else ""
        target_cards.append(
            f'<div class="target-card{focus_cls} float-card" data-prob="{esc(t["id"])}">'
            f'<div class="tc-head"><h3 class="tc-title">{esc(t["title"])}</h3>'
            f'<span class="tc-left" lang="en">{pill}'
            f'<span class="tc-role-tag is-prim">Primary match</span>'
            f'<span class="tc-role-tag is-sec">Secondary match</span>'
            f'<span class="tc-stat">{esc(t.get("stat", ""))}</span></span></div>'
            f'<p class="tc-desc">{inline_md(t["desc"])}</p></div>'
        )

    return f"""  <section class="deck-scene" id="{esc(scene['id'])}" data-scene="{idx}" data-bg-key="{esc(scene.get('bg', 'white'))}" data-label="{idx + 1:02d} of {total:02d}: {esc(scene.get('cueLabel', 'Core Problems'))}" data-nav="{esc(scene.get('navKey', scene['id']))}" aria-label="{esc(scene.get('title', 'Core Problems'))}">
    <div class="container">
      <div class="synth-split">
        <div class="matrix-box glass-sheen" data-depth="2" lang="en">
          <h2 class="card-h3 card-h3-lg" tabindex="-1">{esc(scene['title'])}</h2>
          <div class="mx-bar-row">
            <div class="mx-pills" role="group" aria-label="Filter Synthesis Matrix">{"".join(pills)}</div>
            <span class="mx-filter-chip" id="mxFilterChip">
              <span id="mxChipText">Focused</span>
              <button type="button" class="mx-chip-btn" id="mxChipJump">Open stage ↑</button>
              <button type="button" class="mx-chip-btn" id="mxChipReset">Reset</button>
            </span>
          </div>
          <div class="mx-legend">
            <span><span class="dot-solid" aria-hidden="true"></span>Primary</span>
            <span><span class="dot-ring" aria-hidden="true"></span>Secondary</span>
            <span>– None</span>
          </div>
          <table class="mx-table" id="mxTable">
            <caption class="sr-only">{esc(scene['title'])}</caption>
            <thead><tr><th scope="col">{esc(scene.get('rowHeader', 'Pattern'))}</th>{col_heads}</tr></thead>
            <tbody>{"".join(row_htmls)}</tbody>
          </table>
          {f'<div class="mx-takeaway" lang="zh-CN">{inline_md(scene["takeaway"])}</div>' if scene.get("takeaway") else ""}
        </div>
        <div class="synth-right" data-depth="3">
          <p class="synth-lead">{inline_md(scene.get('lead', ''))}</p>
          <div class="target-cards" id="targetCards">{"".join(target_cards)}</div>
        </div>
      </div>
    </div>
  </section>"""


def build_embedded_media_json(base_dir: Path, media_refs: dict[str, set[str]], embed: bool) -> str:
    payload: dict[str, dict[str, str]] = {"videos": {}, "posters": {}}
    if not embed:
        return json.dumps(payload, separators=(",", ":"))
    for ep in sorted(media_refs["videos"]):
        vp = base_dir / "videos" / f"{ep}.mp4"
        if vp.exists():
            payload["videos"][ep] = base64.b64encode(vp.read_bytes()).decode("ascii")
    for pname in sorted(media_refs["posters"]):
        pp = base_dir / "posters" / pname
        if pp.exists():
            payload["posters"][pname] = base64.b64encode(pp.read_bytes()).decode("ascii")
    return json.dumps(payload, separators=(",", ":"))


def render_bento_scene(scene: dict[str, Any], idx: int, total: int, scene_id_to_idx: dict[str, int]) -> str:
    """3-Pillar visual Bento Dashboard with metric bars + bottom 2-column forensic ribbon."""
    tone_cls = {"cobalt": "bento-card--cobalt", "warn": "bento-card--warn", "slate": "bento-card--slate"}
    cards_html = []
    for c in scene.get("pillars", []):
        tcls = tone_cls.get(c.get("tone", "cobalt"), "bento-card--cobalt")
        bars = []
        for b in c.get("bars", []):
            col = "#B04A2B" if b.get("tone") == "warn" else ("#111318" if b.get("tone") == "dark" else "#1F53BD")
            bars.append(
                f'<div class="bento-bar-lbl"><span>{esc(b["label"])}</span><strong>{esc(b.get("value", ""))}</strong></div>'
                f'<div class="bento-track"><div class="bento-fill" style="width:{float(b.get("pct", 0)):.1f}%;background:{col}"></div></div>'
            )
        val_style = ' style="color:var(--accent-text)"' if c.get("tone") == "warn" else ""
        sub_span = f' <span style="font-size:0.84rem;font-weight:500;color:var(--secondary)">{esc(c["unit"])}</span>' if c.get("unit") else ""
        cards_html.append(
            f'<div class="bento-card {tcls}">'
            f'<div><div class="bento-k">{esc(c.get("kicker", ""))}</div>'
            f'<div class="bento-big"{val_style}>{esc(c.get("stat", ""))}{sub_span}</div></div>'
            f'<div class="bento-bar-row">{"".join(bars)}</div>'
            f'<p style="margin:0;font-size:0.78rem;line-height:1.48;color:var(--secondary)">{inline_md(c.get("desc", ""))}</p>'
            f'</div>'
        )
    ribbon_html = []
    for rb in scene.get("ribbon", []):
        cta_btn = ""
        if rb.get("cta"):
            t_idx = scene_id_to_idx.get(rb["cta"]["target"], 0)
            cta_btn = f'<div style="margin-top:8px"><a class="af-btn" href="#{esc(rb["cta"]["target"])}" data-goto-scene="{t_idx}">{esc(rb["cta"]["label"])}</a></div>'
        ribbon_html.append(f'<div class="ribbon-box">{inline_md(rb.get("text", ""))}{cta_btn}</div>')
    title_tone = " is-warm" if scene.get("titleTone") == "warm" else (" is-obsidian" if scene.get("titleTone") == "obsidian" else "")
    badge_html = f'<span class="soft-badge soft-badge--warn">{esc(scene["badge"])}</span>' if scene.get("badge") else ""
    grp = f' data-group="{esc(scene["group"])}"' if scene.get("group") else ""
    grp_cls = " has-group-chrome" if scene.get("group") else ""
    return f"""  <section class="deck-scene{grp_cls}" id="{esc(scene['id'])}" data-scene="{idx}" data-bg-key="{esc(scene.get('bg', 'ice'))}"{grp} data-label="{idx + 1:02d} of {total:02d}: {esc(scene.get('cueLabel', scene.get('title', 'Bento')))}" data-nav="{esc(scene.get('navKey', scene['id']))}" aria-label="{esc(scene.get('title', 'Bento'))}">
    <div class="container">
      <div class="stage-card">
        <div class="meth-float-head">
          <h2 class="meth-3d-title{title_tone}" tabindex="-1" lang="en">{esc(scene.get('title', 'OVERVIEW'))}</h2>
          <span class="meth-index-pill" lang="en"><span class="pill-accent">{esc(scene.get('pillTag', 'DATA'))}</span> {idx + 1:02d} / {total:02d}</span>
        </div>
        <div class="stage-subbar">
          <p class="stage-subtitle">{esc(scene.get('subtitle', ''))}</p>
          {badge_html}
        </div>
        <div class="bento-3">{"".join(cards_html)}</div>
        {f'<div class="forensic-ribbon">{"".join(ribbon_html)}</div>' if ribbon_html else ''}
      </div>
    </div>
  </section>"""


def render_timeline_sweep_scene(scene: dict[str, Any], idx: int, total: int) -> str:
    """Top 2-column visual/table split over bottom 3-stage horizontal roadmap timeline."""
    tbl = scene.get("table", {})
    thead = "".join(f'<th scope="col">{esc(h)}</th>' for h in tbl.get("headers", []))
    trows = "".join(
        f'<tr{" class=\"is-selected\"" if r.get("highlight") else ""}>' + "".join(f'<td>{inline_md(c)}</td>' for c in r["cells"]) + "</tr>"
        for r in tbl.get("rows", [])
    )
    stages = []
    for st in scene.get("stages", []):
        st_cls = " tl-stage--warn" if st.get("tone") == "warn" else (" tl-stage--slate" if st.get("tone") == "slate" else "")
        stages.append(
            f'<div class="tl-stage{st_cls}">'
            f'<div style="font-family:var(--font-mono);font-size:0.65rem;font-weight:700;color:var(--cobalt)">{esc(st.get("kicker", ""))}</div>'
            f'<strong style="font-size:0.88rem">{inline_md(st.get("title", ""))}</strong>'
            f'<p style="margin:0;font-size:0.78rem;line-height:1.48;color:var(--secondary)">{inline_md(st.get("desc", ""))}</p></div>'
        )
    left_box = (
        f'<div class="white-subcard" style="display:flex;flex-direction:column;justify-content:space-between;gap:8px">'
        f'<div style="font-weight:600;font-size:0.88rem">{esc(scene.get("leftTitle", ""))}</div>'
        f'<div>{scene.get("leftSvg", "")}</div>'
        f'<p style="margin:0;font-size:0.76rem;line-height:1.46;color:var(--secondary)">{inline_md(scene.get("leftNote", ""))}</p></div>'
    )
    right_box = (
        f'<div class="white-subcard" style="display:flex;flex-direction:column;justify-content:space-between;gap:8px">'
        f'<div class="table-wrap"><table class="data-table"><thead><tr>{thead}</tr></thead><tbody>{trows}</tbody></table></div>'
        f'<p style="margin:0;font-size:0.76rem;line-height:1.46;color:var(--secondary)">{inline_md(tbl.get("note", ""))}</p></div>'
    )
    title_tone = " is-obsidian" if scene.get("titleTone", "obsidian") == "obsidian" else (" is-warm" if scene.get("titleTone") == "warm" else "")
    grp = f' data-group="{esc(scene["group"])}"' if scene.get("group") else ""
    grp_cls = " has-group-chrome" if scene.get("group") else ""
    return f"""  <section class="deck-scene{grp_cls}" id="{esc(scene['id'])}" data-scene="{idx}" data-bg-key="{esc(scene.get('bg', 'method'))}"{grp} data-label="{idx + 1:02d} of {total:02d}: {esc(scene.get('cueLabel', scene.get('title', 'Roadmap')))}" data-nav="{esc(scene.get('navKey', scene['id']))}" aria-label="{esc(scene.get('title', 'Roadmap'))}">
    <div class="container">
      <div class="stage-card">
        <div class="meth-float-head">
          <h2 class="meth-3d-title{title_tone}" tabindex="-1" lang="en">{esc(scene.get('title', 'ROADMAP'))}</h2>
          <span class="meth-index-pill" lang="en"><span class="pill-accent">{esc(scene.get('pillTag', 'PLAN'))}</span> {idx + 1:02d} / {total:02d}</span>
        </div>
        <div class="stage-subbar">
          <p class="stage-subtitle">{esc(scene.get('subtitle', ''))}</p>
          {f'<span class="soft-badge soft-badge--yellow">{esc(scene["badge"])}</span>' if scene.get("badge") else ''}
        </div>
        <div class="sens-top-split">{left_box}{right_box}</div>
        <div class="timeline-3">{"".join(stages)}</div>
      </div>
    </div>
  </section>"""


def compile_deck(config_path: Path, out_path: Path, embed_media: bool = False, strict: bool = True) -> Path:
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    scenes = cfg["scenes"]
    total = len(scenes)
    scene_id_to_idx = {s["id"]: i for i, s in enumerate(scenes)}

    # Build centered floating Apple Glass switcher pills for ANY named scene group (flexible N groups!)
    groups: dict[str, list[int]] = {}
    for i, s in enumerate(scenes):
        g = s.get("group") or ("spotlight" if s.get("type") == "spotlight" else None)
        if g:
            groups.setdefault(g, []).append(i)
    synth_idx = next((i for i, s in enumerate(scenes) if s.get("type") == "synthesis"), -1)

    group_chromes = []
    for gname, indices in groups.items():
        if len(indices) < 2:
            continue
        sp_btns = []
        for k, si in enumerate(indices):
            sc = scenes[si]
            active = k == 0
            sp_btns.append(
                f'        <button type="button" class="bp-tab-btn{" is-active" if active else ""}" '
                f'data-bp-jump="{si}" data-bp-key="{esc(sc.get("key", f"sp{si}"))}" '
                f'aria-pressed="{str(active).lower()}">{esc(sc.get("switcherLabel", sc.get("badge", f"Slide {k + 1}")))}</button>'
            )
        group_chromes.append(
            f'  <div class="bp-deck-chrome" data-group-chrome="{esc(gname)}" lang="en">\n'
            f'    <div class="bp-deck-chrome-inner">\n'
            f'      <div class="bp-filter-bar" role="group" aria-label="Switch {esc(gname)} slide">\n'
            + "\n".join(sp_btns)
            + "\n      </div>\n    </div>\n  </div>"
        )
    spotlight_chrome = "\n".join(group_chromes)

    # Top nav + mobile drawer (dynamic N scenes, zero bottom/right rails)
    nav_items = cfg.get("nav", [])
    top_nav_links = []
    for ni, item in enumerate(nav_items):
        t_idx = scene_id_to_idx.get(item["target"], 0)
        act = ' class="is-active"' if ni == 0 else ""
        top_nav_links.append(
            f'      <a href="#{esc(item["target"])}" data-goto-scene="{t_idx}"{act}>{esc(item["label"])}</a>'
        )

    mob_links = []
    hash_to_scene: dict[str, int] = {}
    scene_to_hash: list[str] = []

    for i, sc in enumerate(scenes):
        sid = sc["id"]
        lbl = sc.get("cueLabel", sid)
        scene_to_hash.append(f"#{sid}")
        hash_to_scene[f"#{sid}"] = i
        if sc.get("articleId"):
            hash_to_scene[f"#{sc['articleId']}"] = i
        mob_links.append(f'  <a href="#{esc(sid)}" data-goto-scene="{i}">{i + 1:02d} · {esc(sc.get("mobileLabel", lbl))}</a>')

    # Matrix metadata for synthesis <-> spotlight deep linking
    matrix_scene_map: dict[str, int] = {}
    matrix_label_map: dict[str, str] = {}
    if synth_idx >= 0:
        for r in scenes[synth_idx].get("rows", []):
            key = r["key"]
            target_id = r.get("targetScene", "")
            if target_id in scene_id_to_idx:
                matrix_scene_map[key] = scene_id_to_idx[target_id]
            matrix_label_map[key] = r.get("code", key.upper())
            hash_to_scene[f"#bp={key}"] = synth_idx

    media_refs: dict[str, set[str]] = {"videos": set(), "posters": set()}
    sp_intro = cfg.get("spotlightIntro", {"serif": "Deep Dive", "sans": "Spotlight Cases"})
    rendered_scenes = []
    seen_first_sp = False
    for i, sc in enumerate(scenes):
        stype = sc.get("type", "custom")
        if stype == "hero":
            rendered_scenes.append(render_hero_scene(sc, i, total, scene_id_to_idx))
        elif stype == "bento":
            rendered_scenes.append(render_bento_scene(sc, i, total, scene_id_to_idx))
        elif stype == "benchmarks":
            rendered_scenes.append(render_benchmarks_scene(sc, i, total, scene_id_to_idx))
        elif stype == "regimes":
            rendered_scenes.append(render_regimes_scene(sc, i, total))
        elif stype == "spotlight":
            rendered_scenes.append(render_spotlight_scene(sc, i, total, not seen_first_sp, sp_intro, media_refs))
            seen_first_sp = True
        elif stype == "audit":
            rendered_scenes.append(render_audit_scene(sc, i, total, scene_id_to_idx))
        elif stype == "synthesis":
            rendered_scenes.append(render_synthesis_scene(sc, i, total))
        elif stype == "timeline_sweep":
            rendered_scenes.append(render_timeline_sweep_scene(sc, i, total))
        else:
            grp = f' data-group="{esc(sc["group"])}"' if sc.get("group") else ""
            grp_cls = " has-group-chrome" if sc.get("group") else ""
            rendered_scenes.append(
                f'  <section class="deck-scene{grp_cls}" id="{esc(sc["id"])}" data-scene="{i}" data-bg-key="{esc(sc.get("bg", "white"))}"{grp} '
                f'data-label="{i + 1:02d} of {total:02d}: {esc(sc.get("cueLabel", "Section"))}" '
                f'data-nav="{esc(sc.get("navKey", sc["id"]))}"><div class="container">{sc.get("html", "")}</div></section>'
            )

    deck_meta = {
        "synthesisScene": synth_idx,
        "hashToScene": hash_to_scene,
        "sceneToHash": scene_to_hash,
        "matrixSceneMap": matrix_scene_map,
        "matrixLabelMap": matrix_label_map,
    }

    css_text = DECK_CSS.read_text(encoding="utf-8")
    css_text = css_text.replace("__BAND_HALFTONE__", data_uri(HALFTONE_PNG, "image/png"))

    out_html = TEMPLATE_HTML.read_text(encoding="utf-8")
    replacements = {
        "__HTML_LANG__": esc(cfg.get("lang", "zh-CN")),
        "__META_DESCRIPTION__": esc(cfg.get("description", "")),
        "__PAGE_TITLE__": esc(cfg.get("title", "Interactive Showcase")),
        "__BUNDLED_FONTS__": build_font_css(),
        "__DECK_CSS__": css_text,
        "__FIRST_SCENE_ID__": esc(scenes[0]["id"]),
        "__WORDMARK__": esc(cfg.get("wordmark", "Showcase")),
        "__TOP_NAV_LINKS__": "\n".join(top_nav_links),
        "__MOB_NAV_LINKS__": "\n".join(mob_links),
        "__TOTAL_PADDED__": f"{total:02d}",
        "__SPOTLIGHT_CHROME__": spotlight_chrome,
        "__SCENES_HTML__": "\n\n".join(rendered_scenes),
        "__DECK_META_JSON__": json.dumps(deck_meta, separators=(",", ":")),
        "__EMBEDDED_MEDIA_JSON__": build_embedded_media_json(config_path.parent, media_refs, embed_media),
        "__DECK_JS__": DECK_JS.read_text(encoding="utf-8"),
    }
    for key, val in replacements.items():
        out_html = out_html.replace(key, val)

    if strict:
        assert "--slate: #3F4A59" in out_html, "Missing --slate token"
        assert "<svg" in out_html, "Missing vector SVG elements"
        for cls in (".bento-3", ".timeline-3", ".sens-top-split", ".white-subcard"):
            assert cls in out_html, f"Missing required layout class: {cls}"
        if any(sc.get("type") == "bento" for sc in scenes):
            assert 'class="bento-3"' in out_html, "Bento renderer did not emit class=\"bento-3\""
        if any(sc.get("type") == "timeline_sweep" for sc in scenes):
            assert 'class="timeline-3"' in out_html, "Timeline-sweep renderer did not emit class=\"timeline-3\""
        for sfx in ("rail", "cue", "runway"):
            assert f"deck-{sfx}" not in out_html, f"Removed legacy element still present: deck-{sfx}"
        assert "#3B6E63" not in out_html, "Green UI accent prohibited"
        assert "<footer" not in out_html, "Footer prohibited in product-showcase deck"
        assert "http://" not in out_html and "https://" not in out_html, "External URL found in offline HTML"
        for tok in replacements:
            assert tok not in out_html, f"Unreplaced placeholder: {tok}"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_html, encoding="utf-8")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile a JSON deck config into a standalone Liquid Glass showcase HTML.")
    parser.add_argument("config", nargs="?", default=str(KIT_DIR / "deck.config.json"), help="Path to deck.config.json")
    parser.add_argument("-o", "--output", default=str(KIT_DIR / "dist" / "index.html"), help="Output HTML path")
    parser.add_argument("--embed-media", action="store_true", help="Base64-inline referenced local videos/*.mp4 and posters/*.jpg")
    parser.add_argument("--no-strict", action="store_true", help="Skip strict offline/hygiene assertions")
    args = parser.parse_args()

    out = compile_deck(Path(args.config).resolve(), Path(args.output).resolve(), embed_media=args.embed_media, strict=not args.no_strict)
    print(f"Built {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
