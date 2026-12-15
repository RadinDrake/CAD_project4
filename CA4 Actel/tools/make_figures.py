#!/usr/bin/env python3
"""Draws docs/diagrams/controller_fsm.png and docs/diagrams/datapath_controller.png"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "diagrams")
BLUE, ORANGE, GREEN, BLACK = "#1f5fbf", "#c05a00", "#1a8a3a", "#111111"


def arrow(ax, p, q, color=BLACK, ls="-", lw=1.4, rad=0.0, ms=12):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw,
                                 linestyle=ls, connectionstyle="arc3,rad=%s" % rad, shrinkA=0, shrinkB=0))


def poly(ax, pts, color=BLACK, ls="-", lw=1.4, head=True):
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, ls=ls, lw=lw, solid_capstyle="butt")
    if head:
        arrow(ax, pts[-2], pts[-1], color, ls, lw)
    else:
        ax.plot([pts[-2][0], pts[-1][0]], [pts[-2][1], pts[-1][1]], color=color, ls=ls, lw=lw)


def label(ax, x, y, s, color=BLACK, size=8, rot=0, ha="center", va="center", bold=False, box=False):
    ax.text(x, y, s, color=color, fontsize=size, rotation=rot, ha=ha, va=va,
            fontweight="bold" if bold else "normal",
            bbox=dict(boxstyle="square,pad=0.15", fc="white", ec="none") if box else None)


def block(ax, x0, y0, x1, y1, title, sub="", fc="#dbe8f7", size=9):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle="round,pad=0,rounding_size=1.2",
                                fc=fc, ec="#222", lw=1.3))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if sub:
        label(ax, cx, cy + 1.6, title, size=size, bold=True)
        label(ax, cx, cy - 1.8, sub, size=size - 2, color="#444")
    else:
        label(ax, cx, cy, title, size=size, bold=True)


# ---------------------------------------------------------------------------
def fsm():
    fig, ax = plt.subplots(figsize=(16, 9))
    ax.set_xlim(0, 112)
    ax.set_ylim(0, 64)
    ax.axis("off")
    ax.set_title("controller FSM", fontsize=14, fontweight="bold")
    names = ["S_IDLE", "S_SUB", "S_TREE1", "S_TREE2", "S_CPA", "S_UPD", "S_VALID", "S_GUARD"]
    outs = ["ld_x = sample_en & !busy", "sn valid, d = sn - s2\nld_b0=1, sel_coef=0",
            "ld_a1=1, sel_coef=1\nMAC tree (B0*d)", "ld_a2=1, sel_coef=2\nMAC tree merge",
            "s_row + c_row\n(prefix adder)", "ld_y=1  (y1,y2,s1,s2)\nclamp", "y_valid=1", "busy=1\n(guard cycle)"]
    cyc = ["cycle 0", "cycle 1", "cycle 2", "cycle 3", "cycle 4", "cycle 5", "cycle 6", "cycle 7"]
    xs = [9 + i * 13.5 for i in range(8)]
    y, r = 44, 4.2
    for i, (x, n) in enumerate(zip(xs, names)):
        ax.add_patch(Circle((x, y), r, fc="#dbe8f7", ec="#14253d", lw=2))
        label(ax, x, y, n, size=9.5, bold=True)
        label(ax, x, y - r - 4.4, outs[i], color=BLUE, size=8)
        label(ax, x, y - r - 1.4, cyc[i], color="#555", size=8)
    arrow(ax, (xs[0] - 8.5, y), (xs[0] - r, y), lw=2)
    label(ax, xs[0] - 5.5, y + 2.2, "reset", size=9)
    tl = ["T1", "T2", "T3", "T4", "T5", "T6", "T7"]
    for i in range(7):
        arrow(ax, (xs[i] + r, y), (xs[i + 1] - r, y), lw=2)
        label(ax, (xs[i] + xs[i + 1]) / 2, y + 2.4, tl[i], color=ORANGE, bold=True, size=9, box=True)
    # self loop on idle
    ax.add_patch(FancyArrowPatch((xs[0] - 3.0, y + 2.9), (xs[0] - 0.6, y + r - 0.05),
                                 connectionstyle="arc3,rad=-2.0", arrowstyle="-|>", mutation_scale=14, lw=2,
                                 color=BLACK))
    label(ax, xs[0] - 2.2, y + r + 4.6, "a", color=ORANGE, bold=True, size=9, box=True)
    # return path S_GUARD -> S_IDLE
    top = y + r + 9
    poly(ax, [(xs[7], y + r), (xs[7], top), (xs[0] + 3.0, top), (xs[0] + 3.0, y + 3.0)], BLACK, lw=2)
    label(ax, (xs[0] + xs[7]) / 2, top, "T8  (always, cycle 8: the next sample may be accepted)", color=ORANGE,
          bold=True, size=9, box=True)
    txt = [
        "a   !(sample_en & !busy)                      : stay in S_IDLE (busy = OR of tok[6:0])",
        "T1  sample_en & !busy                         : tok <= 1 (ld_x=1: saturation LUT latches x_in)",
        "T2  always                                    : B0 <= coef_ROM[0]; d = sn - s[n-2] is registered (d_reg)",
        "T3  always                                    : A1 <= coef_ROM[1]; carry-save tree runs (pp + FA stages)",
        "T4  always                                    : A2 <= coef_ROM[2]; tree result (s_row, c_row) registered",
        "T5  always                                    : tn_reg <= (s_row + c_row)[15:6]",
        "T6  always                                    : ld_y: y1 <= clamp(tn), y2 <= y1, s1 <= sn, s2 <= s1",
        "T7  always                                    : y_valid=1 for one cycle (testbench stores y_out)",
        "T8  always                                    : back to S_IDLE",
        "one-hot implementation: tok[0]=S_SUB ... tok[6]=S_GUARD, S_IDLE = (tok == 0).   outputs are the token bits themselves",
        "(ld_b0=tok[0], ld_a1=tok[1], ld_a2=tok[2], sel_coef={tok[2],tok[1]}, ld_y=tok[4], y_valid=tok[5]); no decoding logic.",
    ]
    for i, t in enumerate(txt):
        ax.text(1, 19.5 - i * 1.7, t, family="monospace", fontsize=8.6, va="center")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "controller_fsm.png"), dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------------------
def datapath():
    fig, ax = plt.subplots(figsize=(18, 11))
    ax.set_xlim(-2, 140)
    ax.set_ylim(-4, 80)
    ax.axis("off")
    ax.set_title("Actel filter - data path and controller interface", fontsize=14, fontweight="bold")
    REG, MEM, CMP = "#fff4c2", "#e3f3e3", "#dbe8f7"

    # controller
    block(ax, 14, 68, 124, 78, "controller (one-hot token FSM)", fc="#ffe9c7", size=12)
    label(ax, 69, 71.6, "inputs :  clk, rst, sample_en", color=BLUE, size=9)
    label(ax, 69, 69.6, "outputs:  ld_x, ld_b0, ld_a1, ld_a2, sel_coef[1:0], ld_y, y_valid", color=ORANGE, size=9)
    label(ax, 0.5, 76, "clk, rst, sample_en", bold=True, ha="left", size=10)
    poly(ax, [(0, 74.5), (14, 74.5)], BLUE, "--")
    arrow(ax, (124, 74), (136, 74), lw=1.6)
    label(ax, 131, 76, "y_valid", bold=True, size=10)

    # coefficient band
    block(ax, 10, 54, 26, 62, "coef_ROM", "4 x 8 (SYNC=0)", MEM)
    block(ax, 38, 54, 48, 62, "b0reg", "ld_b0", REG)
    block(ax, 54, 54, 64, 62, "a1reg", "ld_a1", REG)
    block(ax, 70, 54, 80, 62, "a2reg", "ld_a2", REG)
    poly(ax, [(22, 62), (22, 64.5), (41.5, 64.5)], BLACK, head=False)
    for x in (41.5, 57.5, 73.5):
        if x != 41.5:
            ax.plot([x - 16, x], [64.5, 64.5], color=BLACK, lw=1.4)
        arrow(ax, (x, 64.5), (x, 62))
    label(ax, 30, 66, "coef[7:0]", size=8)
    # controller -> coef block (orange)
    poly(ax, [(14.5, 68), (14.5, 62)], ORANGE, "--")
    label(ax, 11.5, 65.4, "sel_coef[1:0]", ORANGE, 8, rot=90)
    for x, n in ((46, "ld_b0"), (62, "ld_a1"), (78, "ld_a2")):
        poly(ax, [(x, 68), (x, 62)], ORANGE, "--")
        label(ax, x - 2, 65.5, n, ORANGE, 8, rot=90)
    # regs -> tree bus
    for x in (44, 60, 76):
        ax.plot([x, x], [54, 52], color=BLACK, lw=1.4)
    ax.plot([44, 86], [52, 52], color=BLACK, lw=1.4)
    arrow(ax, (86, 52), (86, 50))
    label(ax, 66, 50.5, "B0, A1, A2", size=8)

    # row A
    label(ax, 6.5, 47, "x_in[7:0]", bold=True, size=10)
    block(ax, 14, 40, 22, 48, "inv", "x[7]", CMP)
    block(ax, 26, 40, 40, 48, "sat_LUT", "ROM 256x8, SYNC=1", MEM)
    block(ax, 46, 40, 60, 48, "sub", "d = sn - s2 (W=9)", CMP)
    block(ax, 64, 40, 74, 48, "d_reg", "9 FF", REG)
    block(ax, 80, 30, 100, 50, "mac_tree", "T = B0*d - A1*y1\n- A2*y2 + 32\ncarry-save, pipelined", CMP)
    arrow(ax, (1, 44), (14, 44))
    arrow(ax, (22, 44), (26, 44))
    label(ax, 24, 45.6, "index", size=7)
    arrow(ax, (40, 44), (46, 44))
    label(ax, 43, 45.6, "sn", size=7)
    arrow(ax, (60, 44), (64, 44))
    arrow(ax, (74, 44), (80, 44))
    label(ax, 77, 45.6, "d", size=7)
    # ld_x
    poly(ax, [(33, 68), (33, 48)], ORANGE, "--")
    label(ax, 31.2, 56.5, "ld_x", ORANGE, 8, rot=90)

    # s history
    block(ax, 28, 26, 38, 32, "s1reg", "", REG, size=8.5)
    block(ax, 44, 26, 54, 32, "s2reg", "", REG, size=8.5)
    poly(ax, [(42, 44), (42, 36), (33, 36), (33, 32)], BLACK)
    arrow(ax, (38, 29), (44, 29))
    poly(ax, [(52, 32), (52, 40)], BLACK)
    label(ax, 54.4, 36, "s2", size=7)
    # ld_y to s regs (left margin)
    poly(ax, [(14.5, 68), (14.5, 66.5), (2, 66.5), (2, 23), (33, 23), (33, 26)], ORANGE, "--")
    ax.plot([33, 49], [23, 23], color=ORANGE, ls="--", lw=1.4)
    arrow(ax, (49, 23), (49, 26), ORANGE, "--")
    label(ax, 12, 24.4, "ld_y", ORANGE, 8)

    # right part
    block(ax, 108, 40, 124, 48, "cpa", "s_row + c_row (W=16)", CMP)
    block(ax, 108, 26, 124, 34, "tn_reg", "T[15:6]  10 FF", REG)
    block(ax, 108, 12, 124, 20, "clamp", "2 c1 levels", CMP)
    block(ax, 90, 12, 102, 20, "y1reg", "= y_out", REG)
    block(ax, 90, 0, 102, 8, "y2reg", "", REG)
    arrow(ax, (100, 44), (108, 44))
    label(ax, 104, 45.6, "s_row, c_row", size=7)
    arrow(ax, (116, 40), (116, 34))
    arrow(ax, (116, 26), (116, 20))
    label(ax, 119, 23, "tn[9:0]", size=7)
    arrow(ax, (108, 16), (102, 16))
    label(ax, 105, 17.6, "y_next", size=7)
    arrow(ax, (96, 12), (96, 8))
    # outputs / feedback
    arrow(ax, (90, 16), (80, 16))
    label(ax, 74, 16, "y_out[7:0]", bold=True, size=10)
    poly(ax, [(94, 20), (94, 30)], GREEN)
    label(ax, 91.8, 25, "y1", GREEN, 7.5)
    poly(ax, [(102, 4), (105.5, 4), (105.5, 24), (97, 24), (97, 30)], GREEN)
    label(ax, 100.5, 22.6, "y2", GREEN, 7.5)
    # ld_y to y regs
    poly(ax, [(124, 74), (130, 74), (130, 10), (99.5, 10)], ORANGE, "--", head=False)
    ax.plot([99.5, 99.5], [8, 12], color=ORANGE, ls="--", lw=1.4)
    arrow(ax, (99.5, 10), (99.5, 12), ORANGE, "--")
    arrow(ax, (99.5, 10), (99.5, 8), ORANGE, "--")
    label(ax, 127.4, 40, "ld_y  (also s1reg, s2reg)", ORANGE, 8, rot=90)

    # legend
    label(ax, 0.5, -2.5, "solid black: data      dashed orange: controller outputs      dashed blue: status / inputs      "
          "green: recursive y feedback (A1*y1, A2*y2 are pre-computed while the next sample has not yet arrived)",
          ha="left", size=9)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "datapath_controller.png"), dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    fsm()
    datapath()
    print("figures written to", os.path.normpath(OUT))
