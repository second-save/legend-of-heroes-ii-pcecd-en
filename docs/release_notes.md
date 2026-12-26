English fan translation of *Dragon Slayer: The Legend of Heroes II* (ドラゴンスレイヤー英雄伝説II, Nihon Falcom / Hudson Soft 1992, PC Engine Super CD-ROM²).

**Beta.** All the text is in English: dialogue, menus, items, spells, shops, battle and system messages, the chapter narration screens, the ending and the staff roll. Most of it has been checked by tools and by warping around with the game's debug menu, not played from start to finish, so please [report](../../issues/new/choose) anything odd. The voices stay Japanese.

**New in v0.9.3:** the Other > Tactics menu is readable again: "Don't use" was one letter too wide for its field, wrapped and scrolled the menu into garbled lines. It now reads "Never" (issue #1).

**v0.9.2:** English subtitles for the two voiced scenes that had no text on screen: the opening narration (also in the attract loop at boot) and the voiced farewell at the start of the ending, one colour per speaker. Both were checked in Mesen, the ending by launching its scene directly rather than through a full playthrough.

**v0.9.1:** battle messages no longer break mid-word with a long monster name (the damage line now reads "Slime A: 11 damage!"); four monster names shortened to fit (Cold Turtle, Land Jelly, Puppet Guard, Red Fang); four lines the game joins at run time corrected, among them a guard's "This is the exit to Aful."

**Credits:** most spoken lines are **Alammo**'s (delacannon) English script for the PC-98 version, reused with their permission and adapted to this version. Everything else was translated for this patch.

**Patching:** apply the xdelta to Track 02 of the Redump BIN/CUE dump (24 tracks), keep the original file name, the other tracks and your .cue. Full steps in the zip's README.txt. Start from a cold boot.

Tested in Mesen 2.

**Known issues:** lines with a name or item inserted by the game can break early; name colours inside dialogue are mostly missing; spell lines in battle read stiffly; game over and chapter-end cards were not checked.

Made with the help of AI (Anthropic's Claude). Support: https://ko-fi.com/second_save
