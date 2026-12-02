#!/usr/bin/env python3
"""PaperDeck builder: Conclusion First x Evidence Driven, four slides per paper.

Two phases, in this order:
  1. check_document(plan)  -- fail-closed evidence gate against the ORIGINAL PDF
                              (source rows, numbers, figure crops, editorial review,
                              speaker-note rules). Nothing is drawn if it fails.
  2. build(plan)           -- lay out the verified content on the shared visual system.

Usage:  python deck_build.py <slug> [<slug> ...]
Plans live in plans/<slug>.json, reviews in reviews/<slug>.json (see docs/SCHEMA.md).
"""
from __future__ import annotations
import hashlib, io, json, os, re, sys
from pathlib import Path
import pymupdf
from PIL import Image
from pptx.util import Inches
from editorial_gate import require_editorial_review, load_review
from deck_style import (new_deck, finalize_pptx, base, txt, tag, table, rule,
                        INK, SECOND, MUTED, BLUE, AMBER, ML, COL)

HERE = Path(__file__).resolve().parent
PLANS = Path(os.environ.get("PAPERDECK_PLAN_ROOT", str(HERE / "plans")))
OUTPUT = Path(os.environ.get("PAPERDECK_OUTPUT_ROOT", str(HERE / "output")))
SLIDES = 4
# Words that turn a paper title into a verdict; the Chinese title must stay a title.
VERDICT_WORDS = ("效果显著", "提升明显", "仍有退化", "存在退化", "效果最好")
DIRECTION_MARKS = ("+", "−", "下降", "提高", "提升", "改善", "降低")
INTERNAL_NOTE_MARKERS = ("PAPER:", "STEP:", "STAGE GATE", "SOURCE:", "source_row", "text block")
NUMBER = re.compile(r"(?<![A-Za-z])[-−+]?\d+(?:\.\d+)?")


def norm(s): return " ".join(str(s).split())
def fmt(x, n): return f"{float(x):.{n}f}"
def numbers(text): return NUMBER.findall(str(text))
def unminus(s): return str(s).replace("−", "-")


def load_plan(slug: str) -> dict:
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", slug):
        raise ValueError(f"bad slug {slug!r}")
    path = PLANS / (slug + ".json")
    plan = json.loads(path.read_text(encoding="utf-8"))
    if plan.get("id") != slug:
        raise ValueError(f"plan id {plan.get('id')!r} does not match file name {slug}")
    plan["_dir"] = str(path.parent)
    return plan


def resolve(plan: dict, p: str) -> Path:
    """Paths in a plan may be absolute or relative to the plan file."""
    q = Path(p)
    return q if q.is_absolute() else (Path(plan.get("_dir", PLANS)) / q).resolve()


# --------------------------------------------------------------------- gate ---

REQUIRED = ["id", "pdf", "meta", "title_zh", "method_sentence", "conclusion_sentence", "condition",
            "main_limitation", "source_rows", "metric_main", "figures", "pages", "limits",
            "numeric_evidence", "speaker_notes"]


