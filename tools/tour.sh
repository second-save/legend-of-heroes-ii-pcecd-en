#!/bin/sh
# tour.sh [FIRST LAST]: the visual-QA tour. Warps to every entry of the debug warp list (1-47: the list
# stops at Throne Room, a higher number lands there again; list C's other 35 names are not warp targets) with
# tools/warp.sh's default walk and keeps the contact sheets as work/qa/tour/wNN_sheet*.png (frames in
# work/qa/raw/NN). Needs work/emu/menu.mss of the current build (tools/menustate.sh). About 16 s per entry.
cd "$(dirname "$0")/.."
mkdir -p work/qa/tour
n=${1:-1}
while [ "$n" -le "${2:-47}" ]; do
  nn=$(printf %02d "$n")
  # SHEETS_ONLY=1: rebuild the sheets from the frames already in work/qa/raw
  [ "${SHEETS_ONLY:-}" ] || tools/warp.sh "$n" "$PWD/work/qa/raw/$nn" >/dev/null 2>&1 || echo "warp $n failed"
  # full-size sheets, low change threshold: warp.sh's own (half size, 2%) are unreadable and drop dialogue pages
  rm -f work/qa/tour/w${nn}_sheet*.png
  python3 ~/.claude/skills/translate-retro-game/scripts/sheet.py "work/qa/raw/$nn" --from 10100 --div 1 \
    --changed 0.0008 --out "work/qa/tour/w${nn}_sheet.png" >/dev/null
  n=$((n+1))
done
ls work/qa/tour | wc -l
