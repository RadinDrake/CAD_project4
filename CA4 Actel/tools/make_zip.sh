#!/usr/bin/env bash
# Build the hand-in archive:  tools/make_zip.sh <SID1> <SID2>
set -euo pipefail
SID1=${1:?usage: make_zip.sh SID1 SID2}
SID2=${2:?usage: make_zip.sh SID1 SID2}
HERE=$(cd "$(dirname "$0")/.." && pwd)
ROOT=$(dirname "$HERE")
OUT=$ROOT/CAD_CA4_${SID1}_${SID2}.zip
TMP=$(mktemp -d)
mkdir -p "$TMP/code" "$TMP/mem" "$TMP/report"
cp "$HERE"/*.v "$TMP/code/"
cp "$ROOT/modules.v" "$ROOT/vocal_fx.py" "$TMP/code/"
cp -r "$HERE/tools" "$TMP/code/tools"
cp "$HERE"/run.sh "$TMP/code/"
cp "$HERE"/sample_run/*.mem "$TMP/mem/"
cp -r "$HERE/docs"/* "$TMP/report/"
rm -f "$OUT"
(cd "$TMP" && zip -qr "$OUT" .)
echo "wrote $OUT"