def check_document(plan: dict) -> dict:
    """Fail closed for any missing, untracked or contradictory evidence."""
    for k in REQUIRED:
        if k not in plan or plan[k] in (None, "", [], {}):
            if k == "numeric_evidence" and k in plan:
                continue  # a plan may legitimately show no numbers outside tables
            raise ValueError("MISSING PLAN FIELD: " + k)
    meta = plan["meta"]
    for key in ("number", "short_en", "cite", "title", "authors"):
        if not meta.get(key):
            raise ValueError("Missing meta." + key)
    if meta.get("doi") and "DOI: " + meta["doi"] not in meta["cite"]:
        raise ValueError("meta.cite must contain 'DOI: <meta.doi>'")
    if len(plan["limits"]) < 2:
        raise ValueError("Need at least two limits")

    # Slide-1 hierarchy: Chinese title is a title, not a finding.
    zh = plan["title_zh"].strip(); method = plan["method_sentence"].strip(); finding = plan["conclusion_sentence"].strip()
    if not 6 <= len(zh) <= 38:
        raise ValueError("title_zh missing or too long (6-38 chars)")
    if zh == finding or any(t in zh for t in VERDICT_WORDS):
        raise ValueError("title_zh must be the paper title, not a conclusion")
    if len(method) < 17 or len(finding) < 22:
        raise ValueError("method_sentence / conclusion_sentence need informative one-sentence content")
    if not any(ch in finding for ch in DIRECTION_MARKS):
        raise ValueError("conclusion_sentence needs an experimentally supported direction")

    pdf = resolve(plan, plan["pdf"])
    if not pdf.is_file():
        raise FileNotFoundError(pdf)
    pdf_sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if plan.get("source_pdf_sha256") and plan["source_pdf_sha256"] != pdf_sha:
        raise ValueError("Source PDF changed since the plan was written (sha256 mismatch)")
    doc = pymupdf.open(pdf)

    # Every source row is a verbatim, whitespace-normalised substring of its PDF page.
    rows = plan["source_rows"]
    ledger = []
    for item in rows:
        page = item["page"]
        if not 1 <= page <= len(doc):
            raise ValueError("Bad source page")
        source = norm(" ".join(b[4] for b in doc[page - 1].get_text("blocks")))
        signature = norm(item["line"])
        if signature not in source:
            raise ValueError(f"SOURCE ROW MISMATCH: {plan['id']} p.{page} {signature}")
        ledger.append({"page": page, "signature": signature,
                       "sha256": hashlib.sha256(signature.encode()).hexdigest()})

    # Headline metrics: direction, page, and both values in the cited source rows.
    if not 1 <= len(plan["metric_main"]) <= 2:
        raise ValueError("Slide 1 shows one or two headline metrics")
    for m in plan["metric_main"]:
        if m["better"] not in ("up", "down"):
            raise ValueError("Metric direction must be 'up' or 'down': " + m["name"])
        effect = m.get("effect", "improvement")
        if effect not in ("improvement", "regression"):
            raise ValueError("Invalid metric effect: " + m["name"])
        b, o = float(m["base"]), float(m["ours"])
        improves = o > b if m["better"] == "up" else o < b
        if effect == "improvement" and not improves:
            raise ValueError("Misleading delta direction " + m["name"])
        if effect == "regression" and improves:
            raise ValueError("Claimed regression is actually an improvement " + m["name"])
        if not m.get("condition"):
            raise ValueError("Metric lacks comparison condition " + m["name"])
        for key, value in (("base_row", b), ("ours_row", o)):
            r = rows[m[key]]
            if r["page"] != m["page"] or fmt(value, m["decimals"]) not in r["line"]:
                raise ValueError("Metric value lacks exact source row: " + m["name"])

    # Figures: byte-exact, pixel-exact crops of the original PDF.
    for f in plan["figures"]:
        path = resolve(plan, f["path"])
        if not path.is_file() or not 1 <= f["paper_page"] <= len(doc):
            raise ValueError("Original figure unavailable: " + str(path))
        if hashlib.sha256(path.read_bytes()).hexdigest() != f["sha256"]:
            raise ValueError("Figure hash mismatch: " + str(path))
        clip = pymupdf.Rect(f["clip"]); page = doc[f["paper_page"] - 1]
        if clip.is_empty or not page.rect.contains(clip):
            raise ValueError("Invalid figure crop")
        pix = page.get_pixmap(clip=clip, dpi=f.get("dpi", 144), alpha=False)
        expected = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        image = Image.open(path).convert("RGB")
        if image.size != expected.size or image.tobytes() != expected.tobytes():
            raise ValueError("Figure is not an exact original PDF crop: " + str(path))

    # Page specs and the main table: every numeric cell must be in its source rows.
    gp = plan["pages"]; r = gp["results"]; j = gp["judgment"]
    for x in (r, gp["mechanism"], j):
        if not x.get("title") or not x.get("source"):
            raise ValueError("Every page needs a title and a source label")
    for k in ("evidence", "cost", "research_takeaway"):
        if not j.get(k):
            raise ValueError("pages.judgment missing " + k)
    if not 2 <= len(r["headers"]) <= 6 or not 1 <= len(r["rows"]) <= 8:
        raise ValueError("Results table capacity: 2-6 columns, 1-8 rows")
    if len(r["col_ratios"]) != len(r["headers"]) or abs(sum(r["col_ratios"]) - 1) > 1e-4:
        raise ValueError("col_ratios must match headers and sum to 1")
    if len(r.get("row_sources", [])) != len(r["rows"]):
        raise ValueError("Every result row needs source_rows indices")
    for row, idx in zip(r["rows"], r["row_sources"]):
        if len(row) != len(r["headers"]) or not idx:
            raise ValueError("Incomplete result row")
        source = unminus(" ".join(rows[i]["line"] for i in idx))
        for cell in row[1:]:
            for n in numbers(cell):
                if unminus(n).lstrip("+") not in source:
                    raise ValueError("Unverified table cell " + str(cell))

    # Every number shown in prose or spoken in the notes is in the numeric ledger.
    review, _ = load_review(plan["id"])
    shown = [plan[k] for k in ("title_zh", "method_sentence", "conclusion_sentence", "condition", "main_limitation")]
    shown += [r.get("note", ""), r["title"], gp["mechanism"]["title"], j["title"],
              j["evidence"], j["cost"], j["research_takeaway"]]
    shown += [part for step in review.get("mechanism", []) for part in step[:2]]
    shown += list(plan["limits"]) + r["headers"] + [row[0] for row in r["rows"]]
    shown += [m["name"] for m in plan["metric_main"]]
    notes = list(plan["speaker_notes"])
    # The only derived numbers allowed: slide-1 absolute differences, spoken in notes.
    derived = {fmt(abs(float(m["ours"]) - float(m["base"])), m["decimals"]) for m in plan["metric_main"]}
    evidence = plan["numeric_evidence"]
    for text in shown + notes:
        for n in numbers(text):
            if text in notes and n.lstrip("+−-") in derived:
                continue
            candidates = [e for e in evidence if str(e["value"]) == n]
            if not candidates:
                raise ValueError(f"Untracked displayed numeric token {n!r} in: {str(text)[:60]}")
            if not any(unminus(n).lstrip("+") in unminus(rows[e["source_row"]]["line"]) for e in candidates):
                raise ValueError("Numeric token missing from its source row " + n)

    check_speaker_notes(plan, SLIDES)
    editorial = require_editorial_review(plan, doc, rows)
    return {"paper": plan["id"], "source_pdf": str(pdf), "source_pdf_sha256": pdf_sha,
            "rows_verified": len(ledger), "row_evidence": ledger,
            "editorial_gate": editorial,
            "figures_verified": len(plan["figures"]),
            "quantified_metrics_verified": len(plan["metric_main"]),
            "conclusion": "EXPERIMENT OBSERVATION (scope-limited)",
            "inference": "RESEARCH JUDGMENT (not a paper result)",
            "mechanism": "EXPLANATION (not causal proof)",
            "unreported": plan.get("unreported", [])}


