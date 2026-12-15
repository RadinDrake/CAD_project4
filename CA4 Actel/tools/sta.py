#!/usr/bin/env python3
"""
Static timing analysis + netlist audit of the Actel based design.

  * flattens the design with yosys (c1 / c2 / register / ROM are black boxes)
  * checks that nothing but Actel modules, `register` and the two ROMs is used
  * every c1 / c2 costs 40 ps (any input -> output), `register` and ROM cost 0
    (their clock-to-q is ignored, exactly like in the simulation model)
  * reports the longest register->register path, the longest path that
    starts at a primary input (the testbench changes inputs on the falling
    clock edge, so those paths only have half a clock period) and the
    module statistics.

Usage:  python3 tools/sta.py [--period 250] [--top top] [--paths 5]
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RTL = os.path.dirname(HERE)
RTL_FILES = ["cells.v", "fa.v", "adder.v", "mac_tree.v", "clamp.v",
             "controller.v", "datapath.v", "Top.v"]
STUBS = """
(* blackbox *) module c1(input A0, A1, SA, B0, B1, SB, S0, S1, output f);
endmodule
(* blackbox *) module c2(input D00, D01, D10, D11, A1, B1, A0, B0, output out);
endmodule
(* blackbox *) module register #(parameter W = 16) (input clk, rst, ld, clr, input [W-1:0] d, output [W-1:0] q);
endmodule
(* blackbox *) module ROM #(parameter W = 8, parameter DEPTH = 256, parameter AW = 8,
                            parameter FILE = "rom.mem", parameter SYNC = 0)
    (input clk, en, input [AW-1:0] addr, output [W-1:0] data);
