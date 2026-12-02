# Instructions for an LLM drafting PaperDeck plans

Paste this into a ChatGPT / Claude project (or a coding agent's instructions) together with the paper PDF.
The output is a **draft**; `./run.sh --check <slug>` is the judge.

---

You are drafting two JSON files for PaperDeck: `plans/<slug>.json` and `reviews/<slug>.json`.
Follow `docs/SPEC.md` and `docs/SCHEMA.md`; copy the structure of `plans/demo.json` and `reviews/demo.json`.

1. **Read the whole PDF first.** List the research question, every main experimental condition, the strongest comparable baseline, all negative results, compute/latency numbers, and what is not reported.
2. **Source rows are copied, never typed.** Each `source_rows[i].line` must be a verbatim substring of that page's text (whitespace-normalised). Prefer whole table rows. If you cannot see the exact text, say so instead of guessing.
3. **Review before pages.** Decide `primary` (strongest comparable baseline — same backbone/budget where possible, never a weak baseline chosen because it looks good), `close`, `counter` (the most important negative result), `fairness`, `causal`. Slide-1 numbers must equal `primary.metrics`.
4. **Slide 1 order:** Chinese title (a faithful title, never a verdict) → full English title → one-sentence method (no numbers) → one-sentence finding (with direction and condition).
5. **Mechanism:** `直觉` (why the idea is needed, a concrete mental model) then `方案` (input → key operation → output, the authors' actual design). Each item carries a short phrase that appears verbatim on the cited page. Explain outside the figure; never redraw the architecture.
6. **Numbers:** every number in any prose field or speaker note must appear in a source row and be listed in `numeric_evidence`. The only derived values allowed are slide-1 absolute differences, and only in speaker notes. Write "未报告" for anything the paper does not report.
7. **Speaker notes:** four spoken Chinese scripts, 250–450 characters each, following the page order. Separate paper data ("表里是…"), the authors' explanation ("作者认为…"), and your inference ("我的判断是…"). No generalisation from a single data point; untested assumptions are called untested.
8. Set the review `status` to `"draft"` until a human has checked it against the PDF; only `"approved"` builds.
