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
- Graphics-text survey so far: title screen and logos are already Latin. Not looked at: game over,
  chapter-end cards.
- **Voiced opening subtitled** (2026-12-10, after a user report): 35 English lines (`text/en/opening.txt`, our
  own translation of a whisper transcript; the PC-98 opening text is different) shown as sprites in slot 20,
  timed to CD track 21 (docs/re "Opening subtitles"). Checked in Mesen through the whole opening
  (`work/emu/opf`), in the attract loop and RUN out of it to a clean title screen (`work/emu/opa`). Not checked:
  real hardware, a native listener for the transcript (ソニー heard as Sonia, デュナム spelled Dunam).
- Voice survey (2026-12-10, silero VAD over every audio source): of the CD tracks only 21 (opening, done) and
  23 hold speech. **Track 23 = slot 26, the voiced start of the ending** (Freya's farewell, then Flora, Atlas,
  Lando; PC-98 ids ENDING:0-~60), 5 min, no text on screen in the original. The ADPCM slots 80-10D are voice
  clips of in-game dialogue (shown in text boxes, `{10:n}` codes) and of the chapter demos (which print their
  text).
- **Voiced ending subtitled** (2026-12-10): 48 lines in `text/en/ending_voice.txt` (start, end, speaker, text;
  our translation after Alammo's PC-98 ENDING lines, transcript in `work/op/t23.txt`), one colour per speaker,
  pre-rendered and streamed through ADPCM RAM into VRAM blocks the scene leaves idle around each line
  (docs/re "Ending voice subtitles"). Checked in Mesen with slot 26 launched in place, not from a real
  playthrough save. The opening got the same SAT fix (entries 0-3 kept zero, reserve only while a line is up).
  Not checked: real hardware, a native listener; the VRAM plan is measured on one Mesen run, so a different
  CD timing on hardware could shift the scene against the measurement (60-frame margins around each line).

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

- **PC-98 script import APPLIED** (2026-12-08): Alammo (delacannon) agreed to the reuse of his PC-98 script
  (export in `ref/pc98-script/`, ignored by git). `tools/pc98.py apply` put his English into 2,281 speaker
  turns (1,765 of 3,767 messages changed); kept ours: 460 turns with working codes inside, 239 pieces the
  game glues at runtime (told by our English: it opens with a space or lower case, or his row does), and
  everything the PC-98 script does not match (about 17% of the text). `apply` is a one-time step: running it
  again on the current `text/en` is harmless but pointless. The pre-import English is in `work/en_old/`.
  `tools/pc98.py names` (table `NAMES`) gives every name one spelling across `text/en` and `glossary.md`:
  his most common one, since his script spells some names up to five ways; item names in the menus are his.
  Built and tested: every module fits (slot 05 tightest, 33.0 of 34.6 KB). Seen on screen (`work/emu/p1`,
  `p4`): cold boot, the opening scene, the warp list with the new names, Rho's imported line in Cruz.
  Not done: name colours are lost in imported turns (cosmetic); the imported lines were checked by length,
  codes and character set against ours, not read one by one; the "?" marks in `glossary.md` are stale;
  no README yet (it must credit Alammo); no CHD made.
- `work/emu/menu.mss` was remade for this build (debug menu open, cursor on WARP, list not yet open):
  cold boot, `run` at 900, `i` at 1100, `i` every 150 frames from 1500 to 9000, `TM2_POKE="9390:2086:80"`,
  `run` 9400-9419, `run+select` 9420-9430, `TM2_SAVE` at 9610. `tools/run_emu.sh ""` boots the ORIGINAL
  disc: pass the build's .cue.

- **On-screen pass** (2026-12-09, `work/emu/s9*`, `b2`, `l1`, `sv2`-`sv4`). Seen and correct: the Maskoon
  shop (opens on contact; Buy/Sell, price list, a purchase, a sale quote with Yes/No), an item used in
  battle, a level-up, Other > Save and Load, the title's Continue screen. Found and fixed there:
  - A line with an item or name inserted at runtime broke in mid-word: `en.wrap` now counts the letters an
    insert code can print (`en.INSERT`: name 12, party name 5, item 16, number 5). Such lines now break
    early rather than late ("Torch will fetch / 3 Gold. Is that all / right?").
  - The level-up lines were Japanese: a third print call, `JSR $4ED1`, was unknown to `tools/inline.py`
    (ten strings, all in bank `$6F`). No other routine prints inline strings (checked every `JSR x / BIT y`).
  - The build re-wrapped the main program's menu strings at 28 letters, which broke the Continue screen:
    they now go through `en.fit` (left as written; a string that places its own cursor is never wrapped).
  - The save row showed the prologue's kanji as its chapter mark: the table at bank `$73` `$6761` now
    holds "Pr", "C1"-"C4", "C5" (`patch_engine.DATA`), and i73676F is written in raw bytes because the game
    writes the mark at byte 8 of that string. The item names for the four letters were over 16 letters.
  - Harness: `tools/menustate.sh` remakes `work/emu/menu.mss`; run it after EVERY build (a state keeps the
    old word dictionary and prints wrong words). `warp.sh` takes `wait:n` in WALK. Gold: poke `$E9A1` while
    in the field (bank `$87` is at MPR7 only then; with the debug menu open the poke is lost). Debug LVL
    (down, i) levels the party up at once. `warp.sh 34` (Cape Cave) then `WALK="down:200 left:90"` meets
    a battle near frame 10920. In the command menu the cursor stays where it was last.

- **v0.9 (beta) released** (2026-12-09) at `second-save/legend-of-heroes-ii-pcecd-en`, on the user's say-so:
  `tools/release.py 0.9` -> `release/Legend_of_Heroes_II_EN_v0.9.zip` (xdelta of Track 02 + README.txt from
  `docs/PATCHING.txt`; notes from `docs/release_notes.md`). It packages the build in `build/` and does not
  rebuild: the QA gate only passes on the exact build the tour ran on.
  - Visual QA: `tools/tour.sh` warps to the 47 entries of the debug list (the list stops at Throne Room;
    list C's other 35 names are not warp targets), full-size sheets in `work/qa/tour`, brief in
    `docs/visual-qa-brief.md`. Three rounds (`work/qa_round1`, `work/qa_round2`, `work/qa`); the third: 203
    sheets, 200 ok, 3 settled in `verdicts/recheck_1.tsv`.
  - Found and fixed by it: the place panel holds **12** letters (a 13th cell is drawn over its border; long
    names go short or bare there only), ports are "Port X", spaced `!!`/`!?`, a wrong shop prompt (m01837),
    one name per place (Abyss Mouth, Ludia Town), no one-word last line (`en.wrap`), and the printer now
    redraws a half cell in the colour of its first drawing (`halfwidth.s` "Colour": a yellow name's last
    letter used to turn white). Bank `$6C` has about 3 free bytes left after that.
  - Checked on the original disc (`work/emu/jp_open`): its dialogue box also fills four lines, so the
    continue arrow on the border of a full box is the game's own.
  - Not done: no tour of the Japanese disc to compare; no leftover-Japanese scan of the final track; the
    tour is the prologue party walking about, so story scenes, later-chapter battles, game over and the
    chapter cards are still unseen; monster names over 12 letters may overflow a battle line; no CHD.

- **v0.9.1, released 2026-12-09** (pre-release; round four: 201 sheets, all ok; patched Track 02 SHA-1
  76b8960f8ca0200490d0578d23f78372cf413c72). Left as is: the panel reads "Town of Izu"/"Town of Wil" where other
  towns read "X Town"; "A Domy appeared!" for a pair; a monster name can break across two lines of the encounter line. The build in `build/` is this one.
  - Battle lines are safe for a 15-letter name: every main-program line with a name keeps at most 13 other
    letters on the name's line (`text/en/inline.tsv`: "Slime A: 11 damage!", stat lines "X's Defense / fell
    by 5.", "is defeated!"). The number is right-aligned in a 4-wide field, hence the gap after the colon.
    Four monsters renamed to fit 15 with their A/B letter: Cold Turtle, Land Jelly, Puppet Guard, Red Fang.
    `en.INSERT`: a name code (`1B`, `07`) counts 15 in module messages. Seen: `work/emu/c2`, `k44`, `k46`.
  - The runtime-joined pieces were read against the Japanese (all 239, list made by a scratch script):
    fixed the Guard's exit line (m03073: "This is the exit to" + region + "."), a doubled "but" (m02483),
    m01676, m01351/m01352. The spell guide (m00754-m00763), the damage pair and the spat-spell pair read
    correctly on paper; none of these was seen on screen.
  - Leftover scan (`jp_left.py --sjis --orig` on the main program, `0x41000`-`0x60FFF`): 18 short runs, all
    old copies of strings the build moved (dead bytes) or debug text.
  - Game over was seen in the tour: "X fainted!", "X was routed.", then "Back to last town / Back before
    battle". Chapter titles are consistent across `text/en` (The Open Abyss, Where Heroes Went, The Dragon's
    Egg, The Dark Ruler, Prayer and Hope); the cards themselves are still unseen.

- **v0.9.2, released 2026-12-11** (pre-release): the opening and ending voice subtitles; patched Track 02 SHA-1
  ba8478aa5786d58f2fa5ed5a9cf1032ebc7ba6d3. The QA tour was not re-run: it does not reach slots 20/26, which
  changed (checked in Mesen instead, see above). The build in `build/` is this one.

- **v0.9.3, built 2026-12-26, NOT released** (issue #1, "Tactics menu is broken"): Other > Tactics prints list E's
  values (`sE000`-`sE007`) in an 8-letter field; "Don't use" (9) wrapped its last letter onto a new line and the
  6-line box scrolled, so the menu showed lone "e" rows and lost its top rows. `sE003` is now "Never";
  `tests/test_build.py` asserts list E stays within 8 letters. Seen in Mesen: before `work/emu/tac0`, after
  `work/emu/tac1` (all six rows) and `tac2` (toggling Heal Magic to Use and Auto Battle to ON redraws cleanly).
  Patched Track 02 SHA-1 2c2470e5b648101c78f6b3dc266f7686f1ebe59f.
  - QA round five (2026-12-26) on this exact build: `tools/tour.sh`, 201 sheets in `work/qa` (round four moved to
    `work/qa_round4`), four reviewers: 191 ok, 10 issues, settled in `verdicts/recheck_1.tsv`. Six were cursor
    text flush left in its box, which the original does too (warp list compared on the Japanese disc): ok. Four
    (w35_sheet_3, w36_sheet_3, w37_sheet_2, w38_sheet_2) are the place-name pop-ups: the English sits flush
    left in a fixed box (up to ~28 px empty on the right) while the original centres it with `{$A0}` padding.
    Present since v0.9, accepted as a known cosmetic for this hotfix, NOT fixed. Fix: left-pad the 31 pure
    `{10:0}...{11:30}` pop-up strings in `text/en` to centre in the ~15-letter box (measure the box first);
    the same strings still say "Port of Neria/Rondo/Yord" where the rest says "Port X".
  - `release.py 0.9.3` passed: `release/Legend_of_Heroes_II_EN_v0.9.3.zip` (SHA-1
    d22c6a0bd3dd505a3baa4c13b34a41b98f688c25). Not published.

## Next, in order
0. (done: v0.9.2 released.)
   Still unseen on screen: the chapter cards and demos through the real story path, story scenes past the
   prologue, the runtime-joined lines.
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
