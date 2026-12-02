#!/usr/bin/env python3
"""Generate examples/demo/paper.pdf: a SYNTHETIC 4-page paper for the PaperDeck demo.

GateLite, ToyBench and every number in it are invented. It exists so the full
pipeline (evidence gate -> PPTX -> render -> QA) runs without shipping anyone's
real paper. Re-running it rewrites paper.pdf; the demo plan pins its sha256.
"""
from pathlib import Path
import pymupdf

HERE = Path(__file__).resolve().parent
W, H = 595, 842
X0, X1 = 64, 531
INK = (0.09, 0.09, 0.09)
GREY = (0.42, 0.44, 0.47)
BLUE = (0.15, 0.39, 0.92)


def para(page, y, text, size=10.2, font="helv", h=None, color=INK):
    """Wrapped paragraph; returns the y after it."""
    h = h or 400
    rect = pymupdf.Rect(X0, y, X1, y + h)
    left = page.insert_textbox(rect, text, fontsize=size, fontname=font, color=color, lineheight=1.35)
    return y + h - left + 6


def heading(page, y, text):
    page.insert_text((X0, y), text, fontsize=12, fontname="hebo", color=INK)
    return y + 10


def table(page, y, lines, caption):
    page.insert_text((X0, y), caption, fontsize=9.5, fontname="hebo", color=INK)
    y += 8
    page.draw_line((X0, y), (X1, y), color=INK, width=.8)
    for i, line in enumerate(lines):
        y += 15
        page.insert_text((X0 + 2, y), line, fontsize=8.6, fontname="cour", color=INK)
        if i == 0:
            page.draw_line((X0, y + 5), (X1, y + 5), color=INK, width=.5)
            y += 4
    page.draw_line((X0, y + 7), (X1, y + 7), color=INK, width=.8)
    return y + 22


def banner(page, n):
    page.insert_text((X0, 34), "PaperDeck synthetic example  -  NOT A REAL PUBLICATION  -  all methods, datasets and numbers are invented",
                     fontsize=7.2, fontname="helv", color=GREY)
    page.insert_text((W / 2 - 4, H - 30), str(n), fontsize=8, fontname="helv", color=GREY)


def box(page, r, label, sub="", strong=False):
    page.draw_rect(r, color=BLUE if strong else INK, fill=(0.92, 0.95, 1.0) if strong else (0.96, 0.96, 0.95), width=.9)
    page.insert_textbox(pymupdf.Rect(r.x0, r.y0 + 7, r.x1, r.y1), label, fontsize=9, fontname="hebo", align=1, color=INK)
    if sub:
        page.insert_textbox(pymupdf.Rect(r.x0, r.y0 + 21, r.x1, r.y1), sub, fontsize=7.6, fontname="helv", align=1, color=GREY)


def arrow(page, a, b):
    page.draw_line(a, b, color=INK, width=1)
    import math
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for d in (2.6, -2.6):
        page.draw_line(b, (b[0] - 6 * math.cos(ang + d / 6), b[1] - 6 * math.sin(ang + d / 6)), color=INK, width=1)


def figure(page, top):
    R = pymupdf.Rect
    noisy = R(80, top + 52, 160, top + 92)
    enc = R(190, top + 52, 270, top + 92)
    gate = R(305, top + 10, 405, top + 50)
    mask = R(305, top + 94, 405, top + 134)
    mix = R(430, top + 52, 520, top + 92)
    box(page, noisy, "Noisy STFT", "Y")
    box(page, enc, "Conv encoder", "features h")
    box(page, gate, "Gate head", "g = sigmoid(Wg h)", strong=True)
    box(page, mask, "Mask head", "d = tanh(Wm h)")
    box(page, mix, "Gated update", "S = Y x (1 + g x d)", strong=True)
    arrow(page, (160, top + 72), (190, top + 72))
    arrow(page, (270, top + 66), (305, top + 32))
    arrow(page, (270, top + 78), (305, top + 112))
    arrow(page, (405, top + 32), (430, top + 64))
    arrow(page, (405, top + 112), (430, top + 80))
    page.draw_line((120, top + 92), (120, top + 150), color=GREY, width=.7, dashes="[2 2] 0")
    page.draw_line((120, top + 150), (475, top + 150), color=GREY, width=.7, dashes="[2 2] 0")
    arrow(page, (475, top + 150), (475, top + 92))
    page.insert_text((200, top + 162), "noisy spectrum Y is passed through to the gated update", fontsize=7.4, fontname="helv", color=GREY)


