# Reverse-engineering notes

Dragon Slayer: The Legend of Heroes II, PC Engine CD-ROM² (Hudson/Falcom, disc id `EIYU_DENSETSU_2 921107`).
All LBAs below are data-track LBAs = sector numbers in `work/t02.iso` (track 2 with its 231-sector pregap removed).

## Disc layout
- 24 tracks: 1 = warning audio, 2 = the only data track (49,304 sectors after the pregap), 3-24 = CD audio music.
- No filesystem. LBA 0-1 = IPL (loads 3 sectors from LBA 2 to `$3000`, runs `$3A00`).
- **LBA 2, offset 0: 256-byte size table**, one byte per program = sector count (copied to `$3B08` at boot).
- **Program N sits at LBA `N*128 + 2`** (128-sector slots; `$3AE7` in the boot program). `tools/slots.py` lists them.
  - Slots 00-7F: programs. 01 = main program (0x40 sectors, loaded at bank `$68` = `$4000`). 20 = title/boot,
    2C/3E = opening. Most slots 60-7F start `JMP $6015` (modules run at `$6000`). 03 = first town.
  - `$3A6B` loads a program's first 0x50 sectors at bank `$73` (MPR4 up); `$3A8A` loads the rest.
  - Slots 80-11F (LBA 0x4002+): ADPCM streams, played by `$3AC4` (LBA `0x4002 + N*128`).
  - **LBA 0x9000+ (slots 120-17F) is a byte-identical copy of slots 00-5F.** A patch must write both copies.
- Trap: tile maps, sound data and ADPCM match a naive Shift-JIS pattern. Only ~25 KB of the disc is plain
  Shift-JIS (`tools/survey.py`, kana-density filter): cutscene narration (slot 3B has 5 KB), a few system strings.

## Text engine (main program, slot 01; bank `$68` is fixed at `$4000`, banks `$69`-`$77` swap into `$6000`)
- Far call: `JSR $4812`/`$4830` + `BIT $addr` (target after the JSR), caller's MPR3 bank kept at `$2F02,X` (depth `$3E`).
- **Dialogue printer: bank `$71`, loop at `$6709`**. `JSR $5021` fetches the next byte from `($7C)`; `$672F` dispatches:
  - `00-1F` control codes, jump table `$6778` (32 entries). Seen: `00` end, `0D` newline, `10 xx`, `11 xx` (wait?).
  - `80-9F`, `E0-FF`: Shift-JIS lead byte, the next byte is the trail byte (kanji).
  - `20-7F` (except `60` -> `$688C`) and `A0-DF`: one-byte characters (half-width-katakana codes shown as kana;
    handler table `$67B9` indexed by mode `$2C0B`). **The engine already prints one byte per character.**
  - Glyphs come from the System Card: `EX_GETFNT $E060`, `_dh=1` (12x12), buffer `$309B`; drawn by bank `$6C` `$601E`.
    Four custom 12x12 glyphs: codes at `$6919`, bitmaps (24 bytes each) at `$6921` (bank `$6C`).
- Messages are copied into the RAM buffer `$30E5` first (`$5036`/`$5056`/`$5066`), then printed from there.
- **Dialogue is LZSS-compressed on disc.** Decoder in bank `$68`: `$5796` = init (source A/X -> `$31/$32`, clears a
  256-byte ring at `$E000`, write position `$EF`), `$57AC` = next output byte:
  - flag bits MSB first (`$35` counter, `$33` shift register): 1 = literal byte; 0 = match;
  - match = one byte ring position (absolute, 0-255) + a 4-bit length, value + 2; length nibbles come two per
    byte (high nibble first) from the same stream (`$5776`);
  - every output byte is also written to the ring.
  - `$57F1`/`$5811` patch the fetch code for sources in other banks (variants at `$582D`/`$5835`).
  - `tools/lz.py` decodes it; `tests/test_lz.py` checks it against the game (message and source position).

## Module format (program slots holding a map/scenario)
- Offset 0: resource table, 3 bytes per entry (`$4743`): bank offset from the module's first bank (`$41`), then a
  16-bit value whose top 3 bits add banks and low 13 bits are the address (`$46EF`) = **a plain offset in the module**.
  Entries 0-2 are `JMP`s (code at `$6000`). **Resource 4 = text table.**