def check_speaker_notes(plan: dict, slide_count: int):
    """Notes are what the presenter reads aloud: spoken Chinese, one script per slide."""
    notes = plan.get("speaker_notes")
    if not notes:
        raise ValueError('MISSING SPEAKER NOTES: plan["speaker_notes"] needs one spoken script per slide')
    if len(notes) != slide_count:
        raise ValueError("speaker_notes must match slide count")
    for i, script in enumerate(notes, 1):
        t = script.strip()
        if len(t) < 150:
            raise ValueError(f"Speaker note P{i} too short to present ({len(t)} chars < 150)")
        if any(k in t for k in INTERNAL_NOTE_MARKERS):
            raise ValueError(f"Speaker note P{i} contains internal provenance text")
        if len(re.findall(r"[一-鿿]", t)) < len(t) * 0.4:
            raise ValueError(f"Speaker note P{i} is not a Chinese spoken script")


# ------------------------------------------------------------------- layout ---

def original_figure(sl, path, x, y, w, h):
    """Embed the author's figure unchanged, scaled to fit, aspect ratio kept."""
    pw, ph = Image.open(path).size
    scale = min(w / pw, h / ph)
    sw, sh = pw * scale, ph * scale
    sl.shapes.add_picture(str(path), Inches(x + (w - sw) / 2), Inches(y + (h - sh) / 2),
                          width=Inches(sw), height=Inches(sh))


def capsule(sl, x, y, w, heading, datum, detail, kind="blue"):
    txt(sl, x, y, w, .25, heading, 11.3, SECOND, True)
    txt(sl, x, y + .39, w, .73, datum, 35, BLUE if kind == "blue" else AMBER, True, latin=True)
    txt(sl, x, y + 1.16, w, .52, detail, 11.8, SECOND)


def slide_takeaway(p, plan, review):
    meta = plan["meta"]; gp = plan["pages"]
    src = gp.get("takeaway", {}).get("source") or gp["results"]["source"]
    s = base(p, meta, "01 · THE TAKEAWAY", 1, plan["title_zh"], "", src)
    # base() puts the full formal English title on the second line.
    txt(s, ML, 2.11, 5.95, .26, "核心方法  /  METHOD", 11, BLUE, True)
    txt(s, ML, 2.46, 6.01, .81, plan["method_sentence"], 15.0, INK, True, spacing=1.17)
    txt(s, ML, 3.43, 5.95, .26, "核心结论  /  FINDING", 11, BLUE, True)
    txt(s, ML, 3.77, 6.10, .72, plan["conclusion_sentence"], 15.1, INK, True, spacing=1.16)
    rule(s, ML, 4.73, 6.03)
    txt(s, ML, 4.93, 6.10, .34, "实验条件：" + plan["condition"], 11.9, SECOND)
    txt(s, ML, 5.45, 5.96, .26, "主要边界  /  LIMITATION", 11, AMBER, True)
    txt(s, ML, 5.78, 5.99, .63, plan["main_limitation"], 11.7, SECOND, spacing=1.13)
    for i, m in enumerate(plan["metric_main"]):
        b, o, n = float(m["base"]), float(m["ours"]), m["decimals"]
        delta = o - b
        abs_text = ("+" if delta > 0 else "−") + fmt(abs(delta), n)
        unit = m.get("unit", "")
        if b:
            rel = 100.0 * delta / b
            rel_text = ("+" if rel > 0 else "−") + f"{abs(rel):.1f}%"
        else:
            rel_text = "未定义（基线为零）"
        title = m["name"] + (" · 百分点变化" if unit == "%" else " · 绝对差")
        if unit == "dB":
            detail = f"{fmt(b, n)} dB → {fmt(o, n)} dB  ·  相差 {abs_text} dB"
        else:
            detail = f"{fmt(b, n)}{unit} → {fmt(o, n)}{unit}  ·  相对 {rel_text}"
        capsule(s, 7.12, 2.22 + i * 1.91, 5.14, title, abs_text, detail,
                kind="warning" if m.get("effect") == "regression" else "blue")
    rule(s, 7.08, 6.43, 5.17)
    labels = "；".join(dict.fromkeys(m["table"] + " p." + str(m["page"]) for m in plan["metric_main"]))
    txt(s, 7.10, 6.60, 5.06, .35, "对照均来自 " + labels, 10.4, MUTED)


