# Reusable Technical Blog Template Kit

This directory is the canonical, ready-to-copy blog design system and static builder bundled with the `technical-blog-writing` skill. **Agents must reuse or copy these files instead of rebuilding HTML/CSS/JS blog layouts from scratch.**

## What Is Included

- `blogs/blog.css` & `assets/site.css` — Unified 4-theme editorial design system:
  - **Nocturne** (warm dark, default), **Paper** (warm archival), **Ink** (Swiss monochrome), and **Grid** (engineering blueprint)
  - Tactile sliding-thumb theme dock with View-Transition radial curtain wipe
  - Warm human proportional typography (450–650 weights), exhibition figure frames with 2× lightbox zoom, `<details class="deep-dive">` smooth drawers, and responsive mobile tables/equations
- `assets/site.js` & `scripts/build-blogs.cjs` — Interactive enhancements & static compiler:
  - Twinkling interactive constellation starfield `<canvas>` in both homepage and blog heroes (`#hero-field`, `#blog-hero-field`), auto-paused off-screen
  - Default English blog index (`/blogs/`) + Chinese index (`/blogs/zh/`), category filter chips (`All / Empirical Audit / Research Proposal / Mechanism Review`)
  - Strict KaTeX 0.19.1 math rendering (`$...$` inline, `$$...$$` numbered display equations with scroll cues), sticky TOC rail with live `% read` + remaining minutes, Prev/Next essay pager, click-to-copy `#` anchors, code copy buttons, and `⌘K` Command Palette
  - Automatic sync of homepage `<!-- AUTO:LATEST_WRITING_START -->` and `assets/site.js` `/* AUTO:CMD_POSTS_START */` blocks from `blogs/posts.json`
- `blogs/_templates/{audit,proposal,review}.{zh,en}.md` — 6 pre-linted bilingual starters matching Templates A, B, and C in `technical-blog-writing`
- `scripts/new-post.cjs` — One-command bilingual post scaffolder

## Workflow 1: Add a New Post to an Existing Site (e.g., `joesun-421.github.io`)

```bash
# 1. Scaffold ZH + EN drafts and prepend metadata to blogs/posts.json
node scripts/new-post.cjs \
  --slug my-new-post \
  --type proposal \
  --title "中文标题" \
  --title-en "English Title" \
  --summary "一句中文摘要。" \
  --summary-en "One-sentence English summary."

# 2. Edit blogs/my-new-post/source.md and blogs/my-new-post/source.en.md
#    Put local figures or videos inside blogs/my-new-post/assets/

# 3. Lint both Markdown sources with the skill's pre-flight gate
python3 ../../scripts/check_blog.py blogs/my-new-post/source.md
python3 ../../scripts/check_blog.py blogs/my-new-post/source.en.md

# 4. Compile all blog HTML pages + auto-sync index.html & assets/site.js
node scripts/build-blogs.cjs
```

## Workflow 2: Bootstrap a Brand-New Blog Repository

1. Copy `assets/`, `blogs/`, `scripts/`, and `package.json` from this folder into the target project root.
2. Install compiler dependencies: `npm install` (installs `marked` and `katex`).
3. Copy KaTeX stylesheet & fonts into `assets/vendor/katex-0.19.1/` (e.g., `cp -R node_modules/katex/dist assets/vendor/katex-0.19.1`), or update the `<link rel="stylesheet" href="...katex.min.css">` path in `scripts/build-blogs.cjs`. (`Cormorant Garamond` is optional and degrades gracefully to system serif fonts.)
4. Customize site constants at the top of `scripts/build-blogs.cjs` (`site`, `UI`, `FAVICON`, brand monogram, author name, and footer links).
5. Run `node scripts/new-post.cjs --slug first-post --type audit` followed by `node scripts/build-blogs.cjs`.
