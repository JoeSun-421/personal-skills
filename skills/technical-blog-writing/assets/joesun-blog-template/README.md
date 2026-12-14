# JoeSun Editorial Blog Template (`joesun-blog-template`)

基于 Aetherfield 杂志级视觉语言（天蓝→暖米渐变 Hero、`Radio Canada Big` + `Source Serif Pro` + `Geist Mono` 三字体体系、蓝底锯齿邮票头 Journal、`#F6F8FB` 冰云卡片、`#FFF546` 巨字页脚与硬朗等宽方形按钮），彻底剥离闭源运行时与 SaaS 商业占位内容，重构为**属于 JoeSun 的零依赖、纯离线、Markdown 驱动个人研究与技术博客模板**。

---

## 目录结构

```text
joesun-blog-template/
├── site.config.json        # 全站唯一配置文件（个人信息、Hero、研究支柱、精选卡片、项目列表、页脚）
├── build.py                # 零外部依赖 Python 3 静态生成器（Markdown -> dist/）
├── serve.py                # 一键构建 + 本地预览服务器（默认 127.0.0.1:4321）
├── posts/                  # Markdown 博客源目录
│   ├── 01-rua-cot-bad-patterns.md
│   ├── 02-pear-libero400-forensics.md
│   ├── 03-building-reliable-sim2real.md
│   └── _template.md        # 新文章脚手架模板（draft: true，默认不发布）
├── assets/
│   ├── css/                # fonts.css / tokens.css / base.css / pages.css
│   ├── js/main.js          # 零依赖交互：标签筛选、搜索、阅读进度条、TOC 滚动高亮、代码一键复制、移动抽屉
│   ├── fonts/              # 本地离线 .woff2 字体（Radio Canada Big / Source Serif Pro / Geist Mono，共 256 KB）
│   └── img/                # 定制半调几何 SVG 封面图（零外部依赖、4K 清晰）
└── dist/                   # `python3 build.py` 生成的完整自包含静态站点（可直接部署 GitHub Pages）
```

---

## 日常使用（3 步发布新文章）

1. **复制模板新建文章**：
   ```bash
   cp posts/_template.md posts/04-my-new-essay.md
   ```
   编辑顶部的 YAML frontmatter（记得把 `draft: true` 删掉或改为 `false`），支持中英混排、表格、代码块、`> [!NOTE]` / `[!IMPORTANT]` / `[!WARNING]` / `[!TIP]` 提示框、引用块与图文 `<figure>`。

2. **一键构建**：
   ```bash
   python3 build.py
   ```
   自动更新首页 `index.html`、文章列表 `journal.html`（含动态标签计数）、每篇文章详情页 `article/<slug>.html`（含粘性 TOC 与上下篇）、`feed.xml`（RSS 2.0）与 `sitemap.xml`。

3. **本地预览**：
   ```bash
   python3 serve.py --port 4321
   ```
   在 `gc50s` 上运行后，可在本地 Mac 通过 SSH 端口转发 `ssh -L 4321:127.0.0.1:4321 gc50s` 打开 `http://127.0.0.1:4321/` 预览；或者直接将 `dist/` 推到 `JoeSun-421.github.io` / Vercel / Cloudflare Pages 即可上线。

---

## 定制指南

- **改文案 / 链接 / 项目 / Bio**：只需修改 `site.config.json` 后重跑 `python3 build.py`。
- **改配色 / 间距 / 字体大小**：全部语义 Token 集中在 `assets/css/tokens.css`。
- **自定义封面图**：将图片放入 `assets/img/`，在文章 frontmatter 中写 `cover: "assets/img/your-cover.png"` 即可。
