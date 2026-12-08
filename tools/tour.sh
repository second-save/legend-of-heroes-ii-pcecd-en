#!/bin/sh
# tour.sh [FIRST LAST]: the visual-QA tour. Warps to every entry of the debug warp list (1-82) with
# tools/warp.sh's default walk and keeps the contact sheets as work/qa/tour/wNN_sheet*.png (frames in
# work/qa/raw/NN). Needs work/emu/menu.mss of the current build (tools/menustate.sh). About 16 s per entry.
cd "$(dirname "$0")/.."
mkdir -p work/qa/tour
n=${1:-1}
while [ "$n" -le "${2:-82}" ]; do
  nn=$(printf %02d "$n")
  tools/warp.sh "$n" "$PWD/work/qa/raw/$nn" >/dev/null 2>&1 || echo "warp $n failed"
  for s in work/qa/raw/$nn/t*.png; do
    [ -f "$s" ] && cp "$s" "work/qa/tour/w${nn}_sheet$(basename "$s" .png | cut -c2-).png"
  done
  n=$((n+1))
done
ls work/qa/tour | wc -l
