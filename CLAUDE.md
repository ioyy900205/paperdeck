# PaperDeck · Agent instructions

Read `README.md`, then `docs/SPEC.md` and `docs/SCHEMA.md`.

- Single entry point: `./run.sh --check <slug>` and `./run.sh <slug>`. Tests: `./run.sh --test`.
- Read the original PDF before writing anything. Copy source rows with `tools/pdf_rows.py`; never retype numbers.
- Write `reviews/<slug>.json` (strongest comparable baseline, negative case, fairness, causal limits, mechanism as intuition → solution with source phrases) BEFORE `plans/<slug>.json`.
- Slide 1 order: Chinese title (never a verdict) → full English title → one-sentence method → one-sentence finding → numbers.
- Mechanism slide uses the authors' original figure (pixel-exact crop via `tools/crop_figure.py`), explained outside the image; never redraw an unverified architecture.
- Every number in prose and speaker notes goes into `numeric_evidence` (`tools/track_numbers.py`). Unreported means "未报告", not a guess.
- Speaker notes: one presentable spoken Chinese script per slide; no internal provenance text.
- Do not weaken or bypass a gate to make a build pass; fix the content. Do not add a second renderer or template version.
- After building, look at `output/<slug>/page-*.png`. Automated QA is not a design or science review.