- Text table: 16-bit module offsets, one per text block, `0000` = none, running up to the first block.
- A text block = one LZSS stream of `00`-terminated messages. To show message N of block `$AF` the game
  (`$7DA2`, bank `$6E`) restarts the decoder at the block start and skips N messages (`$7DC0`). When `$7EFA` is
  non-zero the block is read raw instead (`$7D84`/`$7D91`), not seen yet.
- So a block can change size freely as long as the table is rewritten; message order inside a block is the id.
- `tools/modules.py`: slots 02-1D parse this way: 626 blocks, 11,431 messages, 182 KB compressed -> 236 KB.
  First town = slot 03: 27 blocks, 804 messages; the first line of a new game is block 14, message 3B.
- One-byte characters (`tools/textcodec.py` prints the tables, read from bank `$71` `$6A82`/`$6A02`):
  `20-5F` = full-width ASCII (digits, **A-Z upper case only**, punctuation), `61-7E` = voiced kana,
  `A1-DF` = kana in half-width-katakana order; `60` = one cell right (the space). Hiragana print as katakana
  between `0E` and `0F`. English needs lower case and a narrower font: engine work, not just a table swap.
- **Stored messages are not what the printer reads.** `$7DDA` (bank `$6E`, jump table `$7DEF`) copies a
  message to the buffer `$30E5` and rewrites codes: a number is stored as ASCII digits after the code and read
  greedily (`$7E9C`: codes `02 03 10 11 15`, and `1C` which becomes `13 n`); `1D`/`1E` take one optional digit;
  `13` becomes `12` and turns the following newlines into `0C`; `16`-`1A` become `15 02/04/03/05/01`;
  `07`/`1B` become `13` + (`$BB`/`$BA` | 80); `1F n` inserts message n-1 of block 01 (nested, bank saved at
  `$EC24`). `tools/textcodec.py` follows this stored format (`{10:3}`, `{1F:hh}`). English: a digit right
  after a number code would be read into the number, so `tools/en.py` puts `0F` between them.
- **English printer** (`tools/asm/halfwidth.s`): the one-byte path `$69C0` (bank `$71`) now pairs two bytes
  20-7F into `$F9`/`$F8`; the bitmap fetch `$60D2` (bank `$6C`) builds the 12x12 cell from two 6x12 glyphs when
  `$F9` < 80. Font and code sit in the `FF` filler at the end of banks `$6C` (`$7966`) and `$71` (`$73FB`).
  Byte 60 is still the game's "one cell right". The dialogue window is 14 cells = 28 letters wide, 4 lines
  high, and scrolls up by itself when a message has more lines (tested with 7 lines): no page breaks needed.
- **Main program strings** (bank `$71`): six lists of 00-terminated strings, picked by index; each base is
  loaded as `LDY #hi / LDX #lo` in the code at `$6B6E`-`$6C60`: `$6C86` (105 strings, 880 bytes), `$6FF6` (32),
  `$70B9` (82, 691 bytes), `$736C` (4), `$7388` (16), `$73CD` (9, ends `$73FB`). 248 strings, longest 14 bytes.
  Same byte format as dialogue. A list can move (to the `FF` filler from `$741E`) by changing its two operands.
  Other banks hold a few more strings (`$70` `$6A00`/`$7800`, `$6F` `$6000`, `$6A` `$6300`): not looked at.
  `tools/mainstrings.py` extracts and repacks them (marker build, cold boot: list A = items, shown in a
  16-letter list window; list D = party names, shown in the status panel). A savestate keeps the old main
  program in RAM: test main-program changes from a cold boot only.
- **Inline strings**: the command menu, SAVE/LOAD menu and system prompts sit inside the code, printed by
  `JSR $4ED5` / `BIT addr` (145 distinct strings, 3.3 KB, banks `$69`-`$73`, most in `$70`, `$6F`, `$6A`; e.g.
  the command menu at `$630C` in bank `$6A`) and `JSR $503E` / `BIT addr` (12 short ones). They are in the
  printer's buffer format (`16 x y w h` opens a window box of that size, numbers are raw bytes). Not
  extracted yet (`work/probe27.py` counts them).
- Non-town modules have no filler after their text (`build.py --marker all`: room = old size), so English that
  grows there needs blocks placed in other free runs of the module (pointers are 16-bit module offsets).
