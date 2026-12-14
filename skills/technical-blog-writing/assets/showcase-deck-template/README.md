# Interactive Liquid Glass Product-Showcase Deck (`showcase-deck-template`)

一个零外部依赖、纯离线、单页动态悬置（Single-Viewport Viscous Scroll-Resistance）的产品级实证报告与研究展示模板。适用于 **具身智能 / Agent 轨迹审计、Bad Pattern 录屏拆解、对比实验产品发布页与交互式项目展示**。

---

## 核心视觉与交互特性

- **单页动态悬置引擎（`128vh` 轻阻轨道）**：桌面端（`>960px`）采用三阶段轻阻曲线——前 `24%` 滚动行程保持当前屏清晰驻留并按深度层（`[data-depth="1..3"]`）缓慢浮升，底部 Apple Liquid Glass 胶囊实时充能钴蓝阻力条（`Hold & scroll`）；轻滚松手平滑回弹，上下方向超过 `22%` 即对称磁吸切屏，流畅轻松且内嵌滚动容器互不冲突。
- **Apple Liquid Glass 悬浮组件**：磨砂玻璃顶栏（纯粗体 Wordmark，无小徽章、无页脚）、悬浮右侧章节滑轨（支持拖拽快速定位）、卡片指针微高光（`.glass-sheen`）与克制悬浮阴影。
- **蓝底白色手撕纸卡片（Spotlight 实证区）**：连续 `spotlight` 场景共享天蓝渐变背景与顶部居中悬浮胶囊切换器，主体为带上下 SVG 锯齿撕纸边缘的纯白悬浮卡片——支持 **左视频（或 SVG 图表/静态图）+ 右 CoT 原文与中文分析**，并支持多 Case 标签切换。
- **双编码同步视频 + 单文件离线回退**：原生支持 `./videos/<ep>.mp4` + `.webm`、章节刻度点、倍速切换、视频播放与右侧 CoT 卡片双向高亮跳转；构建时附加 `--embed-media` 即可将本地 MP4 与封面异步内嵌为 Blob，单个 HTML 离线发给任何人都能直接播。
- **100% 离线与无障碍护栏**：内嵌 8 枚 `.woff2` 字体（`Source Serif 4` / `Radio Canada Big` / `Geist Mono`，144 KB）与半调纹理（44 KB），零外链 `http://`/`https://`、零绿色 UI 像素、内置 `Read as single page` 切换、键盘方向键漫游焦点与 `<960px` / `prefers-reduced-motion` 自动降级单页流。

---

## 目录结构

```text
showcase-deck-template/
├── deck.config.json             # 完整可运行的 8 屏演示配置（可直接修改复用）
├── build.py                     # 零依赖 Python 3 静态编译器（JSON -> 单文件 HTML）
├── serve.py                     # 一键构建 + 本地预览服务器（默认 127.0.0.1:4322）
├── template.html                # 纯净 HTML 骨架（无页脚、无外部依赖）
├── examples/
│   └── video_case_snippet.json  # 左视频 + 右 CoT 双向同步配置片段
└── assets/
    ├── css/deck.css             # Liquid Glass + 粘滞悬置 + 撕纸卡片 + 响应式样式
    ├── js/deck.js               # 数据驱动悬置引擎、磁吸落位、视频/图表/矩阵联动
    ├── fonts/                   # 本地离线 .woff2 三字体（144 KB）
    └── img/band_halftone.png    # 半调背景纹理（44 KB）
```

---

## 3 步快速开始

```bash
# 1. 复制模板到你的项目目录
cp -r assets/showcase-deck-template /path/to/your-report

# 2. 编辑 deck.config.json，一键编译为单文件离线 HTML
cd /path/to/your-report
python3 build.py deck.config.json -o dist/index.html

# 若包含本地 videos/*.mp4 与 posters/*.jpg 且希望单文件离线发给他人：
python3 build.py deck.config.json -o dist/index.html --embed-media

# 3. 本地预览
python3 serve.py --port 4322
```

---

## 可组合场景原型（`scenes[].type`）

| `type` | 适用场景 | 核心布局 |
| --- | --- | --- |
| `hero` | 封面总览 | 天蓝→暖米渐变 + 衬线/无衬线双行标题 + 磨砂玻璃 KPI/交互轨迹窗 + 3 卡 TL;DR |
| `benchmarks` | 基准规模与胜率 | 左冰蓝玻璃数据面板（进度条、4 列套件格、堆叠耗损条）+ 右编号要点 |
| `regimes` | 场景分层与瓶颈榜单 | 半调纹理底 + 3 张悬浮数据卡 + 左分层条 / 右榜单表 |
| `spotlight` | 蓝底手撕纸深度案例 | 天蓝背景 + 顶部居中胶囊切换 + 白色撕纸卡片（左视频/SVG/图 + 右原文与分析 + Case 标签） |
| `audit` | 配对实证审计 | 左交互式森林图 SVG + 指标卡 + 总结条 / 右联动表格（悬停与方向键同步高亮） |
| `synthesis` | 现象→核心问题矩阵 | 左蓝调矩阵（点击行或胶囊高亮）+ 右核心问题卡片 + 一键跳回上方 Spotlight |
| `custom` | 自定义内容槽位 | 自由插入原生 HTML（`html` 字段），自动继承悬置动效与导航 |
