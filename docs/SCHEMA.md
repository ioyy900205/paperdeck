# Plan & review schema

Two JSON files per paper. `plans/demo.json` and `reviews/demo.json` are complete, passing examples.
Relative paths in a plan are resolved against the plan file's directory.

## `plans/<slug>.json`

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | str | Slug; must equal the file name. |
| `pdf` | path | The original paper PDF. |
| `source_pdf_sha256` | str, optional | Pins the PDF; the gate fails if the file changes. |
| `meta` | object | `number` (short id shown in header/footer), `venue` (optional, e.g. `INTERSPEECH 2026`), `short_en` (method name), `title` (full English title, verbatim), `authors`, `cite` (footer citation; must contain `DOI: <doi>` if `doi` is set), `doi` (optional; header links to doi.org). |
| `title_zh` | str | Faithful Chinese title, 6–38 chars, never a verdict. |
| `method_sentence` | str | One sentence: what the authors changed and how. No results. |
| `conclusion_sentence` | str | One sentence: supported result + condition, with a direction (提高/下降/+/−). |
| `condition` | str | Test condition and baseline; text before the first ` · ` is checked on slide 1. |
| `main_limitation` | str | The most important boundary, shown on slide 1. |
| `source_rows` | list | `{page, line}`; `line` is a verbatim (whitespace-normalised) substring of that PDF page. Get them with `tools/pdf_rows.py`. |
| `metric_main` | list (1–2) | Headline comparisons: `name`, `base`, `ours`, `decimals`, `better` (`up`/`down`), `unit` (`""`, `%`, `dB`, …), `page`, `table`, `condition`, `base_row`, `ours_row` (indices into `source_rows`), optional `effect` (`improvement` default, or `regression` → orange). Must equal the review's `primary.metrics`. |
| `figures` | list | Author figure crops: `path`, `paper_page`, `label`, `clip` (PDF points), `dpi`, `sha256`. The last one is used on slide 3. Produce with `tools/crop_figure.py`. |
| `pages.results` | object | Slide 2: `title`, `source`, `headers` (2–6), `rows` (1–8; first cell is the label), `row_sources` (list of `source_rows` indices per row), `col_ratios` (sum 1), `highlight_rows`, `note`. |
| `pages.mechanism` | object | Slide 3: `title`, `source`. Text comes from the review's `mechanism`. |
| `pages.judgment` | object | Slide 4: `title`, `source`, `evidence`, `cost`, `research_takeaway`. |
| `pages.takeaway` | object, optional | `source` label for slide 1's footer (default: results source). |
| `limits` | list (≥2) | Evidence boundaries, shown on slide 4. |
| `numeric_evidence` | list | `{value, source_row}` for every number in prose, titles, labels and speaker notes. Fill with `tools/track_numbers.py <slug> --write`, then resolve what it reports as ambiguous or orphan. |
| `speaker_notes` | list (4) | Spoken Chinese script per slide (≥150 chars, ≥40% CJK, no internal provenance text). |
| `unreported` | list, optional | Things the paper does not report; copied into the audit. |

## `reviews/<slug>.json` (schema `editorial-p0/2`)

| Field | Meaning |
| --- | --- |
| `id`, `status` (`approved`), `schema` (`editorial-p0/2`) | Identity; anything but `approved` blocks the build. |
| `review_scope` | Who reviewed and what it is (e.g. "AI source-grounded review; not human peer review"). |
| `decision`, `question`, `scope` | The finding, the method question, the condition. |
| `primary` | Strongest comparable baseline: `baseline`, `model`, `relation`, `condition`, `page`, `baseline_tokens`, `model_tokens` (each list must co-occur in one source row on that page), `metrics` (`[[name, base, ours], …]`, equal to `metric_main`). |
| `close` | A closer or stronger comparison, same fields minus `metrics`. |
| `counter` | Most important negative result: `label` (≥24 chars), `page`, `tokens` found on that page. |
| `fairness`, `causal` | ≥30 chars each: is the comparison fair; what the ablations can and cannot prove. |
| `mechanism` | 2–3 items `[heading, explanation, page, source_phrase]`; first heading starts with `直觉`/`Intuition`, second with `方案`/`Solution`; `source_phrase` must appear on that page. |
