# Status

Updated 2026-12-08.

## Done
- Step 0: own git repo, disc in `rom/` pinned by `rom.sha1`, harness copied from gulliver-pcecd, guard hook live
  (it blocked a heredoc), original disc boots headless to the first dialogue.
- Phase 1 (recon), partly: disc layout, text engine, LZSS decoder algorithm. See `docs/re/README.md`.
- No existing PC Engine CD translation found (searched 2026-12-07). delacannon did not answer about reusing the
  PC-98 script, so this is a new translation.

## Next (phase 1, in order)
1. `tools/lz.py`: the LZSS decoder from the notes, then a compressor; test = decode the stream that yields the
   first dialogue (its bytes are in work RAM `$30E5` in `work/emu/start.mss`).
2. Find how a scenario's messages are addressed: break on `$5796` (decoder init) from `start.mss`, log A/X, the
   mapped banks and the caller; map the source back to its slot with `tools/rammap.py`.
3. Decode the one-byte character table (`20-7F`, `A0-DF`, mode `$2C0B`) and the 32 control codes (`$6778`).
4. Extract every message of every slot; count the script. Cutscene narration is plain Shift-JIS (slot 3B etc.).
5. Graphics-text survey (title already shows "New Game / Continue" in English).
6. Free space: slots are 128 sectors, the size table byte must grow with a program; both disc copies get patched.

## Then
Phase 2 debug tool (warp by program number looks feasible: `$3A6B` takes the program in A), phase 3 identity build.

## Open questions for the user
See `docs/decisions.md` (names/romanization, honorifics, approval mode): not asked yet.
