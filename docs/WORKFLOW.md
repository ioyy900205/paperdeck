# 做一篇新论文 · Adding a paper

PaperDeck 不是「丢一个 PDF 就自动出 PPT」的工具。理解论文、挑对照、写讲稿是人（或在人监督下的 AI）的工作；PaperDeck 负责**拒绝**任何对不上原文的东西，然后把通过的内容排成统一的四页。

PaperDeck is not a PDF-in, slides-out generator. Reading the paper and choosing comparisons is your job (or an AI's, under your review); PaperDeck refuses anything that does not match the original PDF and lays out what passes.

## 0. 准备

```bash
pip install -r requirements.txt      # python-pptx, pymupdf, pillow
# + LibreOffice (soffice) for rendering; on Linux also fonts-noto-cjk fonts-liberation
./run.sh --doctor
./run.sh demo                        # should end with "QA PASSED"
```

## 1. 读原文，找原文行

```bash
python tools/pdf_rows.py papers/foo.pdf --page 4          # 某页全部文本块
python tools/pdf_rows.py papers/foo.pdf --grep "TF-GridNet" # 找某个模型所在行
```

把要用到的表格行、摘要句子、限制说明**复制**进 `source_rows`。数字只认原文。

## 2. 裁原图

```bash
python tools/crop_figure.py papers/foo.pdf --page 2 --show-drawings   # 看图形/图片的坐标框
python tools/crop_figure.py papers/foo.pdf --page 2 --clip 50 70 292 364 --dpi 240 \
    --out figs/foo_fig1.png --label "Original Fig.1 · 系统总览，原图未改绘"
```

把输出的 JSON 放进 `figures`（`path` 改成相对于 `plans/` 的路径）。

## 3. 写审查记录 `reviews/<slug>.json`

先定科学判断，再写页面：主对照（最强可比基线）、近邻对照、最重要的反例、公平性、因果边界、机制（直觉 → 方案，各带原文短语）。字段见 [SCHEMA.md](SCHEMA.md)，写法见 [SPEC.md](SPEC.md) 第五节。

## 4. 写内容计划 `plans/<slug>.json`

以 `plans/demo.json` 为模板。首页四个字段（中文标题、英文原题、核心方法、核心结论）、结果表、判断页、限制、四段讲稿。

## 5. 登记数字

```bash
python tools/track_numbers.py foo --write
```

工具会把只出现在一行原文里的数字自动登记；**有歧义**（多行都有）和**孤儿**（原文里没有）的数字会列出来——前者手动指定行，后者要么补一条原文行，要么从文字里删掉。

## 6. 过门禁、生成、看图

```bash
./run.sh --check foo     # 只跑证据门禁
./run.sh foo             # 门禁 → PPTX → PDF/PNG → QA，产物在 output/foo/
```

最后一步永远是**亲眼看** `output/foo/page-01..04.png`。

## 用 LLM 起草

可以让 ChatGPT / Claude 读 PDF 起草 plan 和 review，提示词见 [LLM_INSTRUCTIONS.md](LLM_INSTRUCTIONS.md)。起草的东西照样要过门禁；门禁报错就是在告诉你哪里没对上原文。

## 环境变量

| 变量 | 默认 |
| --- | --- |
| `PAPERDECK_PLAN_ROOT` | `plans/` |
| `PAPERDECK_REVIEW_ROOT` | `reviews/` |
| `PAPERDECK_OUTPUT_ROOT` | `output/` |
| `PAPERDECK_SOFFICE` | `soffice` / `libreoffice` on PATH |
| `PAPERDECK_PYTHON` | `.venv/bin/python` if present, else `python3` |

把 `plans/`、`reviews/` 指到自己的私有目录，就可以在公开模板之外维护自己的论文库。
