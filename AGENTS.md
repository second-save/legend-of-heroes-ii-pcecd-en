# Dragon Slayer: The Legend of Heroes II (PC Engine CD-ROM², Hudson/Falcom 1992) English translation

The dialogue reuses Alammo's (delacannon) PC-98 English script with their permission (2026-12-08; `ref/pc98-script`,
imported by `tools/pc98.py`); everything it does not cover is our own translation. Credit him in any release.
Skill: translate-retro-game (`~/.claude/skills/translate-retro-game`; `python3 tools/skill.py` prints it). Read it
before disc, text or QA work. Sister project with the same harness: `~/develop/gulliver-pcecd`.

Read `docs/status.md` first, then `docs/decisions.md` before asking the user anything.

## Commands (repo root, python3 -X utf8)
- Data track to 2048-byte image: `python3 tools/bin2iso.py "rom/Dragon Slayer - The Legend of Heroes II (Japan) (Track 02).bin" work/t02.iso 231`
- Disc slots: `python3 tools/slots.py`. Text survey: `python3 -X utf8 tools/survey.py` -> work/survey.tsv.
- Hex + Shift-JIS view: `python3 -X utf8 tools/hexview.py work/t02.iso OFFSET LEN`.
- Disassembly: `python3 tools/dis6280.py FILE FILE_OFFSET CPU_ADDR [COUNT]` (slot 01 bank `$68+k` = iso `0x41000 + k*0x2000`).
- Check: `for t in tests/test_*.py; do python3 -X utf8 $t || exit 1; done` (pre-commit runs it).
- Emulator: shared Mesen at `tools/mesen` (symlink to ~/develop/tools/mesen; never download another copy).
  `TM2_FRAMES=n TM2_KEYS="300-305:run;..." TM2_LOAD="frame:/abs/x.mss" TM2_SAVE=... tools/run_emu.sh "" /ABS/OUTDIR`
  (OUTDIR must be absolute; options at the top of tools/boot.lua; the Gulliver-only ones there don't apply).
  RAM dump: `GB_STATE=x.mss GB_FRAMES=n GB_OUT=dir Mesen --testRunner CUE tools/lua/ramdump.lua`.
  run_emu.sh deletes only this game's .sav in the shared Saves/.

## Paths
- Original disc (never modified): `rom/` (hashes in rom.sha1). RE notes: `docs/re/README.md`.
- Savestates: `work/emu/*.mss` (start.mss = first dialogue of a new game).

## Rulings
- Edit source files only with the file-edit tool (the guard hook blocks sed -i / heredocs / python -c rewrites).
- Pad buttons in Mesen PCE: i, ii, select, run, up/down/left/right.
- Never print long stretches of the game script in chat or docs; work on it in files.
