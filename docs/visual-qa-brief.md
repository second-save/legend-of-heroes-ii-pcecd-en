# Visual-QA reviewer brief - Dragon Slayer: The Legend of Heroes II (PC Engine CD)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>.png` and read that.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- a name that differs from `glossary.md`.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- This tour warps to each entry of the game's own debug list (`tools/tour.sh`), then walks in eight directions
  pressing button I. So: the first tiles can show the debug menu or its warp list; the party is the prologue's
  (Atlas alone) and the top-left banner reads "Prologue: Days of Peace" everywhere; a warp can land in a wall,
  on an empty map or on a black screen; many sheets show no dialogue at all. All of that is `ok`.
- The font is 6x12 half-width by design: narrow letters, two per cell.
- The right-hand panel (place name on top, party status under it) is the game's layout; a place name is an
  `issue` only if it is cut off or spills out of its panel.
- There are no sheets of the original disc for this tour: judge the English on its own.
- The sheets are full size (`--div 1`), 16 frames each, and keep the dialogue pages: read the text on them.
- The dialogue box holds four lines and the original fills all four too (`work/emu/jp_open/t_2.png`), so the
  continue arrow sitting on the bottom border of a full box is the game's own layout: `ok`.
- The place panel holds 12 letters, so some places show a short name there (Grostos, Baznoon, Silica, Kubera,
  Liesel, Converter, Technica, Trial Cave, Board Co., Morgan House, Izu Tower...) while dialogue and the warp
  list keep the long one: `ok`. A panel name is an `issue` only if it touches or breaks the panel's border.
- Ports are "Port X" everywhere (Port Yord, Port Rishell, Port Nasool).
- A cell holds two letters and one colour. Where a coloured name ends on half a cell, the letter that follows
  it (a "!" or an apostrophe) takes the name's colour: `ok`. A name with a letter in the wrong colour is an `issue`.
- The build avoids a one-word last line where the line above can give up a word; one that remains because
  nothing fits, or because the text has a fixed line break, is `ok` with a note.
- A cursor box (warp list, battle commands, spells, game over, menus) is fixed-width and its text sits flush on
  the left edge: the original disc does the same (round 5 compare), so it is `ok`.
- Known, deferred (round 5): the place-name pop-up on entering a place (fixed box) shows the English flush left,
  while the original centres it with space padding. Mark it `ok` with "known pop-up alignment" until it is fixed;
  anything else wrong in a pop-up (clipped, wrong name) is still an `issue`.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
