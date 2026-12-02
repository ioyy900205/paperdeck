#!/usr/bin/env python3
"""Crop an author figure from the original PDF, unchanged, and print its plan entry.

  python tools/crop_figure.py paper.pdf --page 2 --clip 50 70 292 364 --dpi 240 \
      --out figs/fig1.png --label "Original Fig.1 · 系统总览，原图未改绘"

--clip is in PDF points (x0 y0 x1 y1, origin top-left; a page is ~595x842).
Find it with `--show-drawings`, which lists image and vector-drawing boxes on the page.
The printed JSON goes into plan["figures"]; the gate re-crops and compares pixels.
"""
import argparse, hashlib, json, pymupdf

a = argparse.ArgumentParser()
a.add_argument("pdf"); a.add_argument("--page", type=int, required=True)
a.add_argument("--clip", type=float, nargs=4); a.add_argument("--dpi", type=int, default=200)
a.add_argument("--out"); a.add_argument("--label", default="Original Fig.")
a.add_argument("--show-drawings", action="store_true")
ns = a.parse_args()
page = pymupdf.open(ns.pdf)[ns.page - 1]
if ns.show_drawings or not ns.clip:
    print("page rect:", list(page.rect))
    for img in page.get_image_info():
        print("image  ", [round(v, 1) for v in img["bbox"]])
    boxes = [d["rect"] for d in page.get_drawings()]
    if boxes:
        u = boxes[0]
        for r in boxes[1:]: u |= r
        print("drawings union", [round(v, 1) for v in u], f"({len(boxes)} paths)")
    raise SystemExit(0)
clip = pymupdf.Rect(ns.clip)
page.get_pixmap(clip=clip, dpi=ns.dpi, alpha=False).save(ns.out)
sha = hashlib.sha256(open(ns.out, "rb").read()).hexdigest()
print(json.dumps({"path": ns.out, "paper_page": ns.page, "label": ns.label,
                  "clip": [round(v, 2) for v in clip], "dpi": ns.dpi, "sha256": sha},
                 ensure_ascii=False, indent=2))
