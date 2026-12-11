# Dragon Slayer: The Legend of Heroes II (PC Engine CD): English translation

Unofficial English fan translation of **Dragon Slayer: The Legend of Heroes II** (ドラゴンスレイヤー英雄伝説II, PC Engine
Super CD-ROM², Nihon Falcom / Hudson Soft, 1992): the English text and the tools that build the patch.

![A conversation in Liesel, in English](docs/img/dialogue.gif)

| | |
|---|---|
| ![Title screen](docs/img/title.png) | ![Dialogue](docs/img/dialogue.png) |
| ![Shop](docs/img/shop.png) | ![Battle](docs/img/battle.png) |

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository
holds no game data: you need your own dump of the Japanese disc.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. A savestate helps most.

**This is a beta (v0.9.2).** All the text is in English, but most of the game has only been checked by tools and by
warping around with the game's debug menu, not played from start to finish.

## Translation status

| Part | Status |
|---|---|
| Dialogue (3,767 messages) | English |
| Menus, items, spells, shops, battle and system messages | English |
| Chapter narration screens | English |
| Ending and staff roll | English, names romanised given name first |
| System Card and backup RAM warnings | English |
| Title screen and logos | Already in Latin letters in the original |
| Voiced opening and voiced start of the ending | Japanese voice, English subtitles |
| Voiced lines in story scenes | Japanese voice; the same words are in the English text box |
| Game over and chapter-end cards | Not checked |

## Known issues

- A line that carries an item or character name inserted by the game can break earlier than it needs to.
- Name colours inside dialogue are missing in most lines.
- Spell lines in battle read stiffly ("Atlas: Slime A targeted, cast Flam."): the game fixes the word order.
- The save list marks chapters as `Pr`, `C1` to `C5`.
- The place panel holds 12 letters, so some places show a short name there ("Grostos" for Grostos Castle).
- Some staff-roll name readings are unconfirmed (`docs/decisions.md`).

## Patching

The release zip holds one xdelta patch and a `README.txt` with the steps. Only Track 02 (the data track) changes.
Apply the patch to Track 02 with any xdelta3 patcher (Delta Patcher, xdelta UI, or
`xdelta3 -d -B 116506320 -s ORIGINAL PATCH OUTPUT`), put the result in place of Track 02 under the original file
name, and load your original `.cue`. A single-`.bin` dump or a CHD won't work.

Base image ([Redump](http://redump.org/), BIN/CUE, 24 tracks), the track the patch applies to:

| Track | File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|---|
| 2 | Dragon Slayer - The Legend of Heroes II (Japan) (Track 02).bin | 116,506,320 | 47525085 | e5dd0a53694df8730eb9ceb2a9fca8d5 | da4777d43b7270d9c199a14f9ff38e3fe90f0b16 |

The other tracks' SHA-1 are in `rom.sha1`; the patched track's hashes are in the zip's README and the release notes.

Tested in Mesen 2. Start from a cold boot: savestates made on the Japanese disc keep the old code and won't show
the translation.

## What's here

| Path | What it is |
|---|---|
| `text/en/` | The English text, one file per game module. Translation fixes go here. |
| `glossary.md` | Names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, emulator harness, release. |
| `tests/` | Checks run before every commit (the disc parts skip without the disc). |
| `docs/re/` | Reverse-engineering notes: disc layout, text engine, compression, debug menu. |
| `docs/decisions.md`, `docs/status.md` | Rulings with their reasons; current progress and open bugs. |

## Building from source

Needs Python 3, `xdelta3` for the release step, and the original disc in `rom/` (hashes in `rom.sha1`; the build
refuses any other dump).

    python3 tools/bin2iso.py "rom/Dragon Slayer - The Legend of Heroes II (Japan) (Track 02).bin" work/t02.iso 231
    python3 -X utf8 tools/extract.py       # the Japanese text -> text/jp/ (not in this repository)
    python3 -X utf8 tools/build.py         # -> build/Dragon Slayer - The Legend of Heroes II (Japan).cue
    python3 -X utf8 tools/release.py 0.9.1   # -> release/ (needs the visual-QA sheets of that build)

## Credits

- Dialogue: **Alammo** (delacannon) wrote the English script of the PC-98 version and kindly allowed its reuse
  here. Most spoken lines are theirs, adapted to this version's layout and names; thank you.
- PC Engine CD hacking, the rest of the translation (menus, battle and system text, narration, lines the PC-98
  script does not have) and testing: Antoine Clerc-Renaud.
- Made with extensive AI assistance (Anthropic's Claude) for reverse engineering, tools, translation and review.
  Corrections are very welcome.

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)

*Dragon Slayer: The Legend of Heroes II* belongs to Nihon Falcom, Hudson Soft (now Konami) and its other rights
holders. This is an unofficial, non-commercial fan work, not affiliated with or endorsed by them. No pre-patched
images, please.

## Licence

Tools and docs: MIT (see LICENSE). The game itself is not included.
