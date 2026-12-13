import argparse
import math
import shutil
import subprocess
import sys
import wave

import numpy as np

FS = 8000
CF = 6
PEAK = 0.9
PRESETS = {
    "classic": (1000.0, 2.0, 3.0, 0.0),
    "harsh": (1000.0, 3.0, 8.0, 0.0),
    "fuzz": (1000.0, 4.0, 16.0, 0.3),
}


def clamp(v, lo=-128, hi=127):
    return max(lo, min(hi, v))


def coefficients(preset):
    f0, q, _, _ = PRESETS[preset]
    w0 = 2 * math.pi * f0 / FS
    al = math.sin(w0) / (2 * q)
    a0 = 1 + al
    b0 = al / a0
    a1 = -2 * math.cos(w0) / a0
    a2 = (1 - al) / a0
    return [int(round(v * (1 << CF))) for v in (b0, a1, a2)]


def sat_table(preset):
    _, _, drive, bias = PRESETS[preset]
    x = np.arange(-128, 128, dtype=np.float64)
    if bias == 0:
        y = 127.0 * np.tanh(drive * x / 128.0)
    else:
        tb = math.tanh(bias)
        y = 127.0 * (np.tanh(drive * x / 128.0 + bias) - tb) / (1.0 + tb)
    return [clamp(int(round(float(v)))) for v in y]


def golden(xs, preset):
    b0, a1, a2 = coefficients(preset)
    lut = sat_table(preset)
    s1 = s2 = y1 = y2 = 0
    out = []
    for x in xs:
        s = lut[int(x) + 128]
        d = s - s2
        acc = b0 * d - a1 * y1 - a2 * y2
        y = clamp((acc + (1 << (CF - 1))) >> CF)
        s2, s1 = s1, s
        y2, y1 = y1, y
        out.append(y)
    return out


def write_mem(path, vals):
    with open(path, "w", newline="\n") as f:
        f.write("\n".join("%02x" % (int(v) & 0xFF) for v in vals))
        f.write("\n")


def read_mem(path):
    vals = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                v = int(line, 16) & 0xFF
                vals.append(v - 256 if v >= 128 else v)
            except ValueError:
                vals.append(None)
    return vals


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        sys.exit("ffmpeg not found: run  python -m pip install imageio-ffmpeg")


def load_song(path, duration):
    cmd = [find_ffmpeg(), "-v", "error", "-nostdin", "-i", path]
    if duration:
        cmd += ["-t", str(duration)]
    cmd += ["-vn", "-ac", "1", "-ar", str(FS), "-f", "s16le", "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0:
        sys.exit("ffmpeg failed: " + p.stderr.decode(errors="replace"))
    a = np.frombuffer(p.stdout, dtype="<i2").astype(np.float64) / 32768.0
    if len(a) == 0:
        sys.exit("no audio decoded from " + path)
    return a


def quantize(a):
    peak = np.max(np.abs(a))
    gain = PEAK / peak if peak > 0 else 1.0
    return np.clip(np.round(a * gain * 127), -128, 127).astype(np.int64)


def save_wav(path, y):
    pcm = (np.clip(y, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FS)
        w.writeframes(pcm.tobytes())


def cmd_prepare(args):
    xs = [int(v) for v in quantize(load_song(args.song, args.duration))]
    write_mem("input.mem", xs)
    write_mem("sat_lut.mem", sat_table(args.preset))
    write_mem("coef.mem", coefficients(args.preset) + [0])
    write_mem("expected.mem", golden(xs, args.preset))
    save_wav("input_8k.wav", np.array(xs) / 128.0)
    print("prepared %d samples (%.2f s), preset %s" % (len(xs), len(xs) / FS, args.preset))


def cmd_compare(args):
    exp = read_mem("expected.mem")
    got = read_mem(args.mem)
    ok = True
    if len(got) != len(exp):
        print("FAIL: sample count differs: expected %d samples, got %d" % (len(exp), len(got)))
        ok = False
    bad = [(i, e, g) for i, (e, g) in enumerate(zip(exp, got)) if e != g]
    if bad:
        print("FAIL: %d mismatches; first 10 (index, expected, got):" % len(bad))
        for i, e, g in bad[:10]:
            print("   (%d, %d, %s)" % (i, e, "xx" if g is None else g))
        ok = False
    if not ok:
        sys.exit(1)
    print("PASS: all %d samples bit-exact" % len(exp))


def cmd_rebuild(args):
    ys = [0 if v is None else v for v in read_mem(args.mem)]
    save_wav(args.out, np.array(ys, dtype=np.float64) / 128.0)
    print("wrote %s (%.2f s)" % (args.out, len(ys) / FS))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("song")
    p.add_argument("--preset", choices=sorted(PRESETS), default="classic")
    p.add_argument("--duration", type=float, default=None)
    p.set_defaults(fn=cmd_prepare)
    p = sub.add_parser("compare")
    p.add_argument("mem")
    p.set_defaults(fn=cmd_compare)
    p = sub.add_parser("rebuild")
    p.add_argument("mem")
    p.add_argument("out", nargs="?", default="hw_output.wav")
    p.set_defaults(fn=cmd_rebuild)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
