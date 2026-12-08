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

## Next (phase 1, in order)
1. Cover the slots `tools/modules.py` rejects (1E-7F): find their text tables (same decoder? `$7EFA` raw mode?).
2. Decode the one-byte character table (`20-7F`, `A0-DF`, mode `$2C0B`, handlers `$67B9`) and the 32 control
   codes (`$6778`, bank `$71`): needed before any message can be shown as text.
3. Main program strings (slot 01: menus, items, spells, names) and the plain Shift-JIS narration (slot 3B etc.).
4. LZSS compressor + roundtrip test (decode -> encode -> decode equal; fits the slot).
5. Extract everything to `text/`; count the script.
6. Graphics-text survey (title already shows "New Game / Continue" in English).
7. Free space: slots are 128 sectors, the size table byte must grow with a program; both disc copies get patched.

## Then
Phase 2 debug tool (warp by program number looks feasible: `$3A6B` takes the program in A), phase 3 identity build.

## Open questions for the user
See `docs/decisions.md` (names/romanization, honorifics, approval mode): not asked yet.