endmodule
"""
GATE_DELAY = 40
COMB = {"c1", "c2"}
SEQ = {"register", "ROM"}


def flatten(top):
    with tempfile.TemporaryDirectory() as tmp:
        stub = os.path.join(tmp, "stubs.v")
        out = os.path.join(tmp, "net.json")
        with open(stub, "w") as f:
            f.write(STUBS)
        files = " ".join('"%s"' % os.path.join(RTL, f) for f in RTL_FILES)
        script = ("read_verilog -lib %s; read_verilog %s; hierarchy -top %s; "
                  "flatten; opt_clean; write_json %s" % (stub, files, top, out))
        r = subprocess.run(["yosys", "-q", "-p", script], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("yosys failed:\n" + r.stdout + r.stderr)
        with open(out) as f:
            return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", type=float, default=250.0)
    ap.add_argument("--top", default="top")
    ap.add_argument("--paths", type=int, default=3)
    args = ap.parse_args()

    js = flatten(args.top)
    mod = js["modules"][args.top]
    cells = {n: c for n, c in mod["cells"].items() if not c["type"].startswith("$scopeinfo")}

    bad = Counter(c["type"] for c in cells.values() if c["type"] not in COMB | SEQ)
    if bad:
        sys.exit("NON-ACTEL CELLS FOUND: %s" % dict(bad))

    counts = Counter()
    reg_bits = 0
    for c in cells.values():
        counts[c["type"]] += 1
        if c["type"] == "register":
            reg_bits += int(str(c["parameters"].get("W", "16")), 2)

    driver = {}                        # net bit -> (cell name, port)
    for n, c in cells.items():
        for port, bits in c["connections"].items():
            if c["port_directions"][port] == "output":
                for b in bits:
                    if isinstance(b, int):
                        driver[b] = (n, port)
    inputs = {b for p in mod["ports"].values() if p["direction"] == "input" for b in p["bits"]
              if isinstance(b, int)}

    sys.setrecursionlimit(100000)
    memo = {}

    def arrival(net):
        """-> {'R': (delay, prev_net, cell), 'I': ...}"""
        if net in memo:
            return memo[net]
        res = {}
        if net in driver:
            cn, port = driver[net]
            c = cells[cn]
            if c["type"] in SEQ:
                res["R"] = (0.0, None, cn)
            else:
                for pname, bits in c["connections"].items():
                    if c["port_directions"][pname] != "input":
                        continue
                    for b in bits:
                        if not isinstance(b, int):
                            continue
                        for cls, (d, _, _) in arrival(b).items():
                            nd = d + GATE_DELAY
                            if cls not in res or nd > res[cls][0]:
                                res[cls] = (nd, b, cn)
        elif net in inputs:
            res["I"] = (0.0, None, None)
        memo[net] = res
        return res

    endpoints = []                     # (name, net)
    for n, c in cells.items():
        if c["type"] in SEQ:
            for pname, bits in c["connections"].items():
                if c["port_directions"][pname] == "input" and pname != "clk":
                    for i, b in enumerate(bits):
                        if isinstance(b, int):
                            endpoints.append(("%s.%s[%d]" % (n, pname, i), b))
    for pn, p in mod["ports"].items():
        if p["direction"] == "output":
            for i, b in enumerate(p["bits"]):
                if isinstance(b, int):
                    endpoints.append(("port %s[%d]" % (pn, i), b))

    def trace(net, cls):
        path = []
        while net is not None:
            d, prev, cn = arrival(net)[cls]
            if cn is not None:
                path.append((cn, cells[cn]["type"], d))
            net = prev
        return list(reversed(path))

    worst = {"R": [], "I": []}
    for name, net in endpoints:
        for cls, (d, _, _) in arrival(net).items():
            worst[cls].append((d, name, net))
    for cls in worst:
        worst[cls].sort(reverse=True)

    hist = Counter()
    for d, _, _ in worst["R"]:
        hist[int(d)] += 1

    print("=== Netlist audit ===")
    print("  c1 modules       : %d" % counts["c1"])
    print("  c2 modules       : %d" % counts["c2"])
    print("  Actel modules    : %d" % (counts["c1"] + counts["c2"]))
    print("  register cells   : %d  (%d flip-flop bits)" % (counts["register"], reg_bits))
    print("  ROM instances    : %d" % counts["ROM"])
    print()
    half = args.period / 2.0
    ok = True
    for cls, title, limit in (("R", "register/ROM -> register/ROM/output", args.period),
                              ("I", "primary input -> register/ROM", half)):
        if not worst[cls]:
            continue
        print("=== %s  (limit %.0f ps) ===" % (title, limit))
        shown = set()
        k = 0
        for d, name, net in worst[cls]:
            sig = tuple(c for c, _, _ in trace(net, cls))
            if sig in shown:
                continue
            shown.add(sig)
            print("  %6.0f ps  slack %+6.0f ps  -> %s   (%d modules in series)"
                  % (d, limit - d, name, int(d // GATE_DELAY)))
            for cn, ty, dd in trace(net, cls):
                print("            %-3s %-60s %5.0f" % (ty, cn, dd))
            k += 1
            if k >= args.paths:
                break
        crit = worst[cls][0][0]
        if crit >= limit:
            ok = False
            print("  *** VIOLATION: %.0f ps >= %.0f ps" % (crit, limit))
        print()
    groups = {}
    for d, name, _ in worst["R"]:
        g = name.split(".")
        g = ".".join(g[:-1]) if name.startswith("port") is False else name.split("[")[0]
        if g not in groups or d > groups[g]:
            groups[g] = d
    print("=== Worst arrival time per destination register / port (register -> endpoint) ===")
    for g in sorted(groups, key=lambda k: (-groups[k], k)):
        print("  %4.0f ps (%d modules)  %s" % (groups[g], groups[g] // GATE_DELAY, g))
    print()
    print("=== Path delay histogram (register -> endpoint) ===")
    for d in sorted(hist, reverse=True)[:8]:
        print("  %4d ps (%d modules): %d endpoints" % (d, d // GATE_DELAY, hist[d]))
    print()
    print("TIMING %s: critical path %.0f ps < %.0f ps" %
          ("MET" if ok else "VIOLATED", worst["R"][0][0], args.period))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