def slide_evidence(p, plan, review):
    r = plan["pages"]["results"]
    s = base(p, plan["meta"], "02 · EVIDENCE", 2, r["title"], "", r["source"])
    table(s, ML, 1.95, COL, r["headers"], r["rows"], r["col_ratios"],
          highlight_rows=r.get("highlight_rows", []), row_h=.45, header_h=.48)
    txt(s, ML, 6.22, COL, .61, r.get("note", ""), 12.1, SECOND, spacing=1.13)


def slide_mechanism(p, plan, review):
    m = plan["pages"]["mechanism"]; f = plan["figures"][-1]
    s = base(p, plan["meta"], "03 · MECHANISM", 3, m["title"], "", m["source"])
    original_figure(s, resolve(plan, f["path"]), ML, 1.95, 7.20, 4.52)
    txt(s, ML, 6.58, 7.20, .24, f["label"], 10.1, MUTED)
    steps = [(x[0], x[1]) for x in review["mechanism"]]
    for i, (heading, body) in enumerate(steps):
        two = len(steps) == 2
        y = (2.17 if i == 0 else 4.05) if two else 2.02 + i * 1.48
        txt(s, 8.22, y, 4.33, .35, heading, 14.1 if two else 12.9, BLUE, True)
        txt(s, 8.22, y + .43, 4.33, 1.34 if two else .94, body, 12.5 if two else 11.4, INK, spacing=1.15)


def slide_judgment(p, plan, review):
    j = plan["pages"]["judgment"]
    s = base(p, plan["meta"], "04 · JUDGMENT", 4, j["title"], "", j["source"])
    txt(s, ML, 1.95, 7.0, .3, "论文证据 / ABLATION & COVERAGE", 12, BLUE, True)
    txt(s, ML, 2.4, 7.0, 1.40, j["evidence"], 15, INK, spacing=1.16)
    txt(s, 8.22, 1.95, 4.33, .3, "计算与训练代价", 12, BLUE, True)
    txt(s, 8.22, 2.4, 4.33, 1.40, j["cost"], 13, SECOND, spacing=1.15)
    rule(s, ML, 4.0, COL)
    txt(s, ML, 4.23, COL, .3, "证据边界 / LIMITATIONS", 12, AMBER, True)
    txt(s, ML, 4.65, COL, .92, "；".join(plan["limits"]), 13, SECOND, spacing=1.14)
    tag(s, ML, 5.95, "RESEARCH JUDGMENT", "blue", 2.27)
    txt(s, 3.2, 5.93, 9.1, .80, j["research_takeaway"], 14, INK, True, spacing=1.13)


def build(plan: dict) -> Path:
    audit = check_document(plan)  # evidence gate BEFORE any drawing
    review, _ = load_review(plan["id"])
    p = new_deck()
    for page in (slide_takeaway, slide_evidence, slide_mechanism, slide_judgment):
        page(p, plan, review)
    for sl, script in zip(p.slides, plan["speaker_notes"]):
        sl.notes_slide.notes_text_frame.text = script.strip()
    out = OUTPUT / plan["id"]; out.mkdir(parents=True, exist_ok=True)
    pptx = out / (plan["id"] + ".pptx")
    p.save(pptx); finalize_pptx(pptx)
    (out / "preflight_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("PREFLIGHT PASSED:", plan["id"], "| source rows", audit["rows_verified"], "| created", pptx)
    return pptx


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for slug in sys.argv[1:]:
        build(load_plan(slug))
