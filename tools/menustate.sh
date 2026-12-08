#!/bin/sh
# menustate.sh: cold-boot the build through the opening scene and save work/emu/menu.mss (debug menu open,
# cursor on WARP), the state tools/warp.sh starts from. Run it after EVERY build: a state keeps the main
# program in RAM, word dictionary included, so an old one prints wrong words over the new modules.
set -e
cd "$(dirname "$0")/.."
K="900-905:run;1100-1105:i"; f=1500
while [ $f -lt 9000 ]; do K="$K;$f-$((f+4)):i"; f=$((f+150)); done
TM2_FRAMES=9620 TM2_EVERY=9620 TM2_KEYS="$K;9400-9419:run;9420-9430:run+select" TM2_POKE="9390:2086:80" \
  TM2_SAVE="9610:$PWD/work/emu/menu.mss" \
  tools/run_emu.sh "$PWD/build/Dragon Slayer - The Legend of Heroes II (Japan).cue" "$PWD/work/emu/menustate"
