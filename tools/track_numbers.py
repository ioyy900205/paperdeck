#!/usr/bin/env python3
"""List every number a plan displays or speaks, and the source rows that contain it.

  python tools/track_numbers.py <slug>           # report
  python tools/track_numbers.py <slug> --write   # also fill numeric_evidence
                                                 # where exactly one row matches

Ambiguous numbers (several rows) and orphans (no row) are printed for you to
resolve by hand: add a verbatim source row, or remove the number from the prose.
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deck_build import PLANS, load_plan, numbers, unminus, fmt
from editorial_gate import load_review

slug = sys.argv[1]; write = "--write" in sys.argv
plan = load_plan(slug); review, _ = load_review(slug)
gp = plan["pages"]; r = gp["results"]; j = gp["judgment"]
texts = [plan[k] for k in ("title_zh", "method_sentence", "conclusion_sentence", "condition", "main_limitation")]
texts += [r.get("note", ""), r["title"], gp["mechanism"]["title"], j["title"], j["evidence"], j["cost"], j["research_takeaway"]]
texts += [x for step in review["mechanism"] for x in step[:2]] + plan["limits"] + r["headers"] + [row[0] for row in r["rows"]]
texts += [m["name"] for m in plan["metric_main"]]
notes = plan["speaker_notes"]
derived = {fmt(abs(float(m["ours"]) - float(m["base"])), m["decimals"]) for m in plan["metric_main"]}
rows = plan["source_rows"]
have = {str(e["value"]) for e in plan.get("numeric_evidence", [])}
found, orphans, ambiguous, seen = [], [], [], set()
for t in texts + notes:
    for n in numbers(t):
        if t in notes and n.lstrip("+−-") in derived or n in have or n in seen:
            continue
        seen.add(n)
        hits = [i for i, row in enumerate(rows) if unminus(n).lstrip("+") in unminus(row["line"])]
        if len(hits) == 1: found.append({"value": n, "source_row": hits[0]})
        elif hits: ambiguous.append((n, hits, t[:50]))
        else: orphans.append((n, t[:50]))
print(f"{len(have)} already tracked, {len(found)} unambiguous new")
for n, hits, t in ambiguous: print(f"AMBIGUOUS {n!r}: rows {hits}  (first seen in: {t})")
for n, t in orphans: print(f"ORPHAN    {n!r}: no source row  in: {t}")
if write and found:
    path = PLANS / (slug + ".json")
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["numeric_evidence"] = raw.get("numeric_evidence", []) + found
    path.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", len(found), "entries to", path)
