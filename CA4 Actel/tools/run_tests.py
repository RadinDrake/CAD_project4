#!/usr/bin/env python3
"""
Regression for the Actel based filter (Icarus Verilog, back-annotated 40 ps
c1/c2 delays, 4 GHz clock).  For every preset of vocal_fx.py a set of stimuli
is simulated and compared bit-exactly with the python golden model.

    python3 tools/run_tests.py                 # synthetic stimuli
    python3 tools/run_tests.py --song a.mp3    # additionally use a real song

NOTE: the course library modules.v calls  $system("c2.exe ")  in every c2
instance.  The regression compiles a copy of the library WITHOUT that line so
that no external program is ever started by the simulation.
"""
import argparse
import concurrent.futures as cf
import os
import random
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RTL = os.path.dirname(HERE)
ROOT = os.path.dirname(RTL)
sys.path.insert(0, ROOT)
import vocal_fx as fx  # noqa: E402

SRC = ["cells.v", "fa.v", "adder.v", "mac_tree.v", "clamp.v", "controller.v",
       "datapath.v", "Top.v", "Rom.v", "TB.v"]
BUILD = os.path.join(RTL, "build")


def compile_sim(period=250):
    os.makedirs(BUILD, exist_ok=True)
    lib = open(os.path.join(ROOT, "modules.v")).read()
    lib = "\n".join(l for l in lib.splitlines() if "$system" not in l)
    with open(os.path.join(BUILD, "modules_nosys.v"), "w") as f:
        f.write(lib + "\n")
    tb = open(os.path.join(RTL, "TB.v")).read()
    half = period // 2
    tb = re.sub(r"forever #\d+ clk", "forever #%d clk" % half, tb)
    with open(os.path.join(BUILD, "TB_p%d.v" % period), "w") as f:
        f.write(tb)
    files = [os.path.join(BUILD, "modules_nosys.v")] + \
            [os.path.join(RTL, s) for s in SRC if s != "TB.v"] + \
            [os.path.join(BUILD, "TB_p%d.v" % period)]
    exe = os.path.join(BUILD, "sim_p%d" % period)
    r = subprocess.run(["iverilog", "-g2005", "-o", exe] + files, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("iverilog failed:\n" + r.stdout + r.stderr)
    return exe


def write_case(d, preset, xs):
    os.makedirs(d, exist_ok=True)
    fx.write_mem(os.path.join(d, "input.mem"), xs)
    fx.write_mem(os.path.join(d, "sat_lut.mem"), fx.sat_table(preset))
    fx.write_mem(os.path.join(d, "coef.mem"), fx.coefficients(preset) + [0])
    fx.write_mem(os.path.join(d, "expected.mem"), fx.golden(xs, preset))


def run_case(args):
    exe, d, name = args
    r = subprocess.run(["vvp", exe], cwd=d, capture_output=True, text=True)
    exp = fx.read_mem(os.path.join(d, "expected.mem"))
    out = os.path.join(d, "output.mem")
    got = fx.read_mem(out) if os.path.exists(out) else []
    bad = [(i, e, g) for i, (e, g) in enumerate(zip(exp, got)) if e != g]
    ok = len(got) == len(exp) and not bad
    msg = "PASS" if ok else "FAIL (n=%d/%d, %d mismatches, first %s)" % (len(got), len(exp), len(bad), bad[:3])
    return name, ok, msg


def stimuli(n, song):
    rnd = random.Random(2026)
    cases = {
        "random": [rnd.randint(-128, 127) for _ in range(n)],
        "extreme_alt": [(-128 if i % 2 else 127) for i in range(n)],
        "square16": [(127 if (i // 8) % 2 else -128) for i in range(n)],
        "const_max": [127] * n,
        "const_min": [-128] * n,
        "impulse": [0] * 10 + [127] + [0] * 40 + [-128] + [0] * (n - 51),
        "sine_fs": [int(round(127 * __import__("math").sin(2 * 3.14159265 * 1000 * i / 8000)))
                    for i in range(n)],
    }
    if song:
        cases["song"] = [int(v) for v in fx.quantize(fx.load_song(song, 1.0))]
    return cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2500)
    ap.add_argument("--song")
    ap.add_argument("--period", type=int, default=250)
    ap.add_argument("--expect-fail", action="store_true",
                    help="timing sensitivity check: exit 0 only if something fails")
    args = ap.parse_args()

    exe = compile_sim(args.period)
    jobs = []
    for preset in sorted(fx.PRESETS):
        for name, xs in stimuli(args.n, args.song).items():
            d = os.path.join(BUILD, "case_p%d_%s_%s" % (args.period, preset, name))
            if os.path.isdir(d):
                shutil.rmtree(d)
            write_case(d, preset, xs)
            jobs.append((exe, d, "%s/%s" % (preset, name)))
    fails = 0
    with cf.ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
        for name, ok, msg in ex.map(run_case, jobs):
            print("%-22s %s" % (name, msg))
            fails += (not ok)
    print("\n%d/%d cases passed (clock period %d ps)" % (len(jobs) - fails, len(jobs), args.period))
    if args.expect_fail:
        sys.exit(0 if fails else 1)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