- **Word dictionary** (`tools/dictionary.py`, `dict` in `tools/asm/halfwidth.s`): the copy loop's test at
  `$7DDD` (bank `$6E`) now jumps to `dict` (`$7F3E`). A stored byte F9/FA + n (1-250) is replaced by word n,
  fetched letter by letter from bank `$6B` (`getbyte` `$70C6`, pointers and words at `$7100`-`$7FFF`) through
  the game's far call `JSR $480C` / `BIT addr` (far calls: `$4800` + 6k = bank `$69` + k, bank numbers
  filled in at start; A, X, Y pass in, A and X come back). F9/FA are not used as lead bytes by the Japanese
  dialogue, but they are trail bytes (日 = 93 FA): `dict` passes a Shift-JIS pair through whole. Only module
  messages go through this loop; the main program's own strings cannot use the dictionary.
  The zero run at `$5463` (bank `$68`) is not free: it is a 256-byte table (`STA $5463,X`, count at `$5563`).
- Module header: only resources 3, 4 (text table) and 5 are offsets. Later 3-byte entries are something else;
  reading them as block ends cut blocks short (fixed 2026-12-08). A text block runs to the next text pointer.
- Printer control codes (buffer format, handlers `$6778`): `01` page/wait, `02 x` / `03 y` cursor, `04-07` font mode, `08-0B` cursor
  moves, `0C`, `0D` newline, `0E`/`0F` katakana on/off, `10 n`, `11 n` pause, `12`, `13` (ends most messages, its
  argument is the `00`), `14`, `15 n`, `16 a b c d` and `18 a b c d` (four values, high bit set: window box),
  `1A`/`1B` next name/number from a list, `1C n` tab, `1D n` name, `1E n` number. `tests/test_textcodec.py`
  roundtrips all 15,461 messages.
- In each module the last table entry (slot 03: block 2D, 27 KB) is not dialogue (bytes `FF`, `FB`, `F6`...):
  probably the event script. Dialogue blocks are clean. Unknown: a few `E3-E6 xx` pairs inside dialogue.
- Not yet covered: slots 1E-7F (most start with `JMP`s too but fail the table check: other layouts, battle,
  cutscenes), the main program's own strings (slot 01: menus, items, names), plain Shift-JIS narration.

## Space and memory (measured 2026-12-08; `tools/freespace.py`)
- A program's first 0x50 sectors (160 KB) are resident at banks `$73`-`$86`; sectors beyond 0x50 are read into
  ADPCM RAM (`$3A8A` -> `AD_READ $E033`): sound, not program. The main program keeps banks `$68`-`$72`.
- The last entry of a text table points at the end of the text (zeros follow): it is an end mark, not a block.
  `modules.blocks` still returns it; `extract.py` drops it as non-text.
- Town modules (slots 02-15) have only 2.5-8 KB of zeros after their text (slot 03: 5.7 KB after 22.3 KB of
  compressed text, and it already uses 0x4E of its 0x50 resident sectors). Dungeon-type modules have 7-65 KB.
- The game's LZSS packs English prose to about 70% (Japanese blocks: 74%). English at roughly twice the
  characters would need ~35 KB in slot 03 against ~28 KB available. **So plain re-insertion will not fit the
  towns.** Options, to settle in the engine spike: a larger LZ window (zlib reaches 43% on the same sample; the
  decoder is ~100 bytes at `$5796`-`$57F0`, its ring is 256 bytes at `$E000` in bank `$87`), dictionary or
  pair codes in the printer (bytes `80-9F`/`E0-FF` are free in English), growing a module to the full 0x50 sectors.

## Debug menu (the game's own)
- In the field loop (bank `$6A` `$6032`): hold Run, press Select. With bit 7 of zero page `$86` set the game
  opens its debug menu (bank `$69` `$73E5`): WARP (list of every place, starting with "Debug Village"), LVL,
  GOLD, ITEM, MAGIC, PATH/ENTRY/MASK/ENCNT/SPOT switches, VISUAL.
  `TM2_POKE="20:2086:80" TM2_KEYS="100-119:run;120-130:run+select;300-305:i"` from a field state opens WARP.
  `work/emu/q5/ctl.mss` = Atlas in control in Elasta (English build of 2026-12-08).
- Font mode 2 (code `06`, set by every number) draws the game's own narrow glyphs (bank `$6C` `$6513`, 123
  codes listed at `$6A33`); a code that set lacks goes through `$69C0`: the English `pair` hook answers with
  a blank there.
- Slots with header `78 64 F5` (20 23 26 29 2C 2F 32 35 38 3B 3E) are standalone programs loaded at `$4000`
  (file offset = address - `$4000`), three slots each (code, then data). See "Chapter demos".

