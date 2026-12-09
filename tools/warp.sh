#!/bin/sh
# warp.sh N OUTDIR [STATE]: from a state with the game's debug menu open on WARP (docs/re "Debug menu";
# default work/emu/menu.mss, frame 9350; remake it after an engine change: docs/status.md), pick entry N of the warp list (0 = Debug Village, 1 = Elasta...,
# the order of list C in text/en/main.tsv plus one), then walk around pressing I so nearby people talk.
# Screenshots every 30 frames in OUTDIR (absolute), contact sheets t*.png.
set -e
cd "$(dirname "$0")/.."
N=$1; O=$2; ST=${3:-$PWD/work/emu/menu.mss}; s=9350
K="$((s+20))-$((s+24)):i"; f=$((s+100)); i=0
while [ $i -lt "$N" ]; do K="$K;$f-$((f+5)):down"; f=$((f+14)); i=$((i+1)); done
K="$K;$((f+20))-$((f+25)):i"; w=$((f+700))
if [ -n "$WALK" ]; then  # WALK="down:120 left:80 i i ii": hold a direction n frames, or press a button and wait
  for t in $(echo $WALK); do
    case $t in
      wait:*) w=$((w+${t#*:}));;   # wait:300 = press nothing for 300 frames (slow text)
      *:*) K="$K;$w-$((w+${t#*:})):${t%%:*}"; w=$((w+${t#*:}+10));;
      *) K="$K;$w-$((w+4)):$t"; w=$((w+110));;
    esac
  done
else
  for d in up left down right up right down left; do
    K="$K;$w-$((w+70)):$d;$((w+80))-$((w+84)):i;$((w+170))-$((w+174)):i;$((w+260))-$((w+264)):i"; w=$((w+330))
  done
fi
rm -rf "$O"
TM2_FRAMES=$w TM2_EVERY=${EVERY:-30} TM2_LOAD="$s:$ST" TM2_KEYS="$K" \
  tools/run_emu.sh "$PWD/build/Dragon Slayer - The Legend of Heroes II (Japan).cue" "$O" >/dev/null
python3 ~/.claude/skills/translate-retro-game/scripts/sheet.py "$O" --from $((f+300)) --changed 0.02 --out "$O/t.png" | tail -3 | cut -c1-200
