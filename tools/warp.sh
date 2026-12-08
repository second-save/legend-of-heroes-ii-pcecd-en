#!/bin/sh
# warp.sh N OUTDIR [STATE]: from a state with the game's debug menu open on WARP (docs/re "Debug menu";
# default work/emu/x2/menu.mss, frame 9350), pick entry N of the warp list (0 = Debug Village, 1 = Elasta...,
# the order of list C in text/en/main.tsv plus one), then walk around pressing I so nearby people talk.
# Screenshots every 30 frames in OUTDIR (absolute), contact sheets t*.png.
set -e
cd "$(dirname "$0")/.."
N=$1; O=$2; ST=${3:-$PWD/work/emu/x2/menu.mss}; s=9350
K="$((s+20))-$((s+24)):i"; f=$((s+100)); i=0
while [ $i -lt "$N" ]; do K="$K;$f-$((f+5)):down"; f=$((f+14)); i=$((i+1)); done
K="$K;$((f+20))-$((f+25)):i"; w=$((f+700))
for d in up left down right up right down left; do
  K="$K;$w-$((w+70)):$d;$((w+80))-$((w+84)):i;$((w+170))-$((w+174)):i;$((w+260))-$((w+264)):i"; w=$((w+330))
done
rm -rf "$O"
TM2_FRAMES=$w TM2_EVERY=30 TM2_LOAD="$s:$ST" TM2_KEYS="$K" \
  tools/run_emu.sh "$PWD/build/Dragon Slayer - The Legend of Heroes II (Japan).cue" "$O" >/dev/null
python3 ~/.claude/skills/translate-retro-game/scripts/sheet.py "$O" --from $((f+300)) --changed 0.02 --out "$O/t.png" | tail -3 | cut -c1-200
