#!/usr/bin/env python3
"""
Generator of mac_tree.v -- the carry-save multiply-accumulate tree of the
vocal-FX filter, built only from Actel c1/c2/register modules.

    T = B0*d - A1*y1 - A2*y2 + 32           (mod 2^16)

The generator
  * turns the three 8-bit-coefficient multiplications into partial-product
    bits (AND / NAND cells), removing every sign extension with the usual
    "invert the sign bit, add a constant" trick, and folds ALL constants
    (sign-extension corrections, two's-complement "+1"s and the rounding 32)
    into ONE constant row K;
  * compresses the resulting bit columns to two rows with a timing driven
    three-greedy (earliest three bits first) full-adder tree;
  * tracks for every bit its arrival time (cycle, #Actel levels in that
    cycle).  Whenever a cell would need more than MAXLVL levels inside a
    clock cycle (6 levels * 40 ps = 240 ps < 250 ps) the operands are moved
    through pipeline registers into the next cycle (automatic retiming).

The pipeline is free running (no enables): inputs are stable for the whole
computation window, therefore every register only has to forward data.

Usage:  python3 gen_mac_tree.py [-o mac_tree.v]
"""
import argparse
import random
import sys
from collections import defaultdict

MAXLVL = 6
NEG_INF = -10**9

# Arrival cycle of the operands (cycle 0 = cycle in which sample_en is high).
# y1/y2/A1/A2 are the registers updated at the end of cycle 5 of the previous
# sample, i.e. they are valid from cycle -2 on; d/B0 are valid from cycle 2.
ARRIVAL = {"y1": -2, "y2": -2, "a1": -2, "a2": -2, "b0": 2, "d": 2}
WIDTH = 16


class Sig:
    __slots__ = ("name", "cyc", "lvl", "const")

    def __init__(self, name, cyc, lvl, const=None):
        self.name, self.cyc, self.lvl, self.const = name, cyc, lvl, const

    def key(self):
        return (self.cyc, self.lvl)


ONE = Sig("1'b1", NEG_INF, 0, const=1)


