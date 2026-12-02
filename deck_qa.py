#!/usr/bin/env python3
"""Post-render QA on the REAL artifacts (PPTX + LibreOffice PDF + PNGs).

Checks: evidence gate still passes, 4 pages at 16:9, author figure embedded
byte-identical / undistorted / uncropped, nothing off-canvas, slide-1 reading
order (Chinese title > English title > method > finding) and type hierarchy,
headline numbers present, speaker notes in the PPTX equal the plan scripts.
It does NOT judge aesthetics or science: a human must look at the pages.
"""
from __future__ import annotations
import hashlib, json, sys
from zipfile import ZipFile
import pymupdf
from PIL import Image
from pptx import Presentation
from deck_build import OUTPUT, SLIDES, check_document, check_speaker_notes, load_plan, resolve


def verify(slug: str) -> dict:
    plan = load_plan(slug)
    pre = check_document(plan)
    out = OUTPUT / slug
    ppt = Presentation(out / (slug + ".pptx")); doc = pymupdf.open(out / (slug + ".pdf"))
    assert len(ppt.slides) == SLIDES and len(doc) == SLIDES, "expected 4 slides"
    assert abs(ppt.slide_width / ppt.slide_height - 16 / 9) < 0.002, "not 16:9"

    # Author figure: byte-identical in the package, aspect kept, not cropped.
    fig = plan["figures"][-1]; fig_path = resolve(plan, fig["path"])
    digest = hashlib.sha256(fig_path.read_bytes()).hexdigest()
    with ZipFile(out / (slug + ".pptx")) as z:
        media = {hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith("ppt/media/")}
    assert digest in media, "original figure missing or altered in PPTX"
    iw, ih = Image.open(fig_path).size
    matched = [sh for sl in ppt.slides for sh in sl.shapes
               if sh.shape_type == 13 and hashlib.sha256(sh.image.blob).hexdigest() == digest]
    assert matched, "original figure not embedded as a picture"
    for sh in matched:
        assert abs((sh.width / sh.height) / (iw / ih) - 1) < 0.002, "original figure distorted"
        assert not any((sh.crop_left, sh.crop_top, sh.crop_right, sh.crop_bottom)), "figure cropped in PPTX"

    # Nothing outside the canvas, in the PDF render or in the PPTX shapes.
    off = []
    for j, (slide, page) in enumerate(zip(ppt.slides, doc), 1):
        text = page.get_text()
        assert plan["meta"]["number"] in text and "SOURCE" in text, (slug, j, "header/footer missing")
        assert (out / f"page-{j:02d}.png").is_file(), "render missing; run render_deck.py"
        for block in page.get_text("blocks"):
            x0, y0, x1, y1 = block[:4]
            if x0 < -2 or y0 < -2 or x1 > page.rect.width + 2 or y1 > page.rect.height + 2:
                off.append({"slide": j, "bounds": list(block[:4])})
        for sh in slide.shapes:
            if sh.left < -10000 or sh.top < -10000 or sh.left + sh.width > ppt.slide_width + 10000 \
                    or sh.top + sh.height > ppt.slide_height + 10000:
                off.append({"slide": j, "shape": sh.name})
    assert not off, off

    t = [x.get_text() for x in doc]
    flat0 = "".join(t[0].split())
    assert "".join(plan["meta"]["title"].split()) in flat0, "full English title missing on slide 1"
    for claim in (plan["title_zh"], plan["method_sentence"], plan["conclusion_sentence"],
                  plan["metric_main"][0]["name"], plan["condition"].split(" · ")[0]):
        assert "".join(claim.split()) in flat0, ("slide 1 missing", claim)

    # Reading order and hierarchy measured on the real PPTX shapes.
    first = ppt.slides[0]
    def box(term):
        found = [sh for sh in first.shapes if sh.has_text_frame and "".join(sh.text.split()) == "".join(term.split())]
        assert len(found) == 1, ("slide-1 field missing or repeated", term, len(found))
        return found[0]
    zh, en = box(plan["title_zh"]), box(plan["meta"]["title"])
    order = [zh, en, box("核心方法  /  METHOD"), box(plan["method_sentence"]),
             box("核心结论  /  FINDING"), box(plan["conclusion_sentence"])]
    ys = [sh.top for sh in order]
    assert ys == sorted(ys) and len(set(ys)) == len(ys), ("wrong slide-1 reading order", ys)
    size = lambda sh: max(r.font.size.pt for p in sh.text_frame.paragraphs for r in p.runs if r.font.size)
    assert size(zh) >= 24 and size(en) <= 12, "title hierarchy broken"
    assert "RESEARCH JUDGMENT" in t[3]
    assert "Fig." in t[2] or "Figure" in t[2], "mechanism slide must label the author figure"
    for m in plan["metric_main"]:
        for v in (m["base"], m["ours"]):
            assert f"{float(v):.{m['decimals']}f}" in t[0], ("headline value missing", m["name"])

    check_speaker_notes(plan, len(ppt.slides))
    for j, (slide, script) in enumerate(zip(ppt.slides, plan["speaker_notes"]), 1):
        shipped = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        assert shipped == script.strip(), ("speaker note in PPTX differs from plan", j)

    report = {"paper": slug, "pages": SLIDES, "source_rows": pre["rows_verified"],
              "figure_byte_identical": True, "off_canvas": 0, "slide1_order_ok": True,
              "speaker_notes_ok": True, "rendered_pngs": [f"page-{i:02d}.png" for i in range(1, SLIDES + 1)],
              "native_powerpoint_keynote_tested": False,
              "visual_review": "NOT performed by QA; a human must look at the rendered pages"}
    (out / "quality.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    for s in sys.argv[1:] or sys.exit(__doc__):
        r = verify(s)
        print("QA PASSED:", s, json.dumps({k: r[k] for k in ("pages", "source_rows", "off_canvas")}))
