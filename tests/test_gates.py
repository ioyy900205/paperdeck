"""Regression tests: every gate fails closed. Uses the synthetic demo paper only."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import editorial_gate
from deck_build import check_document, check_speaker_notes, load_plan


class Gates(unittest.TestCase):
    def setUp(self):
        self.plan = load_plan("demo")
        self.review = json.loads((ROOT / "reviews" / "demo.json").read_text(encoding="utf-8"))

    def with_review(self, review):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "demo.json").write_text(json.dumps(review, ensure_ascii=False), encoding="utf-8")
        p = patch.object(editorial_gate, "REVIEWS", Path(tmp.name)); p.start(); self.addCleanup(p.stop)

    def test_demo_passes(self):
        audit = check_document(self.plan)
        self.assertEqual(audit["rows_verified"], len(self.plan["source_rows"]))
        self.assertFalse(audit["editorial_gate"]["independent_human_review"])
        self.assertEqual(audit["editorial_gate"]["mechanism_levels"], ["intuition", "solution"])

    # --- source evidence ---
    def test_invented_source_row(self):
        self.plan["source_rows"][5]["line"] = "Stationary CRN-small 0.47 2.71 93.1 99.99"
        with self.assertRaisesRegex(ValueError, "SOURCE ROW MISMATCH"):
            check_document(self.plan)

    def test_changed_pdf(self):
        self.plan["source_pdf_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "sha256 mismatch"):
            check_document(self.plan)

    def test_invented_table_cell(self):
        self.plan["pages"]["results"]["rows"][3][2] = "3.33"
        with self.assertRaisesRegex(ValueError, "Unverified table cell"):
            check_document(self.plan)

    def test_untracked_prose_number(self):
        self.plan["pages"]["judgment"]["cost"] = "训练耗时 999 小时。"
        with self.assertRaisesRegex(ValueError, "Untracked displayed numeric token"):
            check_document(self.plan)

    def test_untracked_number_in_speaker_notes(self):
        self.plan["speaker_notes"][3] += "顺便说一句，推理速度是 123 倍实时。"
        with self.assertRaisesRegex(ValueError, "Untracked displayed numeric token"):
            check_document(self.plan)

    def test_headline_direction_must_be_honest(self):
        self.plan["metric_main"][0]["effect"] = "regression"
        with self.assertRaisesRegex(ValueError, "actually an improvement"):
            check_document(self.plan)

    def test_headline_value_must_be_in_its_row(self):
        self.plan["metric_main"][0]["base_row"] = 6  # CRN-large row
        with self.assertRaisesRegex(ValueError, "lacks exact source row"):
            check_document(self.plan)

    def test_figure_must_be_exact_crop(self):
        self.plan["figures"][0]["clip"][0] += 1
        with self.assertRaisesRegex(ValueError, "exact original PDF crop"):
            check_document(self.plan)

    # --- slide-1 hierarchy ---
    def test_chinese_title_cannot_be_the_finding(self):
        self.plan["title_zh"] = "GateLite 效果显著优于基线"
        with self.assertRaisesRegex(ValueError, "title_zh"):
            check_document(self.plan)

    def test_finding_needs_direction(self):
        self.plan["conclusion_sentence"] = "本文在一个合成数据集上评估了门控掩码方法的表现情况。"
        with self.assertRaisesRegex(ValueError, "direction"):
            check_document(self.plan)

    # --- editorial gate ---
    def test_missing_review_blocks(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        with patch.object(editorial_gate, "REVIEWS", Path(tmp.name)):
            with self.assertRaisesRegex(ValueError, "EDITORIAL GATE BLOCKED"):
                check_document(self.plan)

    def test_unapproved_review_blocks(self):
        r = copy.deepcopy(self.review); r["status"] = "draft"; self.with_review(r)
        with self.assertRaisesRegex(ValueError, "not approved"):
            check_document(self.plan)

    def test_headline_must_equal_approved_comparison(self):
        self.plan["metric_main"][0].update(base=1.97, base_row=4)  # flashier baseline: Noisy
        with self.assertRaisesRegex(ValueError, "differs from the approved comparison"):
            check_document(self.plan)

    def test_manufactured_baseline_token(self):
        r = copy.deepcopy(self.review); r["primary"]["baseline_tokens"][1] = "2.50"; self.with_review(r)
        with self.assertRaisesRegex(ValueError, "unsupported"):
            check_document(self.plan)

    def test_mechanism_needs_source_anchor(self):
        r = copy.deepcopy(self.review); r["mechanism"][1][3] = "an attention layer invented by the summariser"; self.with_review(r)
        with self.assertRaisesRegex(ValueError, "unsupported phrase"):
            check_document(self.plan)

    def test_mechanism_order_intuition_then_solution(self):
        r = copy.deepcopy(self.review); r["mechanism"] = r["mechanism"][::-1]; self.with_review(r)
        with self.assertRaisesRegex(ValueError, "intuition first"):
            check_document(self.plan)

    def test_negative_case_required(self):
        r = copy.deepcopy(self.review); r["counter"]["label"] = "无"; self.with_review(r)
        with self.assertRaisesRegex(ValueError, "negative case"):
            check_document(self.plan)

    # --- speaker notes ---
    def test_notes_required_per_slide(self):
        self.plan["speaker_notes"] = self.plan["speaker_notes"][:3]
        with self.assertRaisesRegex(ValueError, "match slide count"):
            check_speaker_notes(self.plan, 4)

    def test_notes_not_internal_provenance(self):
        self.plan["speaker_notes"][0] = "SOURCE: p.3 " + self.plan["speaker_notes"][0]
        with self.assertRaisesRegex(ValueError, "internal provenance"):
            check_speaker_notes(self.plan, 4)


if __name__ == "__main__":
    unittest.main()