class Netlist:
    def __init__(self):
        self.cells = []          # (kind, instance, ports dict)
        self.regs = {}           # cycle -> list of (src name, dst name)
        self.delayed = {}        # (name, cycle) -> Sig
        self.nwire = 0
        self.wires = []
        self.stats = {"fn2": 0, "fa": 0, "fa_sum": 0, "fa_one": 0, "reg_bits": 0}
        self.by_cycle = defaultdict(lambda: defaultdict(int))   # cycle -> kind -> count

    def wire(self, hint="n"):
        self.nwire += 1
        name = "%s%d" % (hint, self.nwire)
        self.wires.append(name)
        return name

    # ---- pipeline registers -------------------------------------------
    def at_cycle(self, s, cyc):
        """Return s as a level-0 signal valid in cycle `cyc` (>= s.cyc)."""
        if s.const is not None:
            return s
        if cyc == s.cyc and s.lvl == 0:
            return s
        assert cyc > s.cyc or (cyc == s.cyc and s.lvl == 0), (s.name, s.cyc, cyc)
        cur = s
        for k in range(s.cyc + 1, cyc + 1):
            key = (s.name, k)
            if key not in self.delayed:
                src = cur
                dst = self.wire("q")
                self.regs.setdefault(k, []).append((src.name, dst))
                self.stats["reg_bits"] += 1
                self.delayed[key] = Sig(dst, k, 0)
            cur = self.delayed[key]
        return cur

    # ---- cells ----------------------------------------------------------
    def fn2(self, tt, a, b):
        c = max(a.cyc, b.cyc)
        a, b = self.at_cycle(a, c), self.at_cycle(b, c)
        lvl = max(a.lvl, b.lvl) + 1
        if lvl > MAXLVL:
            raise RuntimeError("fn2 does not fit in a cycle")
        out = self.wire("p")
        self.cells.append(("fn2", {"TT": tt}, {"a": a.name, "b": b.name, "y": out}))
        self.stats["fn2"] += 1
        self.by_cycle[c]["fn2"] += 1
        return Sig(out, c, lvl)

    def full_adder(self, x, y, z, want_carry=True):
        """Compress three bits (any of them may be the constant 1)."""
        bits = sorted([x, y, z], key=Sig.key)
        if bits[0].const == 1:
            a, b = bits[1], bits[2]
            c = max(a.cyc, b.cyc)
            la, lb = [(0 if t.cyc < c else t.lvl) for t in (a, b)]
            lvl = max(la, lb) + 1
            if lvl > MAXLVL:
                c += 1
                la = lb = 0
                lvl = 1
            a, b = self._align(a, c, la), self._align(b, c, lb)
            s, cy = self.wire("s"), (self.wire("c") if want_carry else "")
            if want_carry:
                self.cells.append(("fa_one", {}, {"a": a.name, "b": b.name, "s": s, "cy": cy}))
                self.stats["fa_one"] += 1
                self.by_cycle[c]["fa_one"] += 1
            else:
                self.cells.append(("fn2", {"TT": 0b1001}, {"a": a.name, "b": b.name, "y": s}))
                self.stats["fn2"] += 1
                self.by_cycle[c]["fn2"] += 1
            return Sig(s, c, lvl), (Sig(cy, c, lvl) if want_carry else None)
        a, b, cc = bits
        c = cc.cyc
        la, lb, lc = [(0 if t.cyc < c else t.lvl) for t in (a, b, cc)]
        p = max(la, lb) + 1
        s_lvl = max(p, lc) + 1
        if s_lvl > MAXLVL:
            c += 1
            la = lb = lc = 0
            s_lvl, cy_lvl = 2, 1
        else:
            cy_lvl = max(la, lb, lc) + 1
        a, b, cc = (self._align(t, c, l) for t, l in ((a, la), (b, lb), (cc, lc)))
        s, cy = self.wire("s"), (self.wire("c") if want_carry else "")
        if want_carry:
            self.cells.append(("fa", {}, {"a": a.name, "b": b.name, "c": cc.name, "s": s, "cy": cy}))
            self.stats["fa"] += 1
            self.by_cycle[c]["fa"] += 1
        else:
            self.cells.append(("fa_sum", {}, {"a": a.name, "b": b.name, "c": cc.name, "s": s}))
            self.stats["fa_sum"] += 1
            self.by_cycle[c]["fa_sum"] += 1
        return Sig(s, c, s_lvl), (Sig(cy, c, cy_lvl) if want_carry else None)

    def _align(self, t, c, lvl):
        if t.cyc == c and t.lvl == lvl:
            return t
        return self.at_cycle(t, c)


# ---------------------------------------------------------------------------
# partial products and the constant row
# ---------------------------------------------------------------------------
def build_columns(nl):
    cols = [[] for _ in range(WIDTH)]
    const = 32

    def operand(name, n):
        return [Sig("%s[%d]" % (name, i), ARRIVAL[name], 0) for i in range(n)]

    def multiplier(coef, v, n, negate):
        """add +/- coef*v (coef: 8-bit signed, v: n-bit signed) to the columns"""
        nonlocal const
        for j in range(8):
            cj = Sig("%s[%d]" % (coef, j), ARRIVAL[coef], 0)
            # row j contributes  s * 2^j * (cj ? v : 0)  where
            #   s = +1 for j<7, -1 for j=7   (coefficient MSB has weight -128)
            #   and the whole product is negated when `negate`
            neg_row = (j == 7) != negate
            for i in range(n):
                pos = i + j
                sign_bit = (i == n - 1)
                # an AND bit is "plain", a NAND bit is "inverted"
                #   plain row    : value  sum_{i<n-1} b_i 2^(i+j) - b_{n-1} 2^(n-1+j)
                #   inverted row : ~P_j = low ones + sum ~b_i + sign part
                nand = (neg_row != sign_bit)
                cell_tt = 0b0111 if nand else 0b1000
                if pos < WIDTH:
                    cols[pos].append(nl.fn2(cell_tt, cj, v[i]))
            top = n - 1 + j
            if neg_row:
                # ~P_j : low j bits are ones, sign extension handled by
                # b_{n-1}*2^top - 2^top
                const += (1 << j) - 1 - (1 << top) + 1   # +1: two's complement of the row
            else:
                const += -(1 << top)
        return

    d, y1, y2 = operand("d", 9), operand("y1", 8), operand("y2", 8)
    multiplier("b0", d, 9, negate=False)
    multiplier("a1", y1, 8, negate=True)
    multiplier("a2", y2, 8, negate=True)
    const %= 1 << WIDTH
    for i in range(WIDTH):
        if (const >> i) & 1:
            cols[i].append(ONE)
    return cols, const