def main():
    doc = pymupdf.open()

    p = doc.new_page(width=W, height=H); banner(p, 1)
    p.insert_textbox(pymupdf.Rect(X0, 60, X1, 120), "GateLite: Lightweight Gated Masking for Low-Compute Speech Enhancement",
                     fontsize=16, fontname="hebo", align=1, color=INK)
    p.insert_textbox(pymupdf.Rect(X0, 112, X1, 150), "Ada Example, Bo Placeholder\nDemo Lab, Fictional Institute of Signals",
                     fontsize=9.5, fontname="helv", align=1, color=GREY)
    y = heading(p, 170, "Abstract")
    y = para(p, y, (
        "Small speech enhancement models must decide, in every time-frequency bin, how strongly to modify the noisy "
        "spectrum. We propose GateLite, which predicts a bounded mask update together with a sigmoid gate from shared "
        "encoder features. On the stationary-noise split of ToyBench, GateLite improves PESQ by 0.24 (2.71 to 2.95) and "
        "SI-SDR by 0.82 dB (16.20 to 17.02 dB) over the parameter-matched CRN-small baseline. "
        "It does not beat CRN-large, which has 1.85M parameters and reaches 2.98 PESQ. "
        "Under babble noise, STOI is 88.1% versus 88.4% for CRN-small."), h=120)
    y = heading(p, y + 10, "1. Introduction")
    para(p, y, (
        "Mask-based enhancement is attractive on low-compute devices because the network only has to estimate a "
        "multiplicative correction. The difficulty is that small encoders produce unreliable features in bins dominated "
        "by noise, and a wrong correction there damages speech. Rather than enlarging the encoder, GateLite lets the model "
        "express how much it trusts its own correction. This toy paper exists only to demonstrate the PaperDeck pipeline."), h=150)

    p = doc.new_page(width=W, height=H); banner(p, 2)
    y = heading(p, 64, "2. Method")
    y = para(p, y, (
        "Motivation. A plain mask estimator must commit to a full update in every time-frequency bin, even where the "
        "encoder features are unreliable. GateLite separates what to change from how much to change it: a sigmoid gate "
        "decides how much of the mask update to trust in each time-frequency bin. The gate and the mask share the same "
        "encoder features, so the gate adds only 0.01M parameters."), h=110)
    figure(p, y + 6)
    cap_y = y + 186
    p.insert_textbox(pymupdf.Rect(X0, cap_y, X1, cap_y + 40),
                     "Figure 1: Overview of GateLite. A gate head and a mask head read the same encoder features; "
                     "the gated update leaves bins with g near 0 unchanged.", fontsize=8.6, fontname="helv", color=INK)
    y = para(p, cap_y + 44, (
        "Formulation. With encoder features h, the mask head predicts an update d = tanh(Wm h) and the gate head "
        "predicts g = sigmoid(Wg h). The enhanced spectrum is S = Y x (1 + g x d)   (1). When g is close to zero "
        "the bin is left as observed; when g is close to one the full update is applied."), h=90)

    p = doc.new_page(width=W, height=H); banner(p, 3)
    y = heading(p, 64, "3. Experiments")
    y = para(p, y, (
        "ToyBench is a synthetic benchmark with a stationary-noise split and a babble-noise split. CRN-small is a "
        "convolutional recurrent baseline with the same parameter budget as GateLite; CRN-large is a wider version. "
        "All models are trained once with the same recipe. PESQ, STOI and SI-SDR are higher-is-better."), h=80)
    table(p, y + 6, [
        "Condition   Model            Params(M)  PESQ  STOI(%)  SI-SDR(dB)",
        "Stationary  Noisy            -          1.97  91.5     8.45",
        "Stationary  CRN-small        0.47       2.71  93.1     16.20",
        "Stationary  CRN-large        1.85       2.98  93.9     17.35",
        "Stationary  GateLite (ours)  0.48       2.95  93.8     17.02",
        "Babble      Noisy            -          1.62  84.0     3.10",
        "Babble      CRN-small        0.47       2.21  88.4     9.85",
        "Babble      CRN-large        1.85       2.47  89.9     11.02",
        "Babble      GateLite (ours)  0.48       2.30  88.1     10.41",
    ], "Table 1: Main results on ToyBench.")

    p = doc.new_page(width=W, height=H); banner(p, 4)
    y = table(p, 70, [
        "Variant                Params(M)  PESQ  SI-SDR(dB)",
        "GateLite (full)        0.48       2.95  17.02",
        "w/o gate (mask only)   0.47       2.76  16.31",
        "w/o tanh branch        0.47       2.88  16.70",
    ], "Table 2: Ablation on the stationary split of ToyBench.")
    y = para(p, y + 4, (
        "Removing the gate costs 0.19 PESQ, which is the largest single drop in Table 2. "
        "Replacing the tanh update by an unbounded linear update also hurts."), h=50)
    y = heading(p, y + 8, "4. Limitations")
    y = para(p, y, (
        "All results are single runs; we report no confidence intervals. Real-time factor and latency were not measured. "
        "ToyBench is synthetic; no real recordings are evaluated. We did not visualise the learned gate values."), h=70)
    y = heading(p, y + 8, "5. Conclusion")
    para(p, y, ("A per-bin gate on top of a bounded mask update is a cheap way to let a small enhancement model hold back "
                "where its features are unreliable. Whether this transfers to real recordings is untested."), h=60)

    doc.set_metadata({"title": "GateLite (synthetic PaperDeck example)", "author": "PaperDeck",
                      "creationDate": "D:20260101000000Z", "modDate": "D:20260101000000Z"})
    out = HERE / "paper.pdf"
    doc.save(out, garbage=4, deflate=True, no_new_id=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
