#!/usr/bin/env python3
"""Editorial gate: a scientific review record must exist BEFORE any slide is built.

reviews/<slug>.json states, with anchors into the original PDF:
  * the strongest comparable baseline (primary) and a close/stronger one (close),
  * the most important negative result (counter),
  * whether the comparison is fair and what it can / cannot prove causally,
  * the mechanism as intuition -> concrete solution (optional third technical point).

A passing record is a source-grounded review (often AI-assisted). It is NOT an
independent human peer review, and the audit says so explicitly.
"""
from __future__ import annotations
import json, math, os
from pathlib import Path

HERE = Path(__file__).resolve().parent
REVIEWS = Path(os.environ.get("PAPERDECK_REVIEW_ROOT", str(HERE / "reviews")))
SCHEMA = "editorial-p0/2"
INTUITION = ("直觉", "Intuition")
SOLUTION = ("方案", "Solution")


def _norm(s):
    return " ".join(str(s).split()).lower()


def load_review(slug: str) -> tuple[dict, Path]:
    path = REVIEWS / (slug + ".json")
    if not path.is_file():
        raise ValueError(f"EDITORIAL GATE BLOCKED: {slug} has no review record. Create {path} "
                         "(see docs/SCHEMA.md) before building; do not invent a finding.")
    return json.loads(path.read_text(encoding="utf-8")), path


def require_editorial_review(plan: dict, doc, source_rows: list) -> dict:
    slug = plan["id"]
    review, path = load_review(slug)
    if review.get("id") != slug or review.get("status") != "approved" or review.get("schema") != SCHEMA:
        raise ValueError("EDITORIAL GATE BLOCKED: record not approved / id or schema mismatch: " + slug)
    for field in ("decision", "question", "scope", "primary", "close", "counter",
                  "fairness", "causal", "mechanism", "review_scope"):
        if not review.get(field):
            raise ValueError(f"EDITORIAL GATE BLOCKED: {slug} review missing {field}")

    def page_text(page):
        if not 1 <= page <= len(doc):
            raise ValueError(f"EDITORIAL GATE: {slug} invalid PDF page {page}")
        return _norm(doc[page - 1].get_text())

    def evidence_for(spec):
        page = spec.get("page")
        original = page_text(page)
        rows = [_norm(r["line"]) for r in source_rows if r["page"] == page]
        if not rows:
            raise ValueError(f"EDITORIAL GATE: {slug} no source row on p{page}")
        for role in ("baseline_tokens", "model_tokens"):
            tokens = [_norm(t) for t in spec.get(role, [])]
            # Name and metric cells must co-occur in ONE source row, not just on the page.
            if not tokens or not all(t in original for t in tokens) \
                    or not any(all(t in row for t in tokens) for row in rows):
                raise ValueError(f"EDITORIAL GATE: {slug} {role} unsupported {tokens} p{page}")
        for m in spec.get("metrics", []):
            if len(m) != 3 or not m[0] or not math.isfinite(float(m[1])) or not math.isfinite(float(m[2])):
                raise ValueError("EDITORIAL GATE: malformed quantified comparison")
            for value in (m[1], m[2]):
                s = str(value)
                if s not in original or not any(s in row for row in rows):
                    raise ValueError(f"EDITORIAL GATE: {slug} metric value {s} not sourced")

    primary = review["primary"]
    for k in ("baseline", "model", "relation", "condition", "page", "baseline_tokens", "model_tokens", "metrics"):
        if not primary.get(k):
            raise ValueError(f"EDITORIAL GATE: {slug} primary comparison lacks {k}")
    evidence_for(primary)
    # The headline numbers on slide 1 must be exactly the approved comparison.
    if len(primary["metrics"]) != len(plan["metric_main"]):
        raise ValueError("EDITORIAL GATE: headline metric count differs from approved comparison")
    for approved, headline in zip(primary["metrics"], plan["metric_main"]):
        if abs(float(approved[1]) - float(headline["base"])) > 1e-6 or abs(float(approved[2]) - float(headline["ours"])) > 1e-6:
            raise ValueError("EDITORIAL GATE: displayed headline differs from the approved comparison")

    close = review["close"]
    for k in ("baseline", "model", "relation", "condition", "page", "baseline_tokens", "model_tokens"):
        if not close.get(k):
            raise ValueError(f"EDITORIAL GATE: {slug} close comparison lacks {k}")
    evidence_for(close)

    counter = review["counter"]
    if len(counter.get("label", "")) < 24 or not counter.get("tokens"):
        raise ValueError("EDITORIAL GATE: negative case missing or too vague")
    original = page_text(counter["page"])
    for tok in counter["tokens"]:
        if _norm(tok) not in original:
            raise ValueError(f"EDITORIAL GATE: {slug} counterexample unsupported: {tok}")

    mechanism = review["mechanism"]
    if not 2 <= len(mechanism) <= 3:
        raise ValueError("EDITORIAL GATE: mechanism needs intuition + a concrete solution, optionally one technical crux")
    if not mechanism[0][0].startswith(INTUITION) or not mechanism[1][0].startswith(SOLUTION):
        raise ValueError("EDITORIAL GATE: mechanism must be intuition first, then the authors' solution")
    for i, item in enumerate(mechanism):
        if len(item) != 4 or any(not x for x in item):
            raise ValueError("EDITORIAL GATE: mechanism item must be [heading, explanation, page, source phrase]")
        heading, explanation, page, phrase = item
        if len(heading) < 4 or len(explanation) < 20:
            raise ValueError("EDITORIAL GATE: shallow technical explanation")
        if _norm(phrase) not in page_text(page):
            raise ValueError(f"EDITORIAL GATE: {slug} mechanism {i} unsupported phrase {phrase}")
    if len(review["fairness"]) < 30 or len(review["causal"]) < 30:
        raise ValueError("EDITORIAL GATE: no fair-baseline / causal-claim assessment")
    return {"editorial_status": "source_grounded_review",
            "editorial_schema": SCHEMA,
            "editorial_record": str(path),
            "primary_baseline": primary["baseline"],
            "primary_comparison_relation": primary["relation"],
            "counterexample": counter["label"],
            "mechanism_levels": ["intuition", "solution"] + (["optional_key_detail"] if len(mechanism) == 3 else []),
            "independent_human_review": False}
