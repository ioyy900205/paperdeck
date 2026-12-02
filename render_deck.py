#!/usr/bin/env python3
"""Render output/<slug>/<slug>.pptx -> PDF (LibreOffice) -> page-NN.png + overview.png.

QA and human review look at these real renders, never at the source code.
LibreOffice binary: $PAPERDECK_SOFFICE, else `soffice` / `libreoffice` on PATH.
"""
from __future__ import annotations
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
import pymupdf
from PIL import Image, ImageDraw, ImageFont
from deck_build import OUTPUT


def soffice() -> str:
    for c in (os.environ.get("PAPERDECK_SOFFICE"), "soffice", "libreoffice",
              "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if c and (shutil.which(c) or Path(c).is_file()):
            return shutil.which(c) or c
    sys.exit("ERROR: LibreOffice not found. Install it or set PAPERDECK_SOFFICE.")


def label_font(size):
    for f in ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/System/Library/Fonts/Supplemental/Arial.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def render(slug: str) -> Path:
    out = OUTPUT / slug
    pptx = out / (slug + ".pptx")
    if not pptx.is_file():
        sys.exit(f"ERROR: {pptx} not found; run deck_build.py {slug} first.")
    with tempfile.TemporaryDirectory(prefix="paperdeck_lo_") as profile:
        subprocess.run([soffice(), f"-env:UserInstallation=file://{profile}", "--headless",
                        "--convert-to", "pdf", "--outdir", str(out), str(pptx)],
                       check=True, stdout=subprocess.DEVNULL)
    pdf = pymupdf.open(out / (slug + ".pdf"))
    sheet = Image.new("RGB", (2080, 1340), "#e8eae9")
    draw = ImageDraw.Draw(sheet); font = label_font(22)
    for i, page in enumerate(pdf, 1):
        png = out / f"page-{i:02d}.png"
        page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False).save(png)
        im = Image.open(png).convert("RGB"); im.thumbnail((1000, 563))
        x = 30 + ((i - 1) % 2) * 1040; y = 33 + ((i - 1) // 2) * 660
        sheet.paste(im, (x, y + 42))
        draw.text((x, y), f"{slug} / {i:02d}", font=font, fill="#181818")
    sheet.save(out / "overview.png", optimize=True)
    print("RENDERED:", out / (slug + ".pdf"), f"({len(pdf)} pages) + overview.png")
    return out


if __name__ == "__main__":
    for s in sys.argv[1:] or sys.exit(__doc__):
        render(s)
