#!/usr/bin/env python3
"""Print a PDF's text as whitespace-normalised blocks, to copy verbatim source rows.

  python tools/pdf_rows.py paper.pdf                 # every page
  python tools/pdf_rows.py paper.pdf --page 3        # one page
  python tools/pdf_rows.py paper.pdf --grep "PESQ"   # only blocks containing a string

A plan's source_rows[i].line must be a substring of the page text exactly as
printed here (whitespace collapsed). Copy, never retype, table rows.
"""
import argparse, pymupdf

a = argparse.ArgumentParser()
a.add_argument("pdf"); a.add_argument("--page", type=int); a.add_argument("--grep")
ns = a.parse_args()
doc = pymupdf.open(ns.pdf)
pages = [ns.page] if ns.page else range(1, len(doc) + 1)
for p in pages:
    for b in doc[p - 1].get_text("blocks"):
        line = " ".join(b[4].split())
        if line and (not ns.grep or ns.grep.lower() in line.lower()):
            print(f"p{p}  {line}")