## Chapter demos (`tools/demos.py`, `tools/asm/demo.s`)
- 2F 32 35 38 3B = the voiced interludes that open chapters 1-4 and the final chapter: 118 strings. Same
  engine in all five (`$5000`-`$5FFF` identical). 29 = ending and staff roll (another engine, lines ended by
  `0D`, not extracted). 20 23 26 2C 3E hold no text of this game (2C is what debug mode plays as "opening").
- Printer `$56F5`, called as `JSR $56F5 / BIT string`. Every character is two bytes read into `$F9`/`$F8`;
  codes below 20: `00` end (waits for a button), `01` newline, `02`/`03` end variants, `04`/`05` page waits,
  `07` clear, `09 a16` jump, `0A a16` call, `0B a16` machine code, `0C n` wait n frames (voice timing),
  `0D`-`14` colours 0-7, `15 n` letter delay / `16` restore, `17`/`18` speaker name on/off. Window: 18 cells
  x 4 lines (`$6E`/`$6F`), auto-wrap at 18.
- Glyphs: `$5C32` = `LDA #1 / STA $FF / JSR $E060` (System Card EX_GETFNT, 12x12, buffer at `($FA)`: 16 rows x
  2 bytes, left-aligned). English: the JSR goes to a routine in the slot's biggest FF run that builds the
  cell from two ASCII letters when `$F9` < 80 (same 6x12 font as the dialogue), so a string is pairs of
  letters, 36 per line. `demos.encode` pads odd runs (or passes the space across a code).
- Strings that grow move to the FF run or to the old place of another moved string; `BIT` operands updated.
  Slot 3B has 1.2 KB left, the others over 7 KB.
- **Slot 29, ending and staff roll**: one block of CR LF lines at `$5C88` (359 lines, ended by `1A`; only
  pointer: `BIT $5C88` at `$54FE`). A line `/*` ends a page (14 lines at most), `09` = tab (16 px), `07` =
  half a line down, `01`-`06` = the program's own 16x16 glyphs (`$7EC5`: three surname kanji, "II", ㈲ in two
  halves). Reader `$72A1`: 80-9F/E0+ two bytes -> `$73FA` (EX_GETFNT at `$749D`), A0-DF half-width kana
  (`$76C5`), 20-7F its own 8x16 capitals (`$7AC5`, 20-5F only; `$757B`). Text origin on the pages with a
  picture is x = 124, so a line has 132 px: 8 px capitals are too wide for names. English goes through
  `pair` (JSR at `$72CA`) + `glyph` (JSR at `$74A1`) in the FF run at `$7FF4`: 6 px letters, two per cell.
  `demos.insert_ending` reads `text/en/ending.txt` (same 359 lines) and moves the block after that code.
- How the game starts one: script command at bank `$6E` `$73DB` (program number from the script): normally
  it stores the chapter index in `$26E2` and restarts program 01 (chapter card, save), which then runs the
  demo; with bit 5 of `$86` set it runs the program at once through `$40D5` (A = slot).
- **Seeing one from a cold boot**: `OPENING=3B python3 -X utf8 tools/build.py` writes `work/build-demo/` with
  that demo copied over slots 2C-2E; with bit 5 of `$86` set (`TM2_POKE` from `work/emu/demo_pokes.txt`), New
  Game plays it (`TM2_KEYS="900-905:run;1100-1105:i;1400-1405:run;1700-1705:run"`, text from frame 1700;
  `TM2_MASH="i:1900-40000:160"` turns the pages). `JPDEMO=1` keeps the Japanese for comparison. Launched this
  way 3B shows a white text band and pauses of about 8,000 frames between some pages, in Japanese too.

## Opening subtitles (`demos.insert_opening`, `tools/asm/opening.s`, `text/en/opening.txt`)
- Slot 20 plays the voiced opening (copyright, title, pictures; also the attract loop at boot). Voice and music
  are CD track 21 (CD_PLAY at `$5518`; the BIOS call takes ~124 frames to seek and returns when the track
  plays). No text on screen in the original; the narration differs from the PC-98 opening text.
- Transcript: whisper.cpp large-v3 over track 21 (`work/op/`, not in git); times from silero VAD
  (`whisper-vad-speech-segments --vad-min-silence-duration-ms 150 --vad-speech-pad-ms 0`).
