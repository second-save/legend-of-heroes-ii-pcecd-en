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

- `build.py --marker all` builds and boots through the opening (`work/emu/m2`). The dialogue window scrolls by
  itself past 4 lines, so English needs no page breaks, only 28-column wrapping (`en.wrap`).
- `build.py` (no arguments) inserts `text/en/*.tsv` (id, English) wherever `text/jp/where.tsv` uses the id.
- Main program text is under control (cold-boot marker build, `work/emu/m4`): the six string lists
  (`tools/mainstrings.py` -> `text/jp/main.tsv`, 248 strings: items, names...) and the 155 strings inside the
  code (`tools/inline.py` -> `text/jp/inline.tsv`: command menu, SAVE/LOAD, prompts). `build.py` inserts ids
  `sA000..` and `i6A630C..` from `text/en/*.tsv`; a string that grows moves to filler in its bank.
  Seen: command menu box = 8 letters, item list = 16 letters; code `06` switches to a larger font (drop it).

- **Translation started** (2026-12-08): `glossary.md` (names marked "?" are unchecked spellings) and
  `text/en/slot03.tsv` (first 45 messages of slot 03: place banners and block 14 up to index 024). The mixed
  build boots (`work/emu/e1`). Measured: those 48 places grew slot 03's text from 24,694 to 25,150 bytes
  (room 30,362), so a fully English town will be near or over its room: re-measure after block 14 is done,
  and if it does not fit add dictionary codes (bytes 80-FF are free in English) before translating further.
  The place banner (top right panel) holds 14 letters: "Kingdom of Farlayne" is too long there.

## Next, in order
0. Keep translating slot 03 (`work/slot03.tsv` = its messages in order; 539 distinct, blocks 14-1B are the
   bulk), build, cold boot, read the opening dialogue in English.
1. Walk a town, a shop and a battle on the all-marker build: find boxes that are not the 28-column dialogue
   window (status panel names, shop lists, battle lines) and measure their widths. The chapter title (block 01
   of town modules) is one line across the top of the screen.
2. The plain Shift-JIS narration (slot 3B etc.) is not extracted. Name the `E3-E6 xx` pairs seen inside
   dialogue. Strings in modules outside the text tables (shop, battle code) not searched.
3. Text that outgrows its area now spills into the module's other FF runs below 64K (`modules.rebuild`; a
   loaded module is read-only at runtime, checked on slot 03). Not yet seen running: no module that spilled
   has been visited in the emulator. With 97-letter markers on every message 71 of 92 modules fit; real
   English is far shorter, so measure again once a town is translated.
4. Phase 2 debug tool: `$67B3` (bank `$69`) loads the program in A (`$26F3` = current program); position and
   story flags not found yet.
5. Graphics-text survey (title already shows "New Game / Continue" in English).
6. Translation (glossary first), insertion (`build.py` reading `text/en/`), QA, release.

## Open questions for the user
Credits in Japanese or English; which text drawn as graphics stays Japanese (ask when the survey is done).
