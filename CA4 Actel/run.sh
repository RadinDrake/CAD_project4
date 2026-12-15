#!/usr/bin/env bash
# Full flow of the project:  prepare -> simulate -> compare -> rebuild wav
#   ./run.sh song.mp3 [fuzz|classic|harsh] [duration_seconds]
set -euo pipefail

SONG=${1:?usage: ./run.sh song.mp3 [preset] [duration]}
PRESET=${2:-fuzz}
DUR=${3:-1}

HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(dirname "$HERE")
WORK=$HERE/work
mkdir -p "$WORK"
SONG=$(realpath "$SONG")
cd "$WORK"

python3 "$ROOT/vocal_fx.py" prepare "$SONG" --preset "$PRESET" --duration "$DUR"

# The course library calls $system("c2.exe ") in every c2 instance; simulate a
# copy without that line so that no external program is started.
grep -v '\$system' "$ROOT/modules.v" > modules_nosys.v

iverilog -g2005 -o sim modules_nosys.v \
    "$HERE"/cells.v "$HERE"/fa.v "$HERE"/adder.v "$HERE"/mac_tree.v \
    "$HERE"/clamp.v "$HERE"/controller.v "$HERE"/datapath.v "$HERE"/Top.v \
    "$HERE"/Rom.v "$HERE"/TB.v
vvp sim | tail -n 2

python3 "$ROOT/vocal_fx.py" compare output.mem
python3 "$ROOT/vocal_fx.py" rebuild output.mem hw_output.wav