- Program: main loop `$4013`, once a frame, ends `JSR $4037` at `$401C` (hooked: `frame`). Its IRQ1 (`$403C`)
  keeps the VDC register select in `$F7`, never touches MAWR, bumps `$2F` every vblank, uploads the 512-colour
  buffer `$2BBB` when bit 2 of `$38` is set. Sprite builder `$4AF0` writes SAT entries from `$30DC` (0 by
  default) and DMAs the SAT every frame.
- Display: both halves of the 64x64 BAT hold pictures (double buffer, scroll X 0/256), so text is sprites:
  n cells of 16x16 at SAT entries 4..3+n while a line is up (`$30DC` = 4+n, back to 0 when it ends: the builder
  stops when the 64 entries run out, the ending's dragon uses 48, and it clears what it leaves behind).
  Entries 0-3 stay zero: the scenes of this engine show VRAM `$7F00-$7F0F` (SAT entries 0-3, tile 2032) as a
  blank background tile. Palette 10, y = 64+204. 20 aligned 64-word VRAM
  blocks are never non-zero nor referenced by the BAT through the opening (checked at 13 frames, f1950-10400);
  16 are used (list in opening.s). One line of at most 40 letters, drawn once per line with an outline.
- Measured sync in Mesen (CD player sector vs frame): line 1 shows at 19.19 s into the track, f8000 = 100.20 s.
- `tools/lua/borrowcheck.lua` (draw `$6600` to `$4037`, f1-10000 from boot): no tile the subtitle code wrote is
  shown by the scene.

## Ending voice subtitles (`demos.insert_ending_voice`, `tools/asm/ending.s`, `text/en/ending_voice.txt`)
- Slot 26 is the voiced start of the ending (about 5 min, CD track 23, CD_PLAY at `$5589`); slot 29's ending
  text follows it. Same engine as slot 20 (identical to `$54E5`: `$401C` hook, IRQ, palette buffer, `$30DC`).
  48 lines, one colour per speaker (`demos.COLOURS`), our translation after Alammo's PC-98 `ENDING` lines.
- No room for the opening's approach: the program image fills card RAM and bank `$86`; free RAM is only `$9C8A`
  (374 bytes: code) and `$9E98` (344: variables and the rest of the code). The lines are pre-rendered by the
  build (`demos.render`, same look as opening.s) into 20 sectors in slot 20's unused tail (`EV_LBA`); `play`
  loads them with AD_TRANS to ADPCM `$6000` (the scene uses ADPCM `$0000-$49FF`, never plays it), then
  AD_READ (`_dh` = `$FF`: to VRAM) copies a record (frame, cells, colour, ADPCM address, per cell VRAM block,
  pattern, column) and each cell's planes 0-1; planes 2-3 are cleared by the CPU.
- VRAM: no block stays free for the whole scene, so each line borrows its own. `tools/lua/vramuse.lua` (run on a
  build without these subtitles, f1600-19800) logs per 16-word tile the frames it is written and shown (whole
  BAT: the scene changes the scroll mid-frame, so the end-of-frame scroll is not what was shown; and shown
  sprites); `tools/asm/ending_vram.txt` keeps it. `demos.ending_plan` picks, per line, blocks neither written
  nor shown from 60 frames before to 60 after the line whose next use is a write. Frames count from CD_PLAY's
  return (f1779 in that run; the scene's own VRAM timeline is anchored there too: with our AD_TRANS before
  CD_PLAY it returns at f1822 and every use moves by the same 43 frames).
- Checks (Mesen, slot 26 launched in place: `TM2_POKE="$(cat work/emu/demo_pokes.txt)" TM2_SETA="3AE7:2C:26"
  TM2_KEYS="900-905:run;1100-1105:i;1400-1405:run;1700-1705:run"`): borrowcheck (`BC_ON` = `show`, `BC_OFF` =
  `fetch`) finds only tile 2032, which the code keeps zero; f12000 = 170.11 s into the track for 170.13 s of
  frames since CD_PLAY returned.
- `work/emu/start.mss`: new game, first dialogue of the first town (frame 7990 of
  `TM2_KEYS="900-905:run;1100-1105:i" TM2_MASH="i:1300-7400:30"`).
- CD reads: `TM2_TRACE=E009` (zp columns = `_al _ah _bl _bh _cl _ch _dl _dh`; record = `_cl _ch _dl`).
- Font calls with caller stack: `tools/lua/fontcalls.lua` (FC_STATE, FC_FRAMES, FC_OUT, FC_KEYS).
- Who writes an address range: `TM2_WATCH="pceCdromRam:E0AA:E0AB"`.
