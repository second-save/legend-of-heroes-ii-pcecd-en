# Status

Updated 2026-12-08.

## Done
- Step 0: own git repo, disc in `rom/` pinned by `rom.sha1`, harness copied from gulliver-pcecd, guard hook live,
  original disc boots headless to the first dialogue.
- No existing PC Engine CD translation found (searched 2026-12-07). delacannon did not answer about reusing the
  PC-98 script, so this is a new translation. User rulings in `docs/decisions.md`.
- Recon (`docs/re/README.md`): disc layout, text engine, LZSS (`tools/lz.py`, decode + encode), module text
  tables (`tools/modules.py`, 92 slots), text codec (`tools/textcodec.py`, stored-message format).
- `tools/extract.py` -> `text/jp/` (ignored by git: it is the game's script): **8,697 distinct messages**,
  ~587k characters with tags, in 146,832 places; 138 non-text blocks skipped. Dungeon-type modules share one
  set that includes item/monster name lists (blocks 01-0B) joined by `{1F:hh}`.
- **Engine spike works** (2026-12-08): `tools/asm/halfwidth.s` + `tools/patch_engine.py` put a 6x12 half-width
  font with lower case into the printer (two letters per 12 px cell, 28 columns in the dialogue window);
  `tools/build.py --marker 03` rebuilds slot 03's text and boots to the first dialogue (`work/emu/m1`).
  With 28 columns the marker text of slot 03 compresses to 10.8 KB of 30.4 KB room, so the stock LZSS is
  probably enough: measure on real English before building anything denser.

## Next, in order
1. Marker build for every module (`--marker` all slots), boot, walk a town and a battle: find boxes that are
   not the 28-column dialogue window (names in the status panel, shop lists, battle lines) and measure widths.
2. Main program strings (slot 01: menus, items, spells, names) and the plain Shift-JIS narration (slot 3B etc.):
   not extracted yet. Name the `E3-E6 xx` pairs seen inside dialogue.
3. Phase 2 debug tool (warp by program number looks feasible: `$3A6B` takes the program in A).
4. Graphics-text survey (title already shows "New Game / Continue" in English).
5. Translation (glossary first), insertion (`build.py` reading `text/en/`), QA, release.

## Open questions for the user
Credits in Japanese or English; which text drawn as graphics stays Japanese (ask when the survey is done).
