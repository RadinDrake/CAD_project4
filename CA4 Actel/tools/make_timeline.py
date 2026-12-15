#!/usr/bin/env python3
"""Draws docs/diagrams/timeline.svg : what happens in every clock cycle."""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "diagrams", "timeline.svg")
C0, C1 = -2, 8
W, X0, ROW, Y0 = 84, 250, 34, 70
rows = [
    ("controller", [(0, 0, "start/ld_x", "#ffe9c7"), (1, 7, "token tok[0..6]", "#fff2b3")]),
    ("sat LUT", [(0, 0, "latch x", "#f7d6d6"), (1, 1, "sn valid", "#fbeaea")]),
    ("d = sn - s2", [(1, 1, "6 lvl", "#d9f2d9")]),
    ("coef ROM -> regs", [(1, 1, "B0", "#fff2b3"), (2, 2, "A1", "#fff2b3"), (3, 3, "A2", "#fff2b3")]),
    ("MAC tree: A1*y1, A2*y2 (prev. y)", [(-2, -1, "pp + FA tree (A1,A2 part)", "#d9f2d9"), (0, 1, "regs", "#eef3ff")]),
    ("MAC tree: B0*d + merge", [(2, 2, "pp + FA", "#d9f2d9"), (3, 3, "FA (merge)", "#d9f2d9")]),
    ("CPA 16 bit", [(4, 4, "6 lvl", "#d9f2d9")]),
    ("clamp -> y1,y2,s1,s2", [(5, 5, "2 lvl + ld_y", "#d9f2d9")]),
    ("y_out / y_valid", [(6, 6, "y_valid=1", "#ffd1a8")]),
]
H = Y0 + ROW * (len(rows) + 1) + 20
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="Helvetica" font-size="11">' %
       (X0 + W * (C1 - C0 + 1) + 20, H),
       '<rect width="100%" height="100%" fill="white"/>',
       '<text x="10" y="22" font-size="14" font-weight="bold">Timeline of one sample (cycle 0 = sample_en high; the next sample may arrive in cycle 8)</text>']
for c in range(C0, C1 + 1):
    x = X0 + (c - C0) * W
    svg.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#bbb"/>' % (x, Y0 - 20, x, H - 10))
    svg.append('<text x="%d" y="%d" text-anchor="middle" font-weight="bold">cycle %d</text>' % (x + W / 2, Y0 - 6, c))
svg.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#bbb"/>' % (X0 + (C1 - C0 + 1) * W, Y0 - 20, X0 + (C1 - C0 + 1) * W, H - 10))
for r, (name, items) in enumerate(rows):
    y = Y0 + r * ROW
    svg.append('<text x="10" y="%d">%s</text>' % (y + 20, name))
    for a, b, label, col in items:
        x = X0 + (a - C0) * W + 3
        w = (b - a + 1) * W - 6
        svg.append('<rect x="%d" y="%d" width="%d" height="%d" rx="5" fill="%s" stroke="#555"/>' % (x, y + 4, w, ROW - 10, col))
        svg.append('<text x="%d" y="%d" text-anchor="middle">%s</text>' % (x + w / 2, y + 22, label))
svg.append("</svg>")
open(OUT, "w").write("\n".join(svg))
print("wrote", os.path.normpath(OUT))