def compress(nl, cols):
    for i in range(WIDTH):
        col = cols[i]
        while len(col) > 2:
            col.sort(key=Sig.key)
            x, y, z = col[0], col[1], col[2]
            del col[:3]
            s, cy = nl.full_adder(x, y, z, want_carry=(i + 1 < WIDTH))
            col.append(s)
            if cy is not None:
                cols[i + 1].append(cy)
    return cols


# ---------------------------------------------------------------------------
# netlist evaluation (functional check of the generated structure)
# ---------------------------------------------------------------------------
def evaluate(nl, rows, inputs):
    val = {"1'b1": 1, "1'b0": 0}
    for name, v in inputs.items():
        w = {"d": 9}.get(name, 8)
        for i in range(w):
            val["%s[%d]" % (name, i)] = (v >> i) & 1
    # registers are transparent for a functional check
    for k in sorted(nl.regs):
        pass
    alias = {}
    for k, lst in nl.regs.items():
        for src, dst in lst:
            alias[dst] = src

    def get(n):
        while n in alias:
            n = alias[n]
        return val[n]

    for kind, par, pt in nl.cells:
        if kind == "fn2":
            idx = (get(pt["a"]) << 1) | get(pt["b"])
            val[pt["y"]] = (par["TT"] >> idx) & 1
        elif kind in ("fa", "fa_sum"):
            a, b, c = get(pt["a"]), get(pt["b"]), get(pt["c"])
            val[pt["s"]] = a ^ b ^ c
            if pt.get("cy"):
                val[pt["cy"]] = (a & b) | (a & c) | (b & c)
        else:
            a, b = get(pt["a"]), get(pt["b"])
            val[pt["s"]] = 1 ^ a ^ b
            if pt["cy"]:
                val[pt["cy"]] = a | b
    out = 0
    for r in rows:
        for i, s in enumerate(r):
            out += get(s.name if isinstance(s, Sig) else s) << i
    return out % (1 << WIDTH)


def signed(v, n):
    return v - (1 << n) if v >> (n - 1) else v


def self_check(nl, rows, trials=3000):
    rnd = random.Random(7)
    for t in range(trials):
        iv = {k: rnd.randrange(1 << (9 if k == "d" else 8)) for k in ARRIVAL}
        if t < 8:
            iv = {k: (0 if t % 2 else (1 << (9 if k == "d" else 8)) - 1) for k in ARRIVAL}
        ref = (signed(iv["b0"], 8) * signed(iv["d"], 9)
               - signed(iv["a1"], 8) * signed(iv["y1"], 8)
               - signed(iv["a2"], 8) * signed(iv["y2"], 8) + 32) % (1 << WIDTH)
        got = evaluate(nl, rows, iv)
        if got != ref:
            sys.exit("self-check FAILED: %s -> got %04x expected %04x" % (iv, got, ref))


