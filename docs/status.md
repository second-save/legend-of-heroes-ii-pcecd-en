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
  `text/en/slot03.tsv` (slot 03's place banners and all of block 14, ids m00008-m00099). The mixed build
  boots and the opening scene reads in English (`work/emu/e1`). Measured: block 14 in English is 32% bigger
  compressed than the Japanese (slot 03 text 24,694 -> 25,816 bytes with one block done; room 30,362).
  Fixed with a **word dictionary** (up to 500 words picked from the English text at each build, expanded by
  the engine; docs/re) plus shortest-path LZ parsing (`lz.encode_best`, about 1%): the same block is now 5%
  bigger than the Japanese (slot 03: 24,884 bytes). The dictionary was trained on the text it compresses, so
  expect less once the script is large: watch the "slot NN text" lines of `build.py`.
  The place banner (top right panel) holds 14 letters: "Kingdom of Farlayne" is too long there.
  The hero's name label is still Japanese: it comes from main list D (`text/jp/main.tsv`, not translated).

- **Slot 03 (Farlayne: Elasta, Ludia, Curs, Belga, Neria, Ludia Castle) is fully translated**: 539 messages
  in `text/en/slot03.tsv`, 25,174 bytes of 30,362 with the dictionary full (404 words). Not yet read in the
  emulator beyond the opening scene; battle and shop lines are wrapped at 28 letters without having
  measured those windows.

- **Slot 04 (Wonleek) is fully translated**: 480 messages in `text/en/slot04.tsv`, 24,193 bytes of 29,788.
  Not read in the emulator. The spell-guide lines m00754-m00763 are joined at runtime (sentence + town
  name + ending): check the wrapping there.

- **Slot 05 (Ranula) is fully translated**: 585 messages in `text/en/slot05.tsv`, 31,230 bytes of 34,650.
  Not read in the emulator. Total so far: 1,604 of 8,697 messages (slots 03, 04, 05). The dictionary is
  full (2,816 bytes) and each module grows about 5-8% over the Japanese: watch "room" on later towns.

- **Slot 06 (Soldis) is fully translated**: 195 messages in `text/en/slot06.tsv`, 9,531 bytes of 14,523.
  Not read in the emulator. Total so far: 1,799 of 8,697 messages (slots 03-06).

- **Slot 07 (Moreston, end of chapter 1) is fully translated**: 326 messages in `text/en/slot07.tsv`.
  Not read in the emulator. Total so far: 2,125 of 8,697 messages (slots 03-07).

- **Slot 08 (Boad Shipping, Dragon's Egg, Royal Tomb) is fully translated**: 190 messages in
  `text/en/slot08.tsv`. Not read in the emulator. Total so far: 2,315 of 8,697 messages (slots 03-08).
  m02321 + m02322 are joined at runtime, probably around a damage number: check in battle.

- **Slot 09 (underground: Ishta, Aful, Izu) is fully translated**: 346 messages in `text/en/slot09.tsv`.
  Not read in the emulator. Total so far: 2,661 of 8,697 messages (slots 03-09).

- **Slot 0A (underground: Cubera, Pros camp, Morgan's house) is fully translated**: 261 messages in
  `text/en/slot0A.tsv`. Not read in the emulator. Total so far: 2,922 of 8,697 messages (slots 03-0A).

- **Slot 0B (underground: Wil, Bern camp) is fully translated**: 122 messages in `text/en/slot0B.tsv`.
  Not read in the emulator. Total so far: 3,044 of 8,697 messages (slots 03-0B).
  m03003 + spell name + m03004 are joined at runtime: check in battle.

- **Slots 0C (Yuisis) and 0D (Grostos Castle) are fully translated**: 48 + 178 messages. Not read in the
  emulator. Total so far: 3,270 of 8,697 messages (slots 03-0D). In 0C the Guard's exit line is joined at
  runtime (m03073 + region name + m03078): check the wrapping.

- **Slot 0E (Grostos Castle main wing) is fully translated**: 149 messages. Not read in the emulator.
  Total so far: 3,419 of 8,697 messages (slots 03-0E).

- **All module dialogue is translated: 3,767 messages** (2026-12-08). Slots 10-13 (battle-test menus, final
  boss battles; in `slot10.tsv`), 15 (final chapter, epilogue Elasta), 02 (chapter titles) and 1C/1D
  (battle-test monster names; in `slot1C.tsv`). Nothing after the opening scene has been read in the emulator.
- **The other 4,930 "messages" are not this game.** Slots whose header starts `4c15604c1660` (16-7E, the
  "shared dungeon set") hold leftover data from another Hudson game set in old Japan (province and town
  names, a different kanji table, so they decode as garbage). `work/slotkind.txt` lists each slot's kind.
  They are left untouched. Not proven by a trace that the game never loads them: check `$26F3` (current
  program) stays within 02-15/1C/1D during a playthrough.
- The debug grids in slot 10 (m03429, m03437, m03438) have rows wider than 28 letters: if the build wraps
  them the grid breaks. Debug-only screens.

- **Main program text is in English** (2026-12-08): `text/en/main.tsv` (items, spells, places, names,
  options) and `text/en/inline.tsv` (menus, status, save screen, battle lines). `inline.insert` reuses the
  slots of strings it moved (bank `$6F` has under 200 free bytes: keep its strings short).
- **Seen on screen, cold boot of the English build** (`work/emu/q*`, `d*`): opening scene, command menu,
  item list, status, system options, the debug menu and its warp list, one battle (command box, attack,
  critical, damage, victory, EP and Gold lines). Measured: command menu 6 letters, place banner 15, status
  labels 8, item list 16.
- Printer fixes found there (`tools/asm/halfwidth.s`): numbers (font mode 2) no longer draw stale cells; a
  name that ends on half a cell is redrawn with the next letter, so "Atlas attacks!" and "Slime A!" have no gap.
- **Debug tool = the game's own menu**: docs/re "Debug menu". `work/emu/battle_keys.txt` + the mash in
  `work/emu/d14` reach a battle from a cold boot (about 14,700 frames).

- **Chapter demos are in English** (2026-12-08): `tools/demos.py` + `text/en/demo.tsv` (117 strings in slots
  2F 32 35 38 3B; docs/re "Chapter demos"). Seen on screen: all of 2F and the first 11 pages of 3B, through
  the `OPENING=` test build. 32, 35, 38 and the rest of 3B are only checked by the encoder (36 letters, 4 lines).
  Not seen through the real story path (chapter card, then demo).

- **Ending and staff roll are in English** (2026-12-08): `text/en/ending.txt`, seen on screen from the first
  page to the Falcom / Hudson logos through `OPENING=29` (`work/emu/v9`). Default taken without the user:
  see docs/decisions.md (romanised names, 15 unconfirmed readings).

- **More screens seen** (2026-12-08, `work/emu/x2`-`x11`): the debug MAGIC list ("Flam Book"...), learning a
  spell, a spell cast in battle ("Atlas: Slime A targeted, / cast Flam. / 26 damage to Slime A!": correct but
  stiff; the game fixes the order name, target phrase, line break, verb, and the target phrase can be empty),
  the command menu (button II in the field), Other > Save and the save list ("1 L01 Elasta").
  Found and fixed there: `en.wrap` dropped the space that opens a joined piece (" Book", " targeted,",
  " cast"); the spell-learned line broke before the spell name.
  `work/emu/magic_battle_keys2.txt` = cold boot, learn Flam by the debug menu, walk to a battle (starts near
  frame 16590, command box at 17060); `work/emu/x7/battle.mss` = that battle's start.

- Slot 14 (System Card version and backup RAM warnings) is in English, full-width, same 2 x 15 layout
  (`demos.insert_system`). Not seen on screen: it needs a wrong card or a full backup RAM.
- Graphics-text survey so far: title screen and logos are already Latin; the opening after New Game is
  pictures with voiced narration and no text on screen (`work/emu/v2`), so it stays untranslated unless
  subtitles are added (not planned). Not looked at: game over, chapter-end cards.

- **Long messages** (2026-12-08): the game's print buffer is 256 bytes (`$30E5`-`$31E4`) and 116 English
  messages are longer once the dictionary words are expanded (up to 423). The game answered with its own
  "too long!" warning in Japanese in the middle of the box (seen at the Elasta gate, m00097). Fixed in
  `tools/asm/halfwidth.s` ("long messages"): a dialogue message is copied and printed in parts, split at a
  line break; text from any other caller is cut at the buffer's end. Seen working on m00097 from a cold boot
  (`work/emu/y3`). Not seen: a long message printed by another caller (it would show cut short).
- The build used to recompress nine slots that are not this game's modules (30 31 33 49 58 59 5D 60 64)
  because a few message ids matched there. `modules.GAME_SLOTS` now limits it and `build.py` fails if any
  slot outside the main program, the modules, the demos and slot 14 changes.
- `tools/warp.sh N OUTDIR` warps to entry N of the debug list and walks around (states carry old code: make
  a new menu state after an engine change, `work/emu/y3/ctl.mss` = Atlas in control, cold boot, frame 9150).

- Seen after the fix (`work/emu/y4`-`y6`, `w2b`): using an item in the field ("Atlas: / used Torch."), the
  Elasta weaponsmith (he sells nothing in the prologue, by the story), a townsman in Ludia after a warp.
  The warp entry 0 ("Debug Village") gives a black screen: do not use it.
- Leftover check (2026-12-08): every module message of the game's slots has English (3,767). Without English
  in the main program: blanks, code-only strings, the debug menu and debug errors (already Latin), and list F
  (`sF000`-`sF006`), which does not decode as text and is probably not text.
- Shop screens are still unseen: no working shop was found in the prologue towns walked so far (Elasta,
  Ludia by `WALK=... tools/warp.sh 2`).
- All 135 English messages over 250 bytes carry dialogue codes (speaker label, page wait), so they should
  all go through the caller that now prints in parts. Only one (m00097) was seen on screen.

- **PC-98 script import, IN PROGRESS, NOT APPLIED** (2026-12-08): Alammo (delacannon) agreed to the reuse of
  his PC-98 script; the export is in `ref/pc98-script/` (ignored by git). `tools/pc98.py` aligns it with the
  PC Engine messages by speaker turn (83-90% of the text matches) and `pc98.py apply` rewrites
  `text/en/slot*.tsv`. `text/en` is still the old translation: every trial run was reverted.
  Left to do before applying:
  1. `fragment()` marks far too many messages as glued at runtime (1,800): `{=8148}` (the question mark) is
     stripped as a code, and lists and banners count. Use the old English as the signal instead: an empty
     line protects itself and the next two ids; a line that starts with a space or a lower-case letter
     protects itself.
  2. Run `apply`, then the review script idea: list turns whose new English is 1.8x longer or shorter than
     the old (the first run flagged 137; real faults found were all in PROG/MON/NAMES rows, now skipped,
     a doubled row in a run scored under 0.9, now refused, and " / " line marks, now removed).
  3. Names: take his spellings in the lines that stay mine and in `glossary.md` (Rauel, Rando, Farleyn,
     Iselharsa, Cruz, Berga, Kubera, Ranura, Board...; spells Hur, Saktas, Hydna, Sailes...), and his item
     names in `text/en/main.tsv` except the ones only shortened for PC-98 (Gilm. Rainbow, Sleep Mush, place
     squeezes like RoyalTmb). "Silence" the spell is renamed by hand (m01567, m02123).
  4. Colours on names are lost in imported turns (cosmetic). Rebuild (all modules fitted in the trial:
     slot 05 was the tightest, 32.9 of 34.6 KB), run the tests, cold-boot check, new CHD.
  5. AGENTS.md still says "brand-new translation, PC-98 patch never copied": update it and
     `docs/decisions.md`, and credit Alammo in the README.

## Next, in order
0. Check on screen: a shop, an item use in battle, a level-up, the load screen, a chapter-end card (i73676F
   writes the chapter digit at a fixed offset), the runtime-joined lines listed above, later towns by WARP.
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
