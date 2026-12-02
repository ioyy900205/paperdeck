# PaperDeck

**把一篇论文做成 4 页、结论先行、每个数字都能回溯到原文的组会 PPT。**
**Turn a research paper into a 4-slide, conclusion-first deck in which every number traces back to the original PDF.**

![Demo deck: 4 slides](docs/demo/overview.png)

<sub>上图由 `./run.sh demo` 生成，所用论文是仓库自带的**虚构**示例（GateLite / ToyBench，数字均为编造）。The demo paper is synthetic; all numbers are invented. [PPTX](docs/demo/demo.pptx) · [PDF](docs/demo/demo.pdf)</sub>

## 为什么 · Why

读论文做汇报最容易出错的地方不是排版，而是：抄错数字、挑了一个好看的弱基线、把作者的解释说成实验结论、重画了一张和原文不一样的架构图。PaperDeck 把这些变成**生成前的硬门禁**：对不上原文，就不出 PPT。

The usual failures in paper presentations are not layout: a mistyped number, a convenient weak baseline, the authors' story presented as evidence, a redrawn diagram that differs from the paper. PaperDeck makes these **build-blocking gates**: if it does not match the PDF, no deck is produced.

| 门禁 · Gate | 检查什么 · What it checks |
| --- | --- |
| 原文行 Source rows | 每条引用都是原 PDF 那一页的逐字文本 · every cited row is verbatim text from that PDF page |
| 数字账本 Numeric ledger | 表格、正文、讲稿里出现的每个数字都登记到一条原文行 · every number on a slide or in the notes is tied to a source row |
| 科研主编审查 Editorial review | 首页对照必须是审查批准的最强可比基线，且必须写出反例、公平性与因果边界 · headline must be the approved strongest comparable baseline, with a negative case and causal limits |
| 原图 Original figure | 机制图是原 PDF 的逐像素裁切，嵌入后字节一致、不变形 · pixel-exact crop, byte-identical in the PPTX, undistorted |
| 首页层级 Slide-1 hierarchy | 中文标题 → 英文原题 → 核心方法 → 核心结论，在真实 PPTX 上量出顺序与字号 · reading order and type sizes measured on the real PPTX |
| 讲稿 Speaker notes | 每页一段能直接讲的中文讲稿，不含内部校验文字 · one presentable spoken script per slide |

## 四页结构 · Four slides

1. **Takeaway** — 中文标题、英文原题、一句话方法、一句话结论，右侧同条件量化对照 · title, method, finding, matched numbers
2. **Evidence** — 用原表数值重排的结果表，强基线与反例并列 · main table with strong baselines and the negative case
3. **Mechanism** — 作者原图 + 「直觉 → 方案」 · the authors' figure + intuition → solution
4. **Judgment** — 消融能说明什么、代价、证据边界、单独标注的研究判断 · what the ablations show, cost, limits, labelled research judgment

## 快速开始 · Quick start

```bash
git clone https://github.com/ioyy900205/paperdeck && cd paperdeck
pip install -r requirements.txt     # python-pptx, pymupdf, pillow
# LibreOffice is needed for rendering (macOS: brew install --cask libreoffice;
# Debian/Ubuntu: apt install libreoffice fonts-noto-cjk fonts-liberation)
./run.sh --doctor
./run.sh demo                       # gate -> PPTX -> PDF/PNG -> QA, output in output/demo/
./run.sh --test                     # 20 regression tests: every gate fails closed
```

## 做一篇自己的论文 · Your own paper

```bash
python tools/pdf_rows.py paper.pdf --grep "Table 1"     # copy verbatim source rows
python tools/crop_figure.py paper.pdf --page 2 --show-drawings
python tools/crop_figure.py paper.pdf --page 2 --clip x0 y0 x1 y1 --dpi 240 --out figs/fig1.png
# write reviews/<slug>.json and plans/<slug>.json (start from the demo files)
python tools/track_numbers.py <slug> --write             # link numbers to source rows
./run.sh --check <slug> && ./run.sh <slug>
```

完整步骤见 [docs/WORKFLOW.md](docs/WORKFLOW.md)；字段说明见 [docs/SCHEMA.md](docs/SCHEMA.md)；内容规范见 [docs/SPEC.md](docs/SPEC.md)；让 LLM 起草时用 [docs/LLM_INSTRUCTIONS.md](docs/LLM_INSTRUCTIONS.md)。

## 文件 · Files

| 文件 · File | 职责 · Role |
| --- | --- |
| `run.sh` | 唯一入口 · single entry point |
| `deck_build.py` | 证据门禁 + 四页排版 · evidence gate + layout |
| `editorial_gate.py` | 科研主编审查门禁 · editorial review gate |
| `deck_style.py` | 视觉组件（Swiss Grid）· visual primitives |
| `render_deck.py` | PPTX → PDF → PNG + 总览图 · rendering |
| `deck_qa.py` | 在真实产物上做结构 QA · post-render QA |
| `tools/` | 原文行、裁图、数字登记 · source rows, figure crops, number ledger |
| `plans/`, `reviews/` | 每篇论文的内容计划与审查记录 · per-paper plan and review |
| `examples/demo/` | 虚构示例论文及其生成脚本 · synthetic demo paper |

## 边界 · Limits

- 内容是中文汇报（标题层级、讲稿都按中文设计）；英文原题、作者、来源保持原文。· Decks are written for Chinese-speaking audiences; titles, authors and sources stay in the original language.
- 固定 4 页、结果表最多 8 行 × 6 列；需要别的版式就改 `deck_build.py` 并同步改 QA。· Fixed 4 slides; table up to 8×6.
- QA 只查结构和证据，不判断美观和科学质量：**交付前一定要亲眼看渲染图**。· QA does not judge design or science — look at the rendered pages.
- 只在 LibreOffice 渲染下测试；PowerPoint / Keynote / WPS 原生效果未自动测试。· Tested via LibreOffice rendering only.
- 审查记录可以由 AI 起草，但它不是独立的人工同行评审。· An AI-drafted review is not an independent human peer review.

## License

MIT © 2026 liuliang
