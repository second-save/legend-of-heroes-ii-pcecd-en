# Status

Updated 2026-12-08.

## Done
- Step 0: own git repo, disc in `rom/` pinned by `rom.sha1`, harness copied from gulliver-pcecd, guard hook live
  (it blocked a heredoc), original disc boots headless to the first dialogue.
- Phase 1 (recon), partly: disc layout, text engine, LZSS decoder algorithm. See `docs/re/README.md`.
- No existing PC Engine CD translation found (searched 2026-12-07). delacannon did not answer about reusing the
  PC-98 script, so this is a new translation.

- LZSS decoder (`tools/lz.py`, tested against the game) and module text tables (`tools/modules.py`): slots 02-1D
  hold 626 text blocks, 11,431 messages, 236 KB decoded.
- User rulings recorded in `docs/decisions.md` (Falcom official names, no honorifics, straight through).

- Text codec (`tools/textcodec.py`): one-byte tables and control codes; all 15,461 block messages roundtrip.

- All module types parse (92 slots; tables end at the first block or at the bytes `00 01 .. 0F`).
- `tools/extract.py` -> `text/jp/` (ignored by git: it is the game's script): **8,584 distinct messages**,
  ~590k characters with tags, used in 137,510 places (every dungeon-type module carries the same ~2,059 shared
  messages). 284 non-dialogue blocks skipped (event scripts, block 06).
- LZSS compressor (`lz.encode`): roundtrips, same size as the original, 33/51 blocks byte-identical.

## Next (phase 1, in order)
1. **Space and memory budget** (decides the engine design): English will be roughly +30% compressed per town
   module; slot 03 has ~3 KB between its last text block (0xD37D) and the next resource (0xE000). Find out:
   how much of a module is resident (`$3A6B` loads 0x50 sectors at bank `$73`; `$3A8A` puts the rest where?),
   whether text table + blocks can move to the module's end (resource 4's bank byte gives reach), and whether
   dictionary/pair codes in the printer (bytes `80-9F`, `E0-FF` are free in English) are needed.
2. Main program strings (slot 01: menus, items, spells, names) and the plain Shift-JIS narration (slot 3B etc.).
3. Name the `E3-E6 xx` pairs seen inside dialogue; what blocks 01-13 of the shared set are (items? battle?).
4. Graphics-text survey (title already shows "New Game / Continue" in English).
5. Both disc copies get patched; the size table byte must grow with a program.

## Then
Phase 2 debug tool (warp by program number looks feasible: `$3A6B` takes the program in A), phase 3 identity build.

## Open questions for the user
See `docs/decisions.md` (names/romanization, honorifics, approval mode): not asked yet.