# ---------------------------------------------------------------------------
# Verilog emission
# ---------------------------------------------------------------------------
def emit(nl, rows_out, out_cycle, const, path):
    L = []
    w = L.append
    w("`timescale 1ps / 1ps")
    w("")
    w("// ===========================================================================")
    w("// mac_tree.v  --  GENERATED by tools/gen_mac_tree.py  (do not edit by hand)")
    w("//")
    w("//   T = B0*d - A1*y1 - A2*y2 + 32      (16-bit, carry-save: T = s_row + c_row)")
    w("//")
    w("// Only Actel c1/c2 modules (through fn2/fa/fa_one) and `register` are used.")
    w("// Free-running pipeline, at most %d Actel levels (%d ps) between registers." % (MAXLVL, MAXLVL * 40))
    w("//")
    w("// Operand arrival (cycle 0 = cycle in which sample_en is high):")
    for k in sorted(ARRIVAL, key=lambda x: (ARRIVAL[x], x)):
        w("//     %-3s valid from cycle %+d" % (k, ARRIVAL[k]))
    w("// Result (s_row/c_row) valid from cycle %+d." % out_cycle)
    w("// Folded constant row K = 16'h%04x (rounding 32, sign extension and 2's" % const)
    w("// complement corrections of all partial products).")
    w("// Cells: %d fn2 + %d fa + %d fa_sum + %d fa_one, %d pipeline register bits" %
      (nl.stats["fn2"], nl.stats["fa"], nl.stats["fa_sum"], nl.stats["fa_one"], nl.stats["reg_bits"]))
    w("// ===========================================================================")
    w("module mac_tree (")
    w("    input         clk,")
    w("    input  [7:0]  y1, y2,    // previous outputs y[n-1], y[n-2]")
    w("    input  [7:0]  a1, a2, b0,// coefficients")
    w("    input  [8:0]  d,         // s[n] - s[n-2]")
    w("    output [15:0] s_row,")
    w("    output [15:0] c_row")
    w(");")
    w("")
    names = nl.wires
    for i in range(0, len(names), 12):
        w("    wire " + ", ".join(names[i:i + 12]) + ";")
    w("")
    for k in sorted(nl.regs):
        lst = nl.regs[k]
        tag = ("m%d" % -k) if k < 0 else ("c%d" % k)
        n = len(lst)
        w("    // ---- pipeline stage: register boundary entering cycle %+d (%d bits)" % (k, n))
        w("    wire [%d:0] r_%s_d = {%s};" % (n - 1, tag, ", ".join(s for s, _ in reversed(lst))))
        w("    wire [%d:0] r_%s_q;" % (n - 1, tag))
        w("    register #(.W(%d)) r_%s (.clk(clk), .rst(1'b0), .ld(1'b1), .clr(1'b0), .d(r_%s_d), .q(r_%s_q));" % (n, tag, tag, tag))
        for idx, (_, dst) in enumerate(lst):
            w("    assign %s = r_%s_q[%d];" % (dst, tag, idx))
        w("")
    w("    // ---- partial products and carry-save compressor tree")
    for n_, (kind, par, pt) in enumerate(nl.cells):
        if kind == "fn2":
            w("    fn2 #(.TT(4'b%s)) u%d (.a(%s), .b(%s), .y(%s));" %
              (format(par["TT"], "04b"), n_, pt["a"], pt["b"], pt["y"]))
        elif kind == "fa_sum":
            w("    fa_sum u%d (.a(%s), .b(%s), .c(%s), .s(%s));" %
              (n_, pt["a"], pt["b"], pt["c"], pt["s"]))
        elif kind == "fa":
            w("    fa     u%d (.a(%s), .b(%s), .c(%s), .s(%s), .cy(%s));" %
              (n_, pt["a"], pt["b"], pt["c"], pt["s"], pt["cy"]))
        else:
            w("    fa_one u%d (.a(%s), .b(%s), .s(%s), .cy(%s));" %
              (n_, pt["a"], pt["b"], pt["s"], pt["cy"]))
    w("")
    for r, nm in zip(rows_out, ("s_row", "c_row")):
        for i, s in enumerate(r):
            w("    assign %s[%d] = %s;" % (nm, i, s))
        w("")
    w("endmodule")
    with open(path, "w", newline="\n") as f:
        f.write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default="mac_tree.v")
    args = ap.parse_args()

    nl = Netlist()
    cols, const = build_columns(nl)
    compress(nl, cols)

    rows = [[], []]
    for i in range(WIDTH):
        col = cols[i]
        for r in range(2):
            rows[r].append(col[r] if r < len(col) else None)

    out_cycle = max((s.cyc + (1 if s.lvl > 0 else 0)) for r in rows for s in r
                    if s is not None and s.const is None)
    final = [[], []]
    for r in range(2):
        for s in rows[r]:
            if s is None:
                final[r].append(Sig("1'b0", NEG_INF, 0, const=0))
            else:
                final[r].append(nl.at_cycle(s, out_cycle))
    self_check(nl, final)
    emit(nl, [[s.name for s in r] for r in final], out_cycle, const, args.out)
    print("mac_tree: %d fn2, %d fa, %d fa_one, %d reg bits, result valid from cycle %+d, K=%04x"
          % (nl.stats["fn2"], nl.stats["fa"], nl.stats["fa_one"], nl.stats["reg_bits"], out_cycle, const))
    print("cycle   pp(fn2)   fa   fa_one   register bits entering the cycle")
    for c in sorted(set(nl.by_cycle) | set(nl.regs)):
        b = nl.by_cycle[c]
        print("%+5d   %7d %4d %8d   %d" % (c, b["fn2"], b["fa"], b["fa_one"], len(nl.regs.get(c, []))))


if __name__ == "__main__":
    main()
