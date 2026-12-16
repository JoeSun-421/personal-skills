# Interactive Liquid Glass PPT-Style Showcase Deck (`showcase-deck-template`)

一个零外部依赖、纯离线、**无底部/右侧滚轴**、**动态灵活页数（任意 `N` 页）**的 PPT 级单页动态研究展示模板。适用于 **具身智能 / Agent 轨迹审计、文献谱系综述、论文精读拆解、对比实验与方法提案展示**。

---

## 核心设计原则（保风格、破雷同、零冗余控件）

1. **统一视觉基调与 3D 翻页**：保留天蓝→暖米封面、冰蓝数据卡、半调纹理、天蓝白底手撕纸（`spotlight`）与 Apple Liquid Glass 磨砂玻璃质感；全站采用 **GPU 合成的 3D 定向翻页动画**（普通页 3D 景深翻转 + 撕纸页撕页剥离），每次仅显示当前一页。
2. **彻底移除底部控条与右侧滑轨/滚轴**：不再在屏幕底部或右侧放置浮条、圆点滑轨或页面滚动条；统一通过 **顶部导航栏内极简翻页器（`‹ 01/N ›`）**、顶部 2px 进度条、分组浮动胶囊（任意 `group`）、键盘 `←`/`→`/`PageUp`/`PageDown`、滚轮/触控板与移动端左右滑动切页。
3. **页数完全由主题决定（动态 `N` 页）**：`build.py` 与 `deck.js` 自动从 `deck.config.json` 的 `scenes[]` 推导页数 `N`、页码 `01/N`、Hash 路由与任意数量的分组胶囊，绝不写死固定页数。
4. **拒绝页面内容格式雷同**：保留统一的配色、玻璃质感、3D 挤出标题与翻页体验，但**结合具体主题自由混搭多种版式原型**（Bento 看板、撕纸精读、矩阵+条带、森林图审计、曲线+时间线、自定义交互图等），避免连续多页长成同一种排版。

---

## 目录结构

```text
showcase-deck-template/
├── deck.config.json             # 完整可运行的演示配置（可自由增删任意数量 scenes）
├── build.py                     # 零依赖 Python 3 静态编译器（JSON -> 单文件 HTML）
├── serve.py                     # 一键构建 + 本地预览服务器（默认 127.0.0.1:4322）
├── template.html                # 纯净 HTML 骨架（无底部/右侧滚轴、无页脚、无外链）
├── examples/
│   └── video_case_snippet.json  # 左视频 + 右 CoT 双向同步配置片段
└── assets/
    ├── css/deck.css             # Liquid Glass + 3D 翻页 + 3D 挤出标题 + 撕纸卡片 + 多样版式
    ├── js/deck.js               # 动态 N 页 3D PPT 引擎、键盘/滚轮/触摸切页、视频与矩阵联动
    ├── fonts/                   # 本地离线 .woff2 三字体（144 KB）
    └── img/band_halftone.png    # 半调背景纹理（44 KB）
```

---

## 3 步快速开始

```bash
# 1. 复制模板到你的项目目录
cp -r assets/showcase-deck-template /path/to/your-report

# 2. 编辑 deck.config.json（按主题增删 scenes 与混搭 type），一键编译为单文件离线 HTML
cd /path/to/your-report
python3 build.py deck.config.json -o dist/index.html

# 若包含本地 videos/*.mp4 与 posters/*.jpg 且希望单文件离线发给他人：
python3 build.py deck.config.json -o dist/index.html --embed-media

# 3. 本地预览
python3 serve.py --port 4322
```

---

## 多样化场景原型库（`scenes[].type` — 按主题混搭）

| `type` | 适用主题 | 核心版式结构 |
| --- | --- | --- |
| `hero` | 封面 + TL;DR | 天蓝→暖米渐变 + 衬线/无衬线标题 + Liquid Glass KPI/交互曲线窗 + 3 卡 TL;DR |
| `bento` | 核心问题拆解 / 失败解剖 | 3D 挤出浮标 + 3 列视觉 Bento 指标条看板 + 底部 2 列实证摘要带 |
| `benchmarks` | 基准规模与胜率 | 左冰蓝玻璃数据面板（进度条、4 列套件格、堆叠耗损条）+ 右编号要点 |
| `regimes` | 场景分层与瓶颈榜单 | 半调纹理底 + 3 张悬浮数据卡 + 左分层条 / 右榜单表 |
| `spotlight` | 蓝底手撕纸论文/案例精读 | 天蓝背景 + 分组浮动胶囊 + 白色手撕纸卡片（左论文原图/视频/SVG + 右方法/CoT 拆解 + Case 标签） |
| `audit` | 配对实证审计 | 左交互式森林图 SVG + 指标卡 / 右联动表格（悬停与方向键同步高亮） |
| `synthesis` | 问题/缺口映射矩阵 | 冰蓝交互矩阵（点击行或胶囊高亮）+ 联动需求/核心问题卡片 + 一键跳回 Spotlight |
| `timeline_sweep` | 敏感性分析 & 工程路线图 | 3D 挤出浮标 + 上半区 2 列图表/参数表 + 下半区 3 阶段横向工程时间线 |
| `custom` | 自由主题内容页 | 注入自定义原生 HTML（`html` 字段），自动继承 3D 翻页、背景层、顶栏计数与分组胶囊（`group` 字段）；若包含复杂交互组件（如自定义拓扑图、逐轮回放器等），可在 `html` 内随附独立脚本 |
